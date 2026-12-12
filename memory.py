
import json
import uuid

from database import get_connection


def create_conversation():
    conversation_id = str(uuid.uuid4())

    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO conversations (conversation_id)
            VALUES (?)
            """,
            (conversation_id,)
        )

    return conversation_id


def get_latest_conversation():
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT conversation_id
            FROM conversations
            ORDER BY rowid DESC
            LIMIT 1
            """
        ).fetchone()

    return row["conversation_id"] if row else None


def save_message(conversation_id: str, message: dict):
    serialized = json.dumps(message, ensure_ascii=False)

    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO messages (conversation_id, message_json)
            VALUES (?, ?)
            """,
            (conversation_id, serialized)
        )


def load_messages(conversation_id: str):
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT message_json
            FROM messages
            WHERE conversation_id = ?
            ORDER BY id
            """,
            (conversation_id,)
        ).fetchall()

    return [
        json.loads(row["message_json"])
        for row in rows
    ]
