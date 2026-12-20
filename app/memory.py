import sqlite3
from pathlib import Path

DB_PATH = Path("oqyva_memory.db")


class MemoryStore:
    def __init__(self, path=DB_PATH):
        self.path = str(path)
        with sqlite3.connect(self.path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS memories (
                    user_id TEXT PRIMARY KEY,
                    note TEXT NOT NULL
                )
            """)

    def get(self, user_id):
        with sqlite3.connect(self.path) as conn:
            row = conn.execute(
                "SELECT note FROM memories WHERE user_id=?",
                (user_id,)
            ).fetchone()
        return row[0] if row else None

    def save(self, user_id, note):
        safe_note = note.strip()[:1000]
        with sqlite3.connect(self.path) as conn:
            conn.execute(
                "INSERT INTO memories(user_id,note) VALUES(?,?) "
                "ON CONFLICT(user_id) DO UPDATE SET note=excluded.note",
                (user_id, safe_note)
            )
