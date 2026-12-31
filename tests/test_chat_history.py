from __future__ import annotations

from pathlib import Path
from uuid import uuid4

import pytest

from auralith.ai import ChatMessage
from auralith.chat_history import ChatHistoryStore


@pytest.fixture
def history(tmp_path: Path) -> ChatHistoryStore:
    return ChatHistoryStore(tmp_path / "data" / "chat-history.sqlite3")


def test_conversation_and_messages_survive_store_recreation(tmp_path: Path) -> None:
    path = tmp_path / "history.sqlite3"
    store = ChatHistoryStore(path)
    conversation = store.create_conversation()
    store.append_message(conversation.id, ChatMessage(role="user", content="Hello Auralith"))
    store.append_message(conversation.id, ChatMessage(role="assistant", content="Hello!"))

    reopened = ChatHistoryStore(path)

    assert [item.content for item in reopened.get_messages(conversation.id)] == [
        "Hello Auralith",
        "Hello!",
    ]
    assert reopened.list_conversations()[0].title == "Hello Auralith"


def test_conversation_list_is_updated_after_new_message(history: ChatHistoryStore) -> None:
    conversation = history.create_conversation("Research")
    history.append_message(conversation.id, ChatMessage(role="user", content="Find sources"))

    listed = history.list_conversations()

    assert len(listed) == 1
    assert listed[0].id == conversation.id
    assert listed[0].title == "Research"
    assert listed[0].updated_at >= conversation.updated_at


def test_rename_and_delete_conversation(history: ChatHistoryStore) -> None:
    conversation = history.create_conversation()
    history.append_message(conversation.id, ChatMessage(role="user", content="Keep this"))
    history.rename_conversation(conversation.id, "Project notes")

    assert history.list_conversations()[0].title == "Project notes"

    history.delete_conversation(conversation.id)

    assert history.list_conversations() == []
    assert history.get_messages(conversation.id) == []


def test_invalid_rename_and_missing_conversation_are_rejected(
    history: ChatHistoryStore,
) -> None:
    conversation = history.create_conversation()

    with pytest.raises(ValueError, match="cannot be empty"):
        history.rename_conversation(conversation.id, "  ")

    with pytest.raises(ValueError, match="does not exist"):
        history.append_message(
            uuid4(),
            ChatMessage(role="user", content="Orphaned"),
        )
