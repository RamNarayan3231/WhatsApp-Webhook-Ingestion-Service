import sqlite3
from datetime import datetime

def get_connection(db_url: str):
    path = db_url.replace("sqlite:///", "")
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def insert_message(conn, msg):
    cur = conn.execute("""
        INSERT OR IGNORE INTO messages
        (message_id, from_msisdn, to_msisdn, ts, text, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        msg.message_id,
        msg.from_,
        msg.to,
        msg.ts,
        msg.text,
        datetime.utcnow().isoformat() + "Z"
    ))
    conn.commit()
    return cur.rowcount == 1
