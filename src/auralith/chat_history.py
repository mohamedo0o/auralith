"""Persistent local chat history backed by SQLite."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4

from auralith.ai import ChatMessage


@dataclass(frozen=True, slots=True)
class ConversationSummary:
    """Conversation metadata suitable for a history list."""

    id: UUID
    title: str
    created_at: datetime
    updated_at: datetime


class ChatHistoryStore:
    """Store conversations and messages locally in a small SQLite database."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def _initialize(self) -> None:
        with closing(self._connect()) as connection, connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id TEXT NOT NULL REFERENCES conversations(id)
                        ON DELETE CASCADE,
                    position INTEGER NOT NULL,
                    role TEXT NOT NULL CHECK(role IN ('system', 'user', 'assistant')),
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    UNIQUE(conversation_id, position)
                );
                CREATE INDEX IF NOT EXISTS idx_messages_conversation
                    ON messages(conversation_id, position);
                """
            )

    @staticmethod
    def _now() -> str:
        return datetime.now(UTC).isoformat()

    def create_conversation(self, title: str = "New conversation") -> ConversationSummary:
        clean_title = title.strip() or "New conversation"
        now = self._now()
        conversation_id = uuid4()
        with closing(self._connect()) as connection, connection:
            connection.execute(
                "INSERT INTO conversations(id, title, created_at, updated_at) VALUES (?, ?, ?, ?)",
                (str(conversation_id), clean_title, now, now),
            )
        timestamp = datetime.fromisoformat(now)
        return ConversationSummary(conversation_id, clean_title, timestamp, timestamp)

    def list_conversations(self) -> list[ConversationSummary]:
        with closing(self._connect()) as connection, connection:
            rows = connection.execute(
                "SELECT id, title, created_at, updated_at FROM conversations "
                "ORDER BY updated_at DESC, created_at DESC"
            ).fetchall()
        return [
            ConversationSummary(
                UUID(row["id"]),
                row["title"],
                datetime.fromisoformat(row["created_at"]),
                datetime.fromisoformat(row["updated_at"]),
            )
            for row in rows
        ]

    def get_messages(self, conversation_id: UUID) -> list[ChatMessage]:
        with closing(self._connect()) as connection, connection:
            rows = connection.execute(
                "SELECT role, content FROM messages WHERE conversation_id = ? "
                "ORDER BY position",
                (str(conversation_id),),
            ).fetchall()
        return [ChatMessage(role=row["role"], content=row["content"]) for row in rows]

    def append_message(self, conversation_id: UUID, message: ChatMessage) -> None:
        now = self._now()
        with closing(self._connect()) as connection, connection:
            exists = connection.execute(
                "SELECT 1 FROM conversations WHERE id = ?", (str(conversation_id),)
            ).fetchone()
            if exists is None:
                raise ValueError("Conversation does not exist.")
            position = connection.execute(
                "SELECT COALESCE(MAX(position), -1) + 1 FROM messages WHERE conversation_id = ?",
                (str(conversation_id),),
            ).fetchone()[0]
            connection.execute(
                "INSERT INTO messages(conversation_id, position, role, content, created_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (str(conversation_id), position, message.role, message.content, now),
            )
            connection.execute(
                "UPDATE conversations SET updated_at = ?, "
                "title = CASE WHEN title = 'New conversation' AND ? = 'user' "
                "THEN substr(?, 1, 60) ELSE title END WHERE id = ?",
                (now, message.role, message.content.strip(), str(conversation_id)),
            )

    def rename_conversation(self, conversation_id: UUID, title: str) -> None:
        clean_title = title.strip()
        if not clean_title:
            raise ValueError("Conversation title cannot be empty.")
        with closing(self._connect()) as connection, connection:
            cursor = connection.execute(
                "UPDATE conversations SET title = ?, updated_at = ? WHERE id = ?",
                (clean_title, self._now(), str(conversation_id)),
            )
            if cursor.rowcount == 0:
                raise ValueError("Conversation does not exist.")

    def delete_conversation(self, conversation_id: UUID) -> None:
        with closing(self._connect()) as connection, connection:
            cursor = connection.execute(
                "DELETE FROM conversations WHERE id = ?", (str(conversation_id),)
            )
            if cursor.rowcount == 0:
                raise ValueError("Conversation does not exist.")
