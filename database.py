import sqlite3
from contextlib import closing
from datetime import datetime

DB_PATH = "sysmon.db"

def init_db():
    with closing(sqlite3.connect(DB_PATH)) as conn:
        with conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    metric TEXT NOT NULL,
                    value REAL NOT NULL
                )
                """
            )

            def log_alert(metric, value):
                now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                with closing(sqlite3.connect(DB_PATH)) as conn:
                    with conn:
                        conn.execute(
                        "INSERT INTO alerts (timestamp, metric, value) VALUES (?, ?, ?)",
                        (now, metric, value),
                    )

def recent_alerts(limit=20):
    with closing(sqlite3.connect(DB_PATH))as conn:
        return conn.execute(
            "SELECT timestamp, metric, value FROM alerts ORDER BY id DESC LIMIT ?"
            (limit, )
        ).fetchall()
             
            
