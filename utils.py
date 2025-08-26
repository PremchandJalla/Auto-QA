"""
Utility functions for Jira webhook processing
"""
import logging
from datetime import datetime
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


def extract_issue_info(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Extract common issue information from Jira webhook payload"""
    issue = payload.get('issue', {})
    fields = issue.get('fields', {})
    
    return {
        'key': issue.get('key'),
        'id': issue.get('id'),
        'summary': fields.get('summary'),
        'description': fields.get('description'),
        'status': fields.get('status', {}).get('name'),
        'priority': fields.get('priority', {}).get('name'),
        'assignee': fields.get('assignee', {}).get('displayName') if fields.get('assignee') else None,
        'reporter': fields.get('reporter', {}).get('displayName'),
        'project': fields.get('project', {}).get('key'),
        'issue_type': fields.get('issuetype', {}).get('name'),
        'created': fields.get('created'),
        'updated': fields.get('updated')
    }


def extract_changelog(payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Extract changelog information from Jira webhook payload"""
    changelog = payload.get('changelog')
    if not changelog:
        return None
    
    changes = []
    for item in changelog.get('items', []):
        changes.append({
            'field': item.get('field'),
            'from_value': item.get('fromString'),
            'to_value': item.get('toString'),
            'from_id': item.get('from'),
            'to_id': item.get('to')
        })
    
    return {
        'id': changelog.get('id'),
        'author': changelog.get('author', {}).get('displayName'),
        'created': changelog.get('created'),
        'changes': changes
    }


def format_event_summary(event_type: str, payload: Dict[str, Any]) -> str:
    """Format a human-readable summary of the webhook event"""
    issue_info = extract_issue_info(payload)
    issue_key = issue_info.get('key', 'Unknown')
    summary = issue_info.get('summary', 'No summary')
    
    if event_type == 'jira:issue_created':
        return f"Issue created: {issue_key} - {summary}"
    elif event_type == 'jira:issue_updated':
        changelog = extract_changelog(payload)
        if changelog and changelog['changes']:
            changes = ', '.join([f"{c['field']}" for c in changelog['changes']])
            return f"Issue updated: {issue_key} - Changed: {changes}"
        else:
            return f"Issue updated: {issue_key}"
    elif event_type == 'jira:issue_deleted':
        return f"Issue deleted: {issue_key}"
    else:
        return f"Event: {event_type} for issue {issue_key}"


def validate_webhook_payload(payload: Dict[str, Any]) -> bool:
    """Validate that the webhook payload has required fields"""
    if not payload:
        return False
    
    # Check for required webhook event type
    if 'webhookEvent' not in payload:
        return False
    
    # For issue events, check for issue data
    event_type = payload.get('webhookEvent', '')
    if 'issue' in event_type and 'issue' not in payload:
        return False
    
    return True
