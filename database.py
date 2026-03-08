import sqlite3
import logging
from datetime import datetime

class Database:
    def __init__(self, db_path="processamento.db"):
        self.db_path = db_path
        self._create_table()

    def _create_table(self):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS processamento (
                    id TEXT PRIMARY KEY,
                    status TEXT,
                    tentativas INTEGER DEFAULT 0,
                    ultimo_erro TEXT,
                    timestamp_processamento TEXT
                )
            """)
            conn.commit()

    def is_processed(self, id):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM processamento WHERE id = ? AND status = 'sucesso'", (str(id),))
            return cursor.fetchone() is not None

    def get_attempts(self, id):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT tentativas FROM processamento WHERE id = ?", (str(id),))
            row = cursor.fetchone()
            return row[0] if row else 0

    def save_result(self, id, status, erro=None, tentativas=1):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            timestamp = datetime.now().isoformat()
            cursor.execute("""
                INSERT OR REPLACE INTO processamento (id, status, tentativas, ultimo_erro, timestamp_processamento)
                VALUES (?, ?, ?, ?, ?)
            """, (str(id), status, tentativas, erro, timestamp))
            conn.commit()
