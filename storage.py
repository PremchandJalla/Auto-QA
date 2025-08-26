"""
Storage module for Jira webhook payloads
Supports both file-based storage (JSON) and database storage
"""
import os
import json
import sqlite3
import logging
from datetime import datetime
from typing import Dict, Any, List, Optional
from pathlib import Path

logger = logging.getLogger(__name__)


class PayloadStorage:
    """Handle storage of Jira webhook payloads"""
    
    def __init__(self, storage_dir: str = "webhook_data"):
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(exist_ok=True)
        
        # Create subdirectories for different storage types
        self.json_dir = self.storage_dir / "json"
        self.json_dir.mkdir(exist_ok=True)
        
        # Initialize SQLite database
        self.db_path = self.storage_dir / "webhooks.db"
        self._init_database()
    
    def _init_database(self):
        """Initialize SQLite database with required tables"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Create webhooks table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS webhooks (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        timestamp TEXT NOT NULL,
                        event_type TEXT NOT NULL,
                        issue_key TEXT,
                        issue_id TEXT,
                        project_key TEXT,
                        payload_json TEXT NOT NULL,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Create index for faster queries
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_timestamp ON webhooks(timestamp)
                """)
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_event_type ON webhooks(event_type)
                """)
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_issue_key ON webhooks(issue_key)
                """)
                
                conn.commit()
                logger.info("Database initialized successfully")
                
        except Exception as e:
            logger.error(f"Failed to initialize database: {e}")
    
    def store_payload(self, payload: Dict[str, Any], event_type: str = None) -> str:
        """
        Store a webhook payload in both JSON file and database
        Returns the storage ID/filename
        """
        timestamp = datetime.utcnow().isoformat()
        
        # Extract event type
        if not event_type:
            event_type = payload.get('webhookEvent', 'unknown')
        
        # Extract issue information
        issue_info = self._extract_issue_info(payload)
        
        # Generate unique filename
        safe_timestamp = timestamp.replace(':', '-').replace('.', '-')
        filename = f"{safe_timestamp}_{event_type.replace(':', '_')}.json"
        
        # Store in JSON file
        json_success = self._store_json(filename, payload, timestamp, event_type)
        
        # Store in database
        db_success = self._store_database(payload, timestamp, event_type, issue_info)
        
        if json_success or db_success:
            logger.info(f"Payload stored successfully: {filename}")
            return filename
        else:
            logger.error("Failed to store payload in any storage backend")
            return None
    
    def _store_json(self, filename: str, payload: Dict[str, Any], 
                   timestamp: str, event_type: str) -> bool:
        """Store payload as JSON file"""
        try:
            file_path = self.json_dir / filename
            
            # Create enriched payload with metadata
            enriched_payload = {
                'metadata': {
                    'stored_at': timestamp,
                    'event_type': event_type,
                    'filename': filename
                },
                'original_payload': payload
            }
            
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(enriched_payload, f, indent=2, ensure_ascii=False)
            
            logger.debug(f"JSON file stored: {filename}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to store JSON file {filename}: {e}")
            return False
    
    def _store_database(self, payload: Dict[str, Any], timestamp: str, 
                       event_type: str, issue_info: Dict[str, Any]) -> bool:
        """Store payload in SQLite database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute("""
                    INSERT INTO webhooks 
                    (timestamp, event_type, issue_key, issue_id, project_key, payload_json)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    timestamp,
                    event_type,
                    issue_info.get('key'),
                    issue_info.get('id'),
                    issue_info.get('project_key'),
                    json.dumps(payload)
                ))
                
                conn.commit()
                logger.debug(f"Database record stored for event: {event_type}")
                return True
                
        except Exception as e:
            logger.error(f"Failed to store in database: {e}")
            return False
    
    def _extract_issue_info(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Extract issue information from payload"""
        issue = payload.get('issue', {})
        fields = issue.get('fields', {})
        project = fields.get('project', {})
        
        return {
            'key': issue.get('key'),
            'id': issue.get('id'),
            'project_key': project.get('key'),
            'summary': fields.get('summary'),
            'status': fields.get('status', {}).get('name'),
            'issue_type': fields.get('issuetype', {}).get('name')
        }
    
    def get_recent_payloads(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent payloads from database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT timestamp, event_type, issue_key, issue_id, 
                           project_key, payload_json, created_at
                    FROM webhooks 
                    ORDER BY created_at DESC 
                    LIMIT ?
                """, (limit,))
                
                results = []
                for row in cursor.fetchall():
                    results.append({
                        'timestamp': row[0],
                        'event_type': row[1],
                        'issue_key': row[2],
                        'issue_id': row[3],
                        'project_key': row[4],
                        'payload': json.loads(row[5]),
                        'stored_at': row[6]
                    })
                
                return results
                
        except Exception as e:
            logger.error(f"Failed to retrieve recent payloads: {e}")
            return []
    
    def get_payloads_by_event_type(self, event_type: str, 
                                  limit: int = 50) -> List[Dict[str, Any]]:
        """Get payloads by event type"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT timestamp, event_type, issue_key, payload_json, created_at
                    FROM webhooks 
                    WHERE event_type = ?
                    ORDER BY created_at DESC 
                    LIMIT ?
                """, (event_type, limit))
                
                results = []
                for row in cursor.fetchall():
                    results.append({
                        'timestamp': row[0],
                        'event_type': row[1],
                        'issue_key': row[2],
                        'payload': json.loads(row[3]),
                        'stored_at': row[4]
                    })
                
                return results
                
        except Exception as e:
            logger.error(f"Failed to retrieve payloads by event type: {e}")
            return []
    
    def get_payloads_by_issue(self, issue_key: str) -> List[Dict[str, Any]]:
        """Get all payloads for a specific issue"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT timestamp, event_type, payload_json, created_at
                    FROM webhooks 
                    WHERE issue_key = ?
                    ORDER BY created_at ASC
                """, (issue_key,))
                
                results = []
                for row in cursor.fetchall():
                    results.append({
                        'timestamp': row[0],
                        'event_type': row[1],
                        'payload': json.loads(row[2]),
                        'stored_at': row[3]
                    })
                
                return results
                
        except Exception as e:
            logger.error(f"Failed to retrieve payloads for issue {issue_key}: {e}")
            return []
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get storage statistics"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Total count
                cursor.execute("SELECT COUNT(*) FROM webhooks")
                total_count = cursor.fetchone()[0]
                
                # Count by event type
                cursor.execute("""
                    SELECT event_type, COUNT(*) 
                    FROM webhooks 
                    GROUP BY event_type 
                    ORDER BY COUNT(*) DESC
                """)
                event_counts = dict(cursor.fetchall())
                
                # Count by project
                cursor.execute("""
                    SELECT project_key, COUNT(*) 
                    FROM webhooks 
                    WHERE project_key IS NOT NULL
                    GROUP BY project_key 
                    ORDER BY COUNT(*) DESC
                """)
                project_counts = dict(cursor.fetchall())
                
                # JSON files count
                json_files = list(self.json_dir.glob("*.json"))
                
                return {
                    'total_webhooks': total_count,
                    'json_files': len(json_files),
                    'event_type_counts': event_counts,
                    'project_counts': project_counts,
                    'storage_locations': {
                        'database': str(self.db_path),
                        'json_directory': str(self.json_dir)
                    }
                }
                
        except Exception as e:
            logger.error(f"Failed to get statistics: {e}")
            return {'error': str(e)}
    
    def export_to_csv(self, output_file: str = None) -> str:
        """Export webhook data to CSV"""
        import csv
        
        if not output_file:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = self.storage_dir / f"webhooks_export_{timestamp}.csv"
        
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT timestamp, event_type, issue_key, issue_id, 
                           project_key, created_at
                    FROM webhooks 
                    ORDER BY created_at DESC
                """)
                
                with open(output_file, 'w', newline='', encoding='utf-8') as csvfile:
                    writer = csv.writer(csvfile)
                    writer.writerow([
                        'Timestamp', 'Event Type', 'Issue Key', 'Issue ID',
                        'Project Key', 'Stored At'
                    ])
                    writer.writerows(cursor.fetchall())
                
                logger.info(f"Data exported to CSV: {output_file}")
                return str(output_file)
                
        except Exception as e:
            logger.error(f"Failed to export to CSV: {e}")
            return None
