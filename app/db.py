import sqlite3
import json
from pathlib import Path
from datetime import datetime

# Database file path (project root)
DB_PATH = Path(__file__).resolve().parents[1] / "conversation.db"

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.executescript('''
        CREATE TABLE IF NOT EXISTS sessions (
            id TEXT PRIMARY KEY,
            created_at TIMESTAMP,
            updated_at TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS messages (
            session_id TEXT,
            sender TEXT,
            content TEXT,
            timestamp TIMESTAMP,
            FOREIGN KEY(session_id) REFERENCES sessions(id)
        );
        CREATE TABLE IF NOT EXISTS analytics (
            session_id TEXT PRIMARY KEY,
            data TEXT,
            generated_at TIMESTAMP,
            FOREIGN KEY(session_id) REFERENCES sessions(id)
        );
        CREATE TABLE IF NOT EXISTS events (
            session_id TEXT,
            tool TEXT,
            args TEXT,
            result TEXT,
            timestamp TIMESTAMP,
            FOREIGN KEY(session_id) REFERENCES sessions(id)
        );
    ''')
    conn.commit()
    conn.close()

def save_session(session_id: str):
    now = datetime.utcnow()
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT OR IGNORE INTO sessions (id, created_at, updated_at) VALUES (?, ?, ?)",
        (session_id, now, now)
    )
    conn.commit()
    conn.close()

def save_message(session_id: str, sender: str, content: str):
    now = datetime.utcnow()
    # Ensure session row exists
    save_session(session_id)
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO messages (session_id, sender, content, timestamp) VALUES (?, ?, ?, ?)",
        (session_id, sender, content, now)
    )
    # Update session's updated_at
    cursor.execute(
        "UPDATE sessions SET updated_at = ? WHERE id = ?",
        (now, session_id)
    )
    conn.commit()
    conn.close()

def save_analytics(session_id: str, analytics_json: str):
    now = datetime.utcnow()
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT OR REPLACE INTO analytics (session_id, data, generated_at) VALUES (?, ?, ?)",
        (session_id, analytics_json, now)
    )
    conn.commit()
    conn.close()

def get_transcript(session_id: str):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT sender, content, timestamp FROM messages WHERE session_id = ? ORDER BY timestamp",
        (session_id,)
    )
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def save_event(session_id: str, tool: str, args: dict, result: dict):
    now = datetime.utcnow()
    save_session(session_id)
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO events (session_id, tool, args, result, timestamp) VALUES (?, ?, ?, ?, ?)",
        (session_id, tool, json.dumps(args), json.dumps(result), now)
    )
    conn.commit()
    conn.close()

def get_events(session_id: str):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT tool, args, result FROM events WHERE session_id = ? ORDER BY timestamp",
        (session_id,)
    )
    rows = cursor.fetchall()
    conn.close()
    return [
        {
            "tool": row["tool"],
            "args": json.loads(row["args"]),
            "result": json.loads(row["result"])
        } for row in rows
    ]

def get_all_sessions():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT 
            s.id, 
            s.created_at, 
            s.updated_at, 
            (SELECT COUNT(*) FROM messages WHERE session_id = s.id) as message_count,
            a.data as analytics_data
        FROM sessions s
        LEFT JOIN analytics a ON s.id = a.session_id
        ORDER BY s.updated_at DESC
    ''')
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def delete_session(session_id: str):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM messages WHERE session_id = ?", (session_id,))
    cursor.execute("DELETE FROM events WHERE session_id = ?", (session_id,))
    cursor.execute("DELETE FROM analytics WHERE session_id = ?", (session_id,))
    cursor.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
    conn.commit()
    conn.close()
