import sqlite3
import json
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from pathlib import Path

DB_FILE = "safescore.db"

class CacheManager:
    def __init__(self, db_path: str = DB_FILE):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS scan_cache_v2 (
                target TEXT PRIMARY KEY,
                timestamp DATETIME,
                report_json TEXT
            )
        ''')
        conn.commit()
        conn.close()

    def get(self, target: str, ttl_minutes: int = 60) -> Optional[Dict[str, Any]]:
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT timestamp, report_json FROM scan_cache_v2 WHERE target = ?', (target,))
        row = cursor.fetchone()
        conn.close()

        if row:
            timestamp_str, report_json = row
            # timestamp format from sqlite default is usually "YYYY-MM-DD HH:MM:SS.ssssss"
            try:
                cached_time = datetime.fromisoformat(timestamp_str)
            except ValueError:
                # Fallback if isoformat fails (e.g. slight format diffs)
                # Usually sqlite stores as string.
                # Let's trust python's isoformat or simple string parsing if needed.
                # For now, let's assume it stores as ISO if we save as ISO.
                cached_time = datetime.strptime(timestamp_str, "%Y-%m-%dT%H:%M:%S.%f")

            if datetime.utcnow() - cached_time < timedelta(minutes=ttl_minutes):
                return json.loads(report_json)
        
        return None

    def save(self, target: str, report_data: Dict[str, Any]):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        timestamp = datetime.utcnow().isoformat()
        report_json = json.dumps(report_data, default=str)

        cursor.execute('''
            INSERT OR REPLACE INTO scan_cache_v2 (target, timestamp, report_json)
            VALUES (?, ?, ?)
        ''', (target, timestamp, report_json))
        
        conn.commit()
        conn.close()
