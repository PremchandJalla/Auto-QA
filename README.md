# Flask App with Jira Webhook Integration

A Flask application that receives Jira webhooks, stores them persistently, and serves them through ngrok for public accessibility.

## Features

- Flask web server with Jira webhook endpoint
- **Persistent Storage**: SQLite database + JSON files for webhook payloads
- **Query & Search**: Find webhooks by issue, event type, or time range
- **Data Export**: CSV export functionality for analysis
- **Statistics**: Real-time webhook statistics and monitoring
- Ngrok integration for public URL exposure
- Environment variable configuration
- UV package management

## Quick Start

1. Install UV (if not already installed):
   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

2. Install dependencies:
   ```bash
   uv sync
   ```

3. Start the application:
   ```bash
   uv run python simple_app.py
   ```

4. Test the webhook:
   ```bash
   curl -X POST http://localhost:8080/test-webhook
   ```

## Endpoints

### Core Functionality
- `POST /webhooks/jira` - Receives and stores Jira webhook events
- `GET /` - Health check endpoint with storage statistics

### Storage & Retrieval
- `GET /webhooks/events` - Get recent webhook events
- `GET /webhooks/stats` - Get storage statistics
- `GET /webhooks/events/<event_type>` - Filter by event type
- `GET /webhooks/issue/<issue_key>` - Get events for specific issue
- `GET /webhooks/export` - Export data to CSV

### Testing
- `POST /test-webhook` - Send test webhook payload

## Storage System

The app automatically stores all webhook payloads in two formats:

1. **SQLite Database** - For structured queries and fast searches
2. **JSON Files** - Complete payload preservation with metadata

### Storage Location
```
webhook_data/
├── webhooks.db                 # SQLite database
├── json/                       # Individual JSON files
└── webhooks_export_*.csv       # Exported data
```

### Example Usage
```bash
# Send a webhook
curl -X POST http://localhost:8080/webhooks/jira \
  -H "Content-Type: application/json" \
  -d '{"webhookEvent": "jira:issue_created", "issue": {"key": "PROJ-123"}}'

# Check statistics
curl http://localhost:8080/webhooks/stats

# Search by issue
curl http://localhost:8080/webhooks/issue/PROJ-123

# Export data
curl http://localhost:8080/webhooks/export
```

## Environment Variables

- `FLASK_ENV` - Flask environment (development/production)
- `FLASK_DEBUG` - Enable/disable debug mode
- `NGROK_AUTH_TOKEN` - Your ngrok auth token (optional)
- `PORT` - Port to run the Flask app (default: 5000)

## Ngrok Setup

The app automatically starts ngrok and exposes your local Flask server to the internet. The public URL will be displayed in the console when the app starts.

To configure Jira webhooks:
1. Go to your Jira project settings
2. Navigate to System → WebHooks
3. Add a new webhook with the ngrok URL + `/webhooks/jira`
