"""Main Auralith desktop window with asynchronous Ollama chat."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from auralith.ai import ChatMessage, OllamaProvider, ProviderError


STYLESHEET = """
QMainWindow, QWidget#root { background: #0b1020; color: #e8ecf8; }
QFrame#sidebar { background: #0e1528; border-right: 1px solid #202b45; }
QLabel#brand { color: #f3f6ff; font-size: 22px; font-weight: 700; letter-spacing: 2px; }
QLabel#tagline { color: #8190ad; font-size: 10px; letter-spacing: 2px; }
QLabel#section { color: #7484a5; font-size: 10px; font-weight: 700; letter-spacing: 1.5px; }
QPushButton#nav { text-align: left; color: #aab6d0; background: transparent; border: 0; padding: 11px 13px; border-radius: 9px; }
QPushButton#nav:hover { background: #18233d; color: #ffffff; }
QPushButton#nav[active="true"] { background: #1b2d50; color: #9bc4ff; border: 1px solid #294a78; }
QFrame#topbar { background: #0e1528; border: 1px solid #202b45; border-radius: 12px; }
QLabel#pageTitle { color: #f3f6ff; font-size: 17px; font-weight: 650; }
QLabel#muted { color: #8795b2; }
QLabel#status { color: #f0c77a; background: #2b2519; border: 1px solid #514126; border-radius: 10px; padding: 6px 10px; font-size: 11px; }
QLabel#status[ready="true"] { color: #91ddb0; background: #172b25; border-color: #28543e; }
QFrame#hero { background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #14213c, stop:1 #17172f); border: 1px solid #2b3b60; border-radius: 18px; }
QLabel#eyebrow { color: #83b7ff; font-size: 10px; font-weight: 700; letter-spacing: 2px; }
QLabel#heroTitle { color: #f4f7ff; font-size: 30px; font-weight: 700; }
QLabel#heroBody { color: #a8b5d0; font-size: 13px; }
QFrame#message { background: #141e34; border: 1px solid #263653; border-radius: 13px; }
QLabel#messageText { color: #dce5f8; font-size: 13px; }
QFrame#composer { background: #111a2d; border: 1px solid #2b3b5b; border-radius: 15px; }
QLineEdit#prompt { color: #f0f4ff; background: transparent; border: 0; padding: 10px 8px; font-size: 13px; selection-background-color: #315a91; }
QPushButton#send { color: #08101f; background: #8bbcff; border: 0; border-radius: 10px; padding: 10px 18px; font-weight: 700; }
QPushButton#send:hover { background: #b0d1ff; }
QPushButton#send:disabled { color: #6e7d98; background: #263653; }
QPushButton#secondary { color: #aebbd4; background: #18243b; border: 1px solid #2a3b5d; border-radius: 9px; padding: 8px 12px; }
QPushButton#secondary:hover { background: #223353; }
QComboBox#modelPicker { color: #dce5f8; background: #18243b; border: 1px solid #2a3b5d; border-radius: 8px; padding: 6px 9px; min-width: 150px; }
QComboBox#modelPicker QAbstractItemView { color: #dce5f8; background: #18243b; selection-background-color: #315a91; }
QScrollArea { border: 0; background: transparent; }
"""


class _TaskThread(QThread):
    """Run a provider operation away from the GUI thread."""

    succeeded = Signal(object)
    failed = Signal(str)

    def __init__(self, task: Callable[[], Any], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._task = task

    def run(self) -> None:
        try:
            self.succeeded.emit(self._task())
        except (ProviderError, ValueError) as exc:
            self.failed.emit(str(exc))
        except Exception:  # noqa: BLE001 - keep unexpected worker failures out of the UI.
            # Keep unexpected implementation details out of the user-facing UI.
            self.failed.emit("An unexpected error occurred while contacting the model provider.")


class MainWindow(QMainWindow):
    """Auralith desktop shell connected to the local Ollama provider."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Auralith")
        self.resize(1180, 760)
        self.setMinimumSize(860, 600)
        self.setStyleSheet(STYLESHEET)
        self.provider = OllamaProvider()
        self.models: dict[str, str] = {}
        self.messages: list[ChatMessage] = []
        self._worker: _TaskThread | None = None
        self._build_ui()
        self._refresh_models()

    def _build_ui(self) -> None:
        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        layout = QHBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._build_sidebar())

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(26, 20, 26, 20)
        content_layout.setSpacing(18)
        content_layout.addWidget(self._build_topbar())

        self.conversation = QWidget()
        self.conversation.setStyleSheet("background: #0b1020;")
        self.conversation_layout = QVBoxLayout(self.conversation)
        self.conversation_layout.setContentsMargins(0, 8, 0, 8)
        self.conversation_layout.setSpacing(12)
        self.conversation_layout.addStretch(1)
        self.conversation_layout.addWidget(
            self._build_hero(), alignment=Qt.AlignmentFlag.AlignHCenter
        )
        self.conversation_layout.addStretch(1)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet("QScrollArea { background: #0b1020; border: 0; }")
        scroll.viewport().setStyleSheet("background: #0b1020;")
        scroll.setWidget(self.conversation)
        content_layout.addWidget(scroll, 1)
        content_layout.addWidget(self._build_composer())

        footer = QLabel("AURALITH  •  PRE-ALPHA  •  YOUR DESKTOP, YOUR CONTROL")
        footer.setObjectName("muted")
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        footer.setStyleSheet("font-size: 9px; letter-spacing: 1px;")
        content_layout.addWidget(footer)
        layout.addWidget(content, 1)

    def _build_sidebar(self) -> QFrame:
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(218)
        column = QVBoxLayout(sidebar)
        column.setContentsMargins(17, 24, 17, 18)
        column.setSpacing(9)

        brand = QLabel("AURALITH")
        brand.setObjectName("brand")
        tagline = QLabel("INTELLIGENCE, WITH INTENT")
        tagline.setObjectName("tagline")
        column.addWidget(brand)
        column.addWidget(tagline)
        column.addSpacing(34)

        section = QLabel("WORKSPACE")
        section.setObjectName("section")
        column.addWidget(section)
        for label, active in (("✦   New conversation", True), ("◷   History", False), ("▧   Projects", False)):
            button = QPushButton(label)
            button.setObjectName("nav")
            button.setProperty("active", active)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            if label.endswith(("History", "Projects")):
                button.clicked.connect(lambda _checked=False, name=label: self._show_unavailable(name.strip(" ◷▧")))
            else:
                button.clicked.connect(self._reset_conversation)
            column.addWidget(button)

        column.addSpacing(24)
        tools = QLabel("CAPABILITIES")
        tools.setObjectName("section")
        column.addWidget(tools)
        for label, feature in (("◉   Screen vision", "Screen vision"), ("⌘   Computer control", "Computer control"), ("⌁   Voice", "Voice")):
            button = QPushButton(label)
            button.setObjectName("nav")
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(lambda _checked=False, name=feature: self._show_unavailable(name))
            column.addWidget(button)

        column.addStretch(1)
        settings = QPushButton("⚙   Settings")
        settings.setObjectName("secondary")
        settings.clicked.connect(self._show_settings)
        column.addWidget(settings)
        version = QLabel("VERSION 0.1.0 • DEVELOPMENT")
        version.setObjectName("muted")
        version.setStyleSheet("font-size: 9px;")
        column.addWidget(version)
        return sidebar

    def _build_topbar(self) -> QFrame:
        bar = QFrame()
        bar.setObjectName("topbar")
        row = QHBoxLayout(bar)
        row.setContentsMargins(16, 11, 16, 11)
        title = QLabel("Workspace")
        title.setObjectName("pageTitle")
        row.addWidget(title)
        row.addStretch(1)

        self.model_picker = QComboBox()
        self.model_picker.setObjectName("modelPicker")
        self.model_picker.setPlaceholderText("No models installed")
        self.model_picker.setEnabled(False)
        row.addWidget(self.model_picker)

        refresh = QPushButton("Refresh")
        refresh.setObjectName("secondary")
        refresh.clicked.connect(self._refresh_models)
        row.addWidget(refresh)

        self.status_label = QLabel("●  CHECKING OLLAMA…")
        self.status_label.setObjectName("status")
        row.addWidget(self.status_label)
        return bar

    def _build_hero(self) -> QFrame:
        hero = QFrame()
        hero.setObjectName("hero")
        hero.setMaximumWidth(760)
        hero.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
        column = QVBoxLayout(hero)
        column.setContentsMargins(30, 28, 30, 28)
        column.setSpacing(13)

        eyebrow = QLabel("LOCAL AI WORKSPACE")
        eyebrow.setObjectName("eyebrow")
        heading = QLabel("A clearer way to\nwork with intelligence.")
        heading.setObjectName("heroTitle")
        heading.setWordWrap(True)
        body = QLabel(
            "Auralith is checking your local Ollama service. When a model is installed, "
            "you can select it here and chat without sending prompts to a cloud provider."
        )
        body.setObjectName("heroBody")
        body.setWordWrap(True)
        body.setMaximumWidth(620)
        column.addWidget(eyebrow)
        column.addWidget(heading)
        column.addWidget(body)

        actions = QHBoxLayout()
        actions.setSpacing(9)
        for label, feature in (("Explore capabilities", "Capabilities"), ("Project roadmap", "Roadmap")):
            button = QPushButton(label)
            button.setObjectName("secondary")
            button.clicked.connect(lambda _checked=False, name=feature: self._show_unavailable(name))
            actions.addWidget(button)
        actions.addStretch(1)
        column.addLayout(actions)
        return hero

    def _build_composer(self) -> QFrame:
        frame = QFrame()
        frame.setObjectName("composer")
        row = QHBoxLayout(frame)
        row.setContentsMargins(13, 7, 8, 7)
        row.setSpacing(8)
        self.prompt = QLineEdit()
        self.prompt.setObjectName("prompt")
        self.prompt.setPlaceholderText("Install a local model to start chatting…")
        self.prompt.returnPressed.connect(self._send_message)
        self.send_button = QPushButton("Send  ↑")
        self.send_button.setObjectName("send")
        self.send_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.send_button.setEnabled(False)
        self.send_button.clicked.connect(self._send_message)
        row.addWidget(self.prompt, 1)
        row.addWidget(self.send_button)
        return frame

    def _start_task(self, task: Callable[[], Any], on_success: Callable[[Any], None]) -> None:
        if self._worker is not None:
            return
        worker = _TaskThread(task, self)
        self._worker = worker
        worker.succeeded.connect(on_success)
        worker.failed.connect(self._on_task_failed)
        worker.finished.connect(lambda: self._clear_worker(worker))
        worker.start()

    def _clear_worker(self, worker: _TaskThread) -> None:
        if self._worker is worker:
            self._worker = None
        worker.deleteLater()

    def _refresh_models(self) -> None:
        if self._worker is not None:
            return
        self.status_label.setText("●  CHECKING OLLAMA…")
        self.status_label.setProperty("ready", False)
        self.status_label.style().unpolish(self.status_label)
        self.status_label.style().polish(self.status_label)
        self.model_picker.setEnabled(False)
        self.send_button.setEnabled(False)
        self._start_task(self.provider.list_models, self._on_models_loaded)

    def _on_models_loaded(self, models: list[Any]) -> None:
        self.model_picker.clear()
        self.models = {model.display_name or model.identifier: model.identifier for model in models}
        for display_name in self.models:
            self.model_picker.addItem(display_name, self.models[display_name])
        if models:
            self.model_picker.setEnabled(True)
            self.send_button.setEnabled(True)
            self.prompt.setPlaceholderText("Message your local model…")
            self._set_status(f"●  OLLAMA READY • {len(models)} MODEL(S)", ready=True)
        else:
            self._set_status("●  OLLAMA READY • NO MODELS", ready=False)
            self.prompt.setPlaceholderText("Install a local model to start chatting…")
            self._add_message(
                "AURALITH",
                "Ollama is running, but no models are installed yet. When you're ready, "
                "download a model with Ollama, then select Refresh. No model was downloaded by Auralith.",
            )

    def _set_status(self, text: str, *, ready: bool) -> None:
        self.status_label.setText(text)
        self.status_label.setProperty("ready", ready)
        self.status_label.style().unpolish(self.status_label)
        self.status_label.style().polish(self.status_label)

    def _on_task_failed(self, error: str) -> None:
        self._set_status("●  OLLAMA REQUEST FAILED", ready=False)
        self.prompt.setEnabled(True)
        self.model_picker.setEnabled(self.model_picker.count() > 0)
        self.send_button.setEnabled(self.model_picker.count() > 0)
        self._add_message("AURALITH", error)

    def _send_message(self) -> None:
        message = self.prompt.text().strip()
        if not message or self._worker is not None:
            return
        if self.model_picker.count() == 0:
            self._add_message(
                "AURALITH",
                "No local model is available yet. Install one with Ollama when you're ready, "
                "then press Refresh. Auralith has not downloaded anything.",
            )
            return

        model = str(self.model_picker.currentData())
        self.messages.append(ChatMessage(role="user", content=message))
        self._add_message("YOU", message)
        self.prompt.clear()
        self.prompt.setEnabled(False)
        self.send_button.setEnabled(False)
        self._set_status("●  GENERATING…", ready=False)
        self._start_task(
            lambda: self.provider.chat(model, list(self.messages)),
            self._on_chat_response,
        )

    def _on_chat_response(self, response: Any) -> None:
        self.messages.append(ChatMessage(role="assistant", content=response.content))
        self._add_message("AURALITH", response.content)
        self.prompt.setEnabled(True)
        self.send_button.setEnabled(self.model_picker.count() > 0)
        self._set_status(f"●  OLLAMA READY • {response.model}", ready=True)
        self.prompt.setFocus()

    def _add_message(self, speaker: str, text: str) -> None:
        card = QFrame()
        card.setObjectName("message")
        card.setMaximumWidth(760)
        column = QVBoxLayout(card)
        column.setContentsMargins(16, 12, 16, 12)
        column.setSpacing(6)
        label = QLabel(speaker)
        label.setObjectName("eyebrow")
        message = QLabel(text)
        message.setObjectName("messageText")
        message.setWordWrap(True)
        column.addWidget(label)
        column.addWidget(message)
        self.conversation_layout.insertWidget(
            self.conversation_layout.count() - 1,
            card,
            alignment=Qt.AlignmentFlag.AlignLeft,
        )

    def _reset_conversation(self) -> None:
        self.messages.clear()
        while self.conversation_layout.count() > 0:
            item = self.conversation_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        self.conversation_layout.addStretch(1)
        self.conversation_layout.addWidget(
            self._build_hero(), alignment=Qt.AlignmentFlag.AlignHCenter
        )
        self.conversation_layout.addStretch(1)

    def _show_unavailable(self, feature: str) -> None:
        QMessageBox.information(
            self,
            f"{feature} — planned",
            f"{feature} is part of the Auralith roadmap, but it has not been implemented yet.",
        )

    def _show_settings(self) -> None:
        QMessageBox.information(
            self,
            "Auralith settings",
            "Provider profiles and cloud API configuration are planned. This build currently "
            "connects to a local Ollama service only.",
        )


def create_application() -> QApplication:
    """Create the Qt application with a consistent font."""
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    app.setApplicationName("Auralith")
    app.setOrganizationName("Auralith")
    app.setFont(QFont("Segoe UI", 10))
    return app
