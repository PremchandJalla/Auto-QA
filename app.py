import os
import json
import logging
from datetime import datetime
from flask import Flask, request, jsonify
from pyngrok import ngrok
from dotenv import load_dotenv
from storage import PayloadStorage

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
app.config['DEBUG'] = os.getenv('FLASK_DEBUG', 'false').lower() == 'true'

# Initialize storage system
storage = PayloadStorage()


@app.route('/', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'message': 'AutoQA Flask App is running'
    })


@app.route('/webhooks/jira', methods=['POST'])
def jira_webhook():
    """Handle Jira webhook events"""
    try:
        # Get the webhook payload
        payload = request.get_json()
        
        if not payload:
            logger.warning("Received empty payload")
            return jsonify({'error': 'Empty payload'}), 400
        
        # Get event type
        event_type = payload.get('webhookEvent', 'unknown')
        
        # Store the payload using our storage system
        filename = storage.store_payload(payload)
        
        if filename:
            logger.info(f"Webhook {event_type} stored as {filename}")
        else:
            logger.error(f"Failed to store webhook {event_type}")
        
        # Process different types of Jira events
        if event_type == 'jira:issue_created':
            handle_issue_created(payload)
        elif event_type == 'jira:issue_updated':
            handle_issue_updated(payload)
        elif event_type == 'jira:issue_deleted':
            handle_issue_deleted(payload)
        else:
            logger.info(f"Unhandled event type: {event_type}")
        
        return jsonify({
            'status': 'success',
            'message': f'Webhook {event_type} processed successfully',
            'timestamp': datetime.utcnow().isoformat()
        }), 200
        
    except Exception as e:
        logger.error(f"Error processing webhook: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Internal server error',
            'error': str(e)
        }), 500


@app.route('/webhooks/events', methods=['GET'])
def get_webhook_events():
    """Get recent webhook events for debugging"""
    try:
        # Get events from storage system
        events = storage.get_all_events()
        
        return jsonify({
            'events': events,
            'total_events': len(events),
            'stored_events': storage.get_event_count()
        })
    except Exception as e:
        logger.error(f"Error retrieving events: {str(e)}")
        return jsonify({
            'error': 'Failed to retrieve events',
            'message': str(e)
        }), 500


def handle_issue_created(payload):
    """Handle Jira issue created event"""
    issue = payload.get('issue', {})
    issue_key = issue.get('key', 'Unknown')
    summary = issue.get('fields', {}).get('summary', 'No summary')
    
    logger.info(f"New issue created: {issue_key} - {summary}")
    
    # Add your custom logic here
    # For example: send notifications, update external systems, etc.


def handle_issue_updated(payload):
    """Handle Jira issue updated event"""
    issue = payload.get('issue', {})
    issue_key = issue.get('key', 'Unknown')
    changelog = payload.get('changelog', {})
    
    logger.info(f"Issue updated: {issue_key}")
    
    # Log what changed
    if changelog:
        items = changelog.get('items', [])
        for item in items:
            field = item.get('field', 'unknown')
            from_value = item.get('fromString', 'None')
            to_value = item.get('toString', 'None')
            logger.info(f"  {field}: {from_value} -> {to_value}")
    
    # Add your custom logic here


def handle_issue_deleted(payload):
    """Handle Jira issue deleted event"""
    issue = payload.get('issue', {})
    issue_key = issue.get('key', 'Unknown')
    
    logger.info(f"Issue deleted: {issue_key}")
    
    # Add your custom logic here


def setup_ngrok():
    """Setup ngrok tunnel"""
    try:
        # Set ngrok auth token if provided
        auth_token = os.getenv('NGROK_AUTH_TOKEN')
        if auth_token and auth_token != 'your_ngrok_auth_token_here':
            ngrok.set_auth_token(auth_token)
            logger.info("Ngrok auth token set")
        
        # Get the port
        port = int(os.getenv('PORT', 5000))
        
        # Create ngrok tunnel
        public_url = ngrok.connect(port)
        logger.info(f"Ngrok tunnel created: {public_url}")
        logger.info(f"Jira webhook URL: {public_url}/webhooks/jira")
        
        return public_url
    
    except Exception as e:
        logger.error(f"Failed to setup ngrok: {str(e)}")
        logger.info("Continuing without ngrok - app will only be accessible locally")
        return None


if __name__ == '__main__':
    try:
        # Setup ngrok tunnel
        public_url = setup_ngrok()
        
        # Get configuration
        port = int(os.getenv('PORT', 5000))
        debug = os.getenv('FLASK_DEBUG', 'false').lower() == 'true'
        
        logger.info(f"Starting Flask app on port {port}")
        if public_url:
            logger.info(f"Public URL: {public_url}")
            logger.info(f"Webhook endpoint: {public_url}/webhooks/jira")
        else:
            logger.info(f"Local URL: http://localhost:{port}")
            logger.info(f"Webhook endpoint: http://localhost:{port}/webhooks/jira")
        
        # Start Flask app
        app.run(host='0.0.0.0', port=port, debug=debug)
        
    except KeyboardInterrupt:
        logger.info("Shutting down...")
    except Exception as e:
        logger.error(f"Failed to start app: {str(e)}")
    finally:
        # Clean up ngrok
        try:
            ngrok.disconnect(ngrok.get_tunnels()[0].public_url)
            ngrok.kill()
        except:
            pass
