# Jira Webhook Payload Storage

This document describes how the AutoQA Flask app stores and manages Jira webhook payloads.

## Storage Overview

The application uses a dual storage approach:
1. **SQLite Database** - For structured queries and statistics
2. **JSON Files** - For complete payload preservation and easy inspection

## Storage Features

### Automatic Storage
- All incoming Jira webhooks are automatically stored
- Both successful and failed webhook processing attempts are logged
- Storage includes metadata (timestamps, event types, issue keys)

### Dual Storage Format
- **Database**: Structured data for quick queries and statistics
- **JSON Files**: Complete payloads with metadata for detailed analysis

### Query Capabilities
- Search by issue key
- Filter by event type
- Get recent events
- Statistical analysis
- Export to CSV

## API Endpoints

### Storage and Retrieval

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/webhooks/jira` | POST | Store incoming Jira webhook |
| `/webhooks/events` | GET | Get recent webhook events |
| `/webhooks/stats` | GET | Get storage statistics |
| `/webhooks/events/<event_type>` | GET | Get events by type |
| `/webhooks/issue/<issue_key>` | GET | Get events by issue |
| `/webhooks/export` | GET | Export data to CSV |

### Example API Calls

#### Store a Webhook
```bash
curl -X POST http://localhost:8080/webhooks/jira \
  -H "Content-Type: application/json" \
  -d '{
    "webhookEvent": "jira:issue_created",
    "issue": {
      "key": "PROJ-123",
      "fields": {
        "summary": "New bug report"
      }
    }
  }'
```

#### Get Recent Events
```bash
curl http://localhost:8080/webhooks/events
```

#### Search by Issue
```bash
curl http://localhost:8080/webhooks/issue/PROJ-123
```

#### Get Statistics
```bash
curl http://localhost:8080/webhooks/stats
```

#### Export to CSV
```bash
curl http://localhost:8080/webhooks/export
```

## File Structure

```
webhook_data/
├── webhooks.db                     # SQLite database
├── json/                          # JSON payload files
│   ├── 2025-08-26T02-00-31_jira_issue_created.json
│   └── 2025-08-26T02-00-40_jira_issue_updated.json
└── webhooks_export_YYYYMMDD_HHMMSS.csv  # Exported data
```

## JSON File Format

Each stored webhook creates a JSON file with this structure:

```json
{
  "metadata": {
    "stored_at": "2025-08-26T02:00:40.643825",
    "event_type": "jira:issue_updated",
    "filename": "2025-08-26T02-00-40-643825_jira_issue_updated.json"
  },
  "original_payload": {
    "webhookEvent": "jira:issue_updated",
    "issue": {
      // Complete Jira issue data
    },
    "changelog": {
      // Change information for updates
    }
  }
}
```

## Database Schema

### webhooks table
```sql
CREATE TABLE webhooks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    event_type TEXT NOT NULL,
    issue_key TEXT,
    issue_id TEXT,
    project_key TEXT,
    payload_json TEXT NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

### Indexes
- `idx_timestamp` - For time-based queries
- `idx_event_type` - For event type filtering
- `idx_issue_key` - For issue-specific searches

## Configuration

Storage is automatically initialized when the app starts. Configuration options:

```python
# In storage.py
storage = PayloadStorage(storage_dir="webhook_data")
```

## Storage Statistics

The `/webhooks/stats` endpoint provides:
- Total webhook count
- Count by event type
- Count by project
- Number of JSON files
- Storage locations

Example response:
```json
{
  "total_webhooks": 42,
  "json_files": 42,
  "event_type_counts": {
    "jira:issue_created": 15,
    "jira:issue_updated": 25,
    "jira:issue_deleted": 2
  },
  "project_counts": {
    "PROJ": 30,
    "TEST": 12
  },
  "storage_locations": {
    "database": "webhook_data/webhooks.db",
    "json_directory": "webhook_data/json"
  }
}
```

## Data Export

### CSV Export
- Exports structured data from database
- Includes: timestamp, event type, issue key, project key
- Useful for analysis in spreadsheet applications

### JSON Files
- Complete payload preservation
- Human-readable format
- Easy to process with external tools

## Maintenance

### Cleanup
- JSON files accumulate over time
- Consider implementing rotation/archival for production use
- Database includes all essential data for queries

### Backup
- Database: `webhook_data/webhooks.db`
- JSON files: `webhook_data/json/`
- Both should be included in backup strategies

## Usage Examples

### Development and Testing
```bash
# Start the app
uv run python simple_app.py

# Send test webhook
curl -X POST http://localhost:8080/test-webhook

# Check what was stored
curl http://localhost:8080/webhooks/events
```

### Production Monitoring
```bash
# Check webhook statistics
curl http://localhost:8080/webhooks/stats

# Export data for analysis
curl http://localhost:8080/webhooks/export

# Monitor specific issue
curl http://localhost:8080/webhooks/issue/CRITICAL-ISSUE-123
```

### Integration with External Tools
```bash
# Get recent events as JSON for processing
curl http://localhost:8080/webhooks/events | jq '.stored_events'

# Export and process CSV data
curl http://localhost:8080/webhooks/export
# Then process the CSV file with your preferred tools
```

## Security Considerations

- Storage directory should have appropriate permissions
- Database should be backed up securely
- Consider data retention policies for compliance
- JSON files contain complete payloads (may include sensitive data)

## Performance Notes

- Database queries are indexed for performance
- JSON files are stored with timestamps for easy sorting
- Memory storage is limited to last 50 events to prevent memory issues
- Large payloads are handled efficiently through streaming storage
