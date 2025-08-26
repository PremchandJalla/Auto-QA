import os
import json
import logging
from datetime import datetime
from flask import Flask, request, jsonify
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

# Initialize storage
storage = PayloadStorage()

# Store webhook events for debugging (in production, you'd use a database)
webhook_events = []


@app.route('/', methods=['GET'])
def health_check():
    """Health check endpoint"""
    stats = storage.get_statistics()
    
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'message': 'AutoQA Flask App is running',
        'storage_stats': stats,
        'endpoints': {
            'health': '/',
            'jira_webhook': '/webhooks/jira',
            'recent_events': '/webhooks/events',
            'test_webhook': '/test-webhook',
            'statistics': '/webhooks/stats',
            'export_csv': '/webhooks/export',
            'search_by_issue': '/webhooks/issue/<issue_key>',
            'search_by_event': '/webhooks/events/<event_type>'
        }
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
        
        # Log the webhook event
        event_type = payload.get('webhookEvent', 'unknown')
        timestamp = datetime.utcnow().isoformat()
        
        logger.info(f"Received Jira webhook: {event_type}")
        
        # Store the payload using the storage module
        storage_id = storage.store_payload(payload, event_type)
        
        # Also keep in memory for backward compatibility
        webhook_event = {
            'timestamp': timestamp,
            'event_type': event_type,
            'payload': payload,
            'storage_id': storage_id
        }
        webhook_events.append(webhook_event)
        
        # Keep only the last 50 events in memory
        if len(webhook_events) > 50:
            webhook_events.pop(0)
        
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
            'message': f'Webhook {event_type} processed and stored successfully',
            'timestamp': timestamp,
            'storage_id': storage_id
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
    # Get from persistent storage
    stored_events = storage.get_recent_payloads(20)
    
    return jsonify({
        'stored_events': stored_events,
        'memory_events': webhook_events[-10:],  # Last 10 from memory
        'total_stored': len(stored_events),
        'total_in_memory': len(webhook_events)
    })


@app.route('/webhooks/stats', methods=['GET'])
def get_webhook_stats():
    """Get webhook storage statistics"""
    stats = storage.get_statistics()
    return jsonify(stats)


@app.route('/webhooks/events/<event_type>', methods=['GET'])
def get_events_by_type(event_type):
    """Get webhooks by event type"""
    limit = request.args.get('limit', 10, type=int)
    events = storage.get_payloads_by_event_type(event_type, limit)
    
    return jsonify({
        'event_type': event_type,
        'events': events,
        'count': len(events)
    })


@app.route('/webhooks/issue/<issue_key>', methods=['GET'])
def get_events_by_issue(issue_key):
    """Get all webhook events for a specific issue"""
    events = storage.get_payloads_by_issue(issue_key)
    
    return jsonify({
        'issue_key': issue_key,
        'events': events,
        'count': len(events)
    })


@app.route('/webhooks/export', methods=['GET'])
def export_webhooks():
    """Export webhook data to CSV"""
    csv_file = storage.export_to_csv()
    
    if csv_file:
        return jsonify({
            'status': 'success',
            'message': 'Data exported successfully',
            'file_path': csv_file
        })
    else:
        return jsonify({
            'status': 'error',
            'message': 'Failed to export data'
        }), 500


@app.route('/test-webhook', methods=['POST'])
def test_webhook():
    """Test endpoint to simulate a Jira webhook"""
    test_payload = {
        'webhookEvent': 'jira:issue_created',
        'issue': {
            'key': 'TEST-123',
            'id': '12345',
            'fields': {
                'summary': 'Test issue for webhook',
                'description': 'This is a test issue to verify webhook functionality',
                'status': {'name': 'To Do'},
                'priority': {'name': 'Medium'},
                'reporter': {'displayName': 'Test User'},
                'project': {'key': 'TEST'},
                'issuetype': {'name': 'Bug'},
                'created': datetime.utcnow().isoformat(),
                'updated': datetime.utcnow().isoformat()
            }
        }
    }
    
    # Process the test webhook
    response = jira_webhook_internal(test_payload)
    return response


def jira_webhook_internal(payload):
    """Internal function to process webhook payload"""
    event_type = payload.get('webhookEvent', 'unknown')
    timestamp = datetime.utcnow().isoformat()
    
    logger.info(f"Processing internal webhook: {event_type}")
    
    # Store the payload using the storage module
    storage_id = storage.store_payload(payload, event_type)
    
    webhook_event = {
        'timestamp': timestamp,
        'event_type': event_type,
        'payload': payload,
        'storage_id': storage_id
    }
    webhook_events.append(webhook_event)
    
    if len(webhook_events) > 50:
        webhook_events.pop(0)
    
    if event_type == 'jira:issue_created':
        handle_issue_created(payload)
    elif event_type == 'jira:issue_updated':
        handle_issue_updated(payload)
    elif event_type == 'jira:issue_deleted':
        handle_issue_deleted(payload)
    
    return jsonify({
        'status': 'success',
        'message': f'Webhook {event_type} processed and stored successfully',
        'timestamp': timestamp,
        'storage_id': storage_id
    })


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


if __name__ == '__main__':
    try:
        # Get configuration
        port = int(os.getenv('PORT', 8080))
        debug = os.getenv('FLASK_DEBUG', 'false').lower() == 'true'
        
        logger.info(f"Starting Flask app on port {port}")
        logger.info(f"Local URL: http://localhost:{port}")
        logger.info(f"Webhook endpoint: http://localhost:{port}/webhooks/jira")
        logger.info(f"Health check: http://localhost:{port}/")
        logger.info(f"Recent events: http://localhost:{port}/webhooks/events")
        logger.info(f"Test webhook: http://localhost:{port}/test-webhook")
        logger.info("Note: Ngrok requires authentication. Add your auth token to .env file to enable public URL")
        
        # Start Flask app
        app.run(host='0.0.0.0', port=port, debug=debug)
        
    except KeyboardInterrupt:
        logger.info("Shutting down...")
    except Exception as e:
        logger.error(f"Failed to start app: {str(e)}")
