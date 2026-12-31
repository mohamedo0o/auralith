from __future__ import annotations

from types import SimpleNamespace

import pytest

pytest.importorskip("PySide6")

from auralith.ai import ChatMessage
from auralith.ui.window import MainWindow  # noqa: E402


class FakePrompt:
    def __init__(self) -> None:
        self.value = ""

    def setText(self, value: str) -> None:
        self.value = value


class FakeLayout:
    def __init__(self) -> None:
        self.removed: list[object] = []

    def removeWidget(self, widget: object) -> None:
        self.removed.append(widget)


class FakeCard:
    def __init__(self) -> None:
        self.deleted = False

    def deleteLater(self) -> None:
        self.deleted = True


def make_window_state(messages: list[ChatMessage], pending: str):
    card = FakeCard()
    state = SimpleNamespace(
        messages=messages,
        _pending_message=pending,
        _pending_message_card=card,
        prompt=FakePrompt(),
        conversation_layout=FakeLayout(),
    )
    return state, card


def test_restore_pending_message_removes_duplicate_and_restores_prompt():
    message = "Please summarize this file."
    state, card = make_window_state(
        [ChatMessage(role="user", content=message)],
        message,
    )

    MainWindow._restore_pending_message(state)

    assert state.messages == []
    assert state.prompt.value == message
    assert state._pending_message is None
    assert state._pending_message_card is None
    assert state.conversation_layout.removed == [card]
    assert card.deleted


def test_restore_pending_message_keeps_unrelated_history():
    history = ChatMessage(role="assistant", content="Earlier response.")
    pending = "A new question."
    state, _card = make_window_state([history], pending)

    MainWindow._restore_pending_message(state)

    assert state.messages == [history]
    assert state.prompt.value == pending
    assert state._pending_message is None
