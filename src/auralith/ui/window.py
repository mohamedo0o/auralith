"""Main Auralith desktop window.

This first UI milestone provides a usable chat shell. It deliberately does not
claim to generate AI responses until a model provider is connected.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication,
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
QPushButton#secondary { color: #aebbd4; background: #18243b; border: 1px solid #2a3b5d; border-radius: 9px; padding: 8px 12px; }
QPushButton#secondary:hover { background: #223353; }
QScrollArea { border: 0; background: transparent; }
"""


class MainWindow(QMainWindow):
    """Auralith's initial desktop shell."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Auralith")
        self.resize(1180, 760)
        self.setMinimumSize(860, 600)
        self.setStyleSheet(STYLESHEET)
        self._build_ui()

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
            if label.endswith("History") or label.endswith("Projects"):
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
        status = QLabel("●  MODEL NOT CONNECTED")
        status.setObjectName("status")
        row.addWidget(status)
        return bar

    def _build_hero(self) -> QFrame:
        hero = QFrame()
        hero.setObjectName("hero")
        hero.setMaximumWidth(760)
        hero.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
        column = QVBoxLayout(hero)
        column.setContentsMargins(30, 28, 30, 28)
        column.setSpacing(13)

        eyebrow = QLabel("YOUR DESKTOP AI, UNDER CONSTRUCTION")
        eyebrow.setObjectName("eyebrow")
        heading = QLabel("A clearer way to\nwork with intelligence.")
        heading.setObjectName("heroTitle")
        heading.setWordWrap(True)
        body = QLabel(
            "Auralith's workspace is ready. Connect a local model in the next milestone, "
            "then we'll add screen understanding, voice and verified desktop actions."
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
        self.prompt.setPlaceholderText("Message Auralith… (chat UI preview)")
        self.prompt.returnPressed.connect(self._send_message)
        send = QPushButton("Send  ↑")
        send.setObjectName("send")
        send.setCursor(Qt.CursorShape.PointingHandCursor)
        send.clicked.connect(self._send_message)
        row.addWidget(self.prompt, 1)
        row.addWidget(send)
        return frame

    def _send_message(self) -> None:
        message = self.prompt.text().strip()
        if not message:
            return
        self._add_message("YOU", message)
        self._add_message(
            "AURALITH",
            "Your message reached the desktop interface. An AI model is not connected yet, "
            "so I haven't generated an answer. Model integration is the next development step.",
        )
        self.prompt.clear()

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
            "Settings and model-provider configuration will be added with the local AI integration.",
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
