import json
import sqlite3
from pathlib import Path

from flask import current_app, g


SCHEMA = """
CREATE TABLE IF NOT EXISTS topics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS knowledge_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    topic_id INTEGER NOT NULL,
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    formula TEXT NOT NULL DEFAULT '',
    example TEXT NOT NULL DEFAULT '',
    keywords TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (topic_id) REFERENCES topics(id)
);

CREATE TABLE IF NOT EXISTS chat_messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
    content TEXT NOT NULL,
    topic TEXT NOT NULL DEFAULT '',
    confidence REAL NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    message_id INTEGER,
    conversation_id TEXT NOT NULL,
    rating TEXT NOT NULL CHECK(rating IN ('positive', 'negative')),
    comment TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (message_id) REFERENCES chat_messages(id)
);

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""


def get_db():
    if "db" not in g:
        Path(current_app.instance_path).mkdir(parents=True, exist_ok=True)
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db


def close_db(_exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_database():
    db = get_db()
    db.executescript(SCHEMA)
    seed_database(db)
    db.commit()


def seed_database(db):
    total = db.execute("SELECT COUNT(*) AS total FROM knowledge_items").fetchone()["total"]
    if total:
        return

    seed_path = Path(__file__).resolve().parent.parent / "data" / "knowledge_seed.json"
    if not seed_path.exists():
        return

    with seed_path.open("r", encoding="utf-8") as file:
        payload = json.load(file)

    topic_ids = {}
    for topic in payload.get("topics", []):
        cursor = db.execute(
            "INSERT OR IGNORE INTO topics (name, description) VALUES (?, ?)",
            (topic["name"], topic.get("description", "")),
        )
        if cursor.lastrowid:
            topic_ids[topic["name"]] = cursor.lastrowid
        else:
            row = db.execute("SELECT id FROM topics WHERE name = ?", (topic["name"],)).fetchone()
            topic_ids[topic["name"]] = row["id"]

    for item in payload.get("items", []):
        topic_id = topic_ids.get(item["topic"])
        if not topic_id:
            continue
        db.execute(
            """
            INSERT INTO knowledge_items
                (topic_id, question, answer, formula, example, keywords)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                topic_id,
                item["question"],
                item["answer"],
                item.get("formula", ""),
                item.get("example", ""),
                item.get("keywords", ""),
            ),
        )
