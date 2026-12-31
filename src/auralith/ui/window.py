"""Main Auralith desktop window with asynchronous Ollama chat."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from threading import Event
from typing import Any

from PySide6.QtCore import QStandardPaths, Qt, QThread, QTimer, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from auralith.ai import ChatMessage, ProviderError
from auralith.ai.profile_runtime import OllamaProfileRuntime
from auralith.chat_history import ChatHistoryStore
from auralith.config import ConfigStore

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
QPushButton#secondary:disabled { color: #66748f; background: #121c30; border-color: #202b42; }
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



class _ModelPullThread(QThread):
    """Download one explicitly requested Ollama model away from the GUI thread."""

    progress = Signal(object)
    succeeded = Signal()
    failed = Signal(str)

    def __init__(self, provider: Any, model: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._provider = provider
        self._model = model
        self.cancel_event = Event()

    def run(self) -> None:
        try:
            self._provider.pull_model(
                self._model,
                progress_callback=self.progress.emit,
                cancel_event=self.cancel_event,
            )
            self.succeeded.emit()
        except (ProviderError, ValueError) as exc:
            self.failed.emit(str(exc))
        except Exception:  # noqa: BLE001 - keep unexpected worker failures out of the UI.
            self.failed.emit("An unexpected error occurred while installing the model.")


class _ModelPullDialog(QDialog):
    """Visible progress and cancellation controls for an Ollama model download."""

    def __init__(self, model: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Installing Ollama model")
        self.setMinimumWidth(430)
        self.setModal(True)
        self.setWindowFlag(Qt.WindowType.WindowCloseButtonHint, False)
        layout = QVBoxLayout(self)
        self.status_label = QLabel(f"Preparing to install {model}…")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)
        layout.addWidget(self.progress_bar)
        self.cancel_button = QPushButton("Cancel download")
        self.cancel_button.setObjectName("secondary")
        self.cancel_button.clicked.connect(self._request_cancel)
        layout.addWidget(self.cancel_button)

    def _request_cancel(self) -> None:
        self.cancel_button.setEnabled(False)
        self.status_label.setText(
            "Cancellation requested. Waiting for the current Ollama network read to finish…"
        )

    def update_progress(self, update: dict[str, Any]) -> None:
        if not self.cancel_button.isEnabled():
            return
        status = str(update.get("status", "Downloading"))[:100]
        total = update.get("total")
        completed = update.get("completed")
        if (
            isinstance(total, int)
            and not isinstance(total, bool)
            and total > 0
            and isinstance(completed, int)
            and not isinstance(completed, bool)
            and completed >= 0
        ):
            bounded = min(completed, total)
            self.progress_bar.setRange(0, 100)
            self.progress_bar.setValue(int(bounded * 100 / total))
            self.status_label.setText(
                f"{status} — {bounded / 1_000_000:.1f} / {total / 1_000_000:.1f} MB"
            )
        else:
            self.progress_bar.setRange(0, 0)
            self.status_label.setText(status)


class MainWindow(QMainWindow):
    """Auralith desktop shell connected to the local Ollama provider."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Auralith")
        self.resize(1180, 760)
        self.setMinimumSize(860, 600)
        self.setStyleSheet(STYLESHEET)
        config_dir = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppConfigLocation))
        self.runtime = OllamaProfileRuntime(ConfigStore(config_dir / "config.json"))
        data_dir = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation))
        self.history = ChatHistoryStore(data_dir / "chat-history.sqlite3")
        self.current_conversation_id = None
        self.models: dict[str, str] = {}
        self.messages: list[ChatMessage] = []
        self._worker: QThread | None = None
        self._pending_message: str | None = None
        self._pending_message_card: QFrame | None = None
        self._build_ui()
        self._begin_conversation()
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

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_area.setStyleSheet("QScrollArea { background: #0b1020; border: 0; }")
        self.scroll_area.viewport().setStyleSheet("background: #0b1020;")
        self.scroll_area.setWidget(self.conversation)
        content_layout.addWidget(self.scroll_area, 1)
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
            if label.endswith("History"):
                button.clicked.connect(self._show_history)
            elif label.endswith("Projects"):
                button.clicked.connect(lambda: self._show_unavailable("Projects"))
            else:
                self.new_conversation_button = button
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
        column = QVBoxLayout(bar)
        column.setContentsMargins(16, 12, 16, 12)
        column.setSpacing(10)

        heading_row = QHBoxLayout()
        title = QLabel("Everyday assistant")
        title.setObjectName("pageTitle")
        heading_row.addWidget(title)
        heading_row.addStretch(1)
        self.status_label = QLabel("●  CHECKING OLLAMA…")
        self.status_label.setObjectName("status")
        heading_row.addWidget(self.status_label)
        column.addLayout(heading_row)

        controls_row = QHBoxLayout()
        controls_row.setSpacing(8)
        self.model_picker = QComboBox()
        self.model_picker.setObjectName("modelPicker")
        self.model_picker.setPlaceholderText("No models installed")
        self.model_picker.setMinimumWidth(145)
        self.model_picker.setEnabled(False)
        controls_row.addWidget(self.model_picker)

        self.install_model_button = QPushButton("Install model")
        self.install_model_button.setObjectName("secondary")
        self.install_model_button.clicked.connect(self._install_model)
        controls_row.addWidget(self.install_model_button)

        self.profile_picker = QComboBox()
        self.profile_picker.setObjectName("modelPicker")
        self.profile_picker.setMinimumWidth(155)
        self.profile_picker.currentIndexChanged.connect(self._update_profile_controls)
        controls_row.addWidget(self.profile_picker)

        self.create_profile_button = QPushButton("New profile")
        self.create_profile_button.setObjectName("secondary")
        self.create_profile_button.setEnabled(False)
        self.create_profile_button.clicked.connect(self._create_profile)
        controls_row.addWidget(self.create_profile_button)

        self.default_profile_button = QPushButton("Set default")
        self.default_profile_button.setObjectName("secondary")
        self.default_profile_button.setEnabled(False)
        self.default_profile_button.clicked.connect(self._set_default_profile)
        controls_row.addWidget(self.default_profile_button)

        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.setObjectName("secondary")
        self.refresh_button.clicked.connect(self._refresh_models)
        controls_row.addWidget(self.refresh_button)
        column.addLayout(controls_row)

        self.profile_detail_label = QLabel("Choose a model profile to begin")
        self.profile_detail_label.setObjectName("muted")
        column.addWidget(self.profile_detail_label)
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
        self.new_conversation_button.setEnabled(False)
        self.refresh_button.setEnabled(False)
        self.install_model_button.setEnabled(False)
        worker.succeeded.connect(on_success)
        worker.failed.connect(self._on_task_failed)
        worker.finished.connect(lambda: self._clear_worker(worker))
        worker.start()

    def _clear_worker(self, worker: QThread) -> None:
        if self._worker is worker:
            self._worker = None
        worker.deleteLater()
        self.refresh_button.setEnabled(True)
        self.install_model_button.setEnabled(True)
        self._update_profile_controls()


    def _install_model(self) -> None:
        if self._worker is not None:
            return

        recommended_models = [
            ("Qwen 3 4B — balanced general-purpose model (qwen3:4b)", "qwen3:4b"),
            ("Llama 3.2 3B — lightweight model (llama3.2:3b)", "llama3.2:3b"),
            ("Gemma 3 4B — general-purpose model (gemma3:4b)", "gemma3:4b"),
            ("Mistral 7B — larger general-purpose model (mistral:7b)", "mistral:7b"),
        ]
        labels = [label for label, _model_id in recommended_models]
        selection, accepted = QInputDialog.getItem(
            self,
            "Choose an Ollama model",
            "Select a model to download:",
            labels,
            0,
            False,
        )
        if not accepted or not selection:
            return

        model = next(
            model_id for label, model_id in recommended_models if label == selection
        )

        answer = QMessageBox.warning(
            self,
            "Confirm model download",
            f"Auralith will ask Ollama to download '{model}'. "
            "Model downloads can be several gigabytes and use network bandwidth and disk space. "
            "Ollama manages the downloaded files. Continue?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return

        dialog = _ModelPullDialog(model, self)
        worker = _ModelPullThread(self.runtime.provider, model, self)
        self._worker = worker
        self.new_conversation_button.setEnabled(False)
        self.refresh_button.setEnabled(False)
        self.install_model_button.setEnabled(False)
        worker.progress.connect(dialog.update_progress)
        worker.succeeded.connect(lambda: self._on_model_install_succeeded(model, dialog))
        worker.failed.connect(lambda error: self._on_model_install_failed(error, dialog))
        worker.finished.connect(lambda: self._clear_worker(worker))
        worker.finished.connect(lambda: QTimer.singleShot(100, self._refresh_models))
        dialog.cancel_button.clicked.connect(worker.cancel_event.set)
        worker.start()
        dialog.exec()

    def _on_model_install_succeeded(self, model: str, dialog: _ModelPullDialog) -> None:
        dialog.accept()
        self._set_status(f"●  INSTALLED • {model}", ready=True)
        self._add_message(
            "AURALITH",
            f"Ollama confirmed that '{model}' was installed. Refreshing the installed model list.",
        )

    def _on_model_install_failed(self, error: str, dialog: _ModelPullDialog) -> None:
        dialog.reject()
        self._set_status("●  MODEL INSTALLATION FAILED", ready=False)
        self._add_message("AURALITH", f"Could not install the model: {error}")

    def _refresh_models(self) -> None:
        if self._worker is not None:
            return
        self.status_label.setText("●  CHECKING OLLAMA…")
        self.status_label.setProperty("ready", False)
        self.status_label.style().unpolish(self.status_label)
        self.status_label.style().polish(self.status_label)
        self.model_picker.setEnabled(False)
        self.send_button.setEnabled(False)
        self._start_task(self.runtime.refresh_models, self._on_models_loaded)

    def _on_models_loaded(self, models: list[Any]) -> None:
        self.model_picker.clear()
        self.models = {model.display_name or model.identifier: model.identifier for model in models}
        for display_name in self.models:
            self.model_picker.addItem(display_name, self.models[display_name])
        self._refresh_profiles()
        if models:
            self.model_picker.setEnabled(True)
            self.create_profile_button.setEnabled(True)
            self.prompt.setPlaceholderText("Message your selected profile…")
            self._update_profile_controls()
            self._set_status(f"●  OLLAMA READY • {len(models)} MODEL(S)", ready=True)
        else:
            self._set_status("●  OLLAMA READY • NO MODELS", ready=False)
            self.create_profile_button.setEnabled(False)
            self.prompt.setPlaceholderText("Install a local model to create a profile…")
            self._add_message(
                "AURALITH",
                "Ollama is running, but no models are installed yet. When you're ready, "
                "Use Install model to request a download from Ollama, or install one separately and select Refresh. Downloads only start after confirmation.",
            )

    def _refresh_profiles(self) -> None:
        current_id = self.profile_picker.currentData() if hasattr(self, "profile_picker") else None
        self.profile_picker.blockSignals(True)
        self.profile_picker.clear()
        default_id = self.runtime.config.global_default_profile_id
        default_profile = next((p for p in self.runtime.config.profiles if p.id == default_id), None)
        if default_profile is None and default_id is not None:
            default_label = "Global default unavailable (profile missing)"
        elif default_profile is not None and not default_profile.enabled:
            default_label = "Global default unavailable (profile disabled)"
        elif default_profile is not None and not self._profile_model_is_available(default_profile):
            default_label = "Global default unavailable (model or connection missing)"
        elif default_profile is not None:
            default_label = f"Global default: {default_profile.name}"
        else:
            default_label = "Use global default (not configured)"
        self.profile_picker.addItem(default_label, None)
        for profile in self.runtime.config.profiles:
            if profile.enabled:
                availability = "" if self._profile_model_is_available(profile) else " · unavailable"
                self.profile_picker.addItem(f"{profile.name} · {profile.model_id}{availability}", profile.id)
        if current_id is not None:
            index = self.profile_picker.findData(current_id)
            if index >= 0:
                self.profile_picker.setCurrentIndex(index)
        self.profile_picker.blockSignals(False)
        self._update_profile_controls()

    def _profile_model_is_available(self, profile: Any) -> bool:
        """Return whether a profile targets this configured Ollama connection and an installed model."""
        if not profile.enabled or profile.model_id not in self.models.values():
            return False
        return any(
            connection.id == profile.provider_connection_id
            and connection.adapter_id == self.runtime.provider.provider_id
            and (connection.endpoint or self.runtime.provider.base_url)
            == self.runtime.provider.base_url
            for connection in self.runtime.config.provider_connections
        )

    def _find_profile(self, profile_id: Any) -> Any | None:
        return next(
            (profile for profile in self.runtime.config.profiles if profile.id == profile_id),
            None,
        )

    def _update_profile_controls(self, *_args: Any) -> None:
        if not hasattr(self, "profile_picker"):
            return
        selected = self.profile_picker.currentData()
        has_models = self.model_picker.count() > 0
        selected_profile = self._find_profile(selected) if selected is not None else None
        default_id = self.runtime.config.global_default_profile_id
        default_profile = self._find_profile(default_id) if default_id is not None else None
        active_profile = selected_profile if selected is not None else default_profile
        has_profile = active_profile is not None and self._profile_model_is_available(active_profile)
        idle = self._worker is None
        self.new_conversation_button.setEnabled(idle)
        self.model_picker.setEnabled(has_models and idle)
        self.default_profile_button.setEnabled(
            selected_profile is not None
            and self._profile_model_is_available(selected_profile)
            and idle
        )
        self.create_profile_button.setEnabled(has_models and idle)
        self.install_model_button.setEnabled(idle)
        self.send_button.setEnabled(has_models and has_profile and idle)
        self.profile_picker.setEnabled(self.profile_picker.count() > 0 and idle)

        if selected is not None:
            if selected_profile is None:
                detail = "Selected profile no longer exists"
            elif not selected_profile.enabled:
                detail = "Selected profile is disabled"
            elif not self._profile_model_is_available(selected_profile):
                detail = "Selected profile's model or connection is unavailable"
            else:
                detail = f"Active: {selected_profile.model_id} · Ollama"
        elif default_profile is None and default_id is not None:
            detail = "Global default profile is missing"
        elif default_profile is not None and not self._profile_model_is_available(default_profile):
            detail = "Global default's model or connection is unavailable"
        elif default_profile is not None:
            detail = f"Default: {default_profile.model_id} · Ollama"
        else:
            detail = "Create or choose a profile to chat"
        self.profile_detail_label.setText(detail)

    def _create_profile(self) -> None:
        if self.model_picker.count() == 0:
            return
        name, accepted = QInputDialog.getText(self, "Create local profile", "Profile name:")
        if not accepted:
            return
        model_id = str(self.model_picker.currentData())
        self.create_profile_button.setEnabled(False)
        self.profile_picker.setEnabled(False)
        self.default_profile_button.setEnabled(False)
        self._start_task(
            lambda: self.runtime.create_profile(name, model_id),
            self._on_profile_created,
        )

    def _on_profile_created(self, profile: Any) -> None:
        self._refresh_profiles()
        index = self.profile_picker.findData(profile.id)
        if index >= 0:
            self.profile_picker.setCurrentIndex(index)
        self._add_message(
            "AURALITH",
            f"Created local profile '{profile.name}' for {profile.model_id}. "
            "It is selected for this conversation; use Set default to save it as the global default.",
        )

    def _set_default_profile(self) -> None:
        profile_id = self.profile_picker.currentData()
        if profile_id is None:
            return
        try:
            self.runtime.set_global_default(profile_id)
        except ValueError as exc:
            QMessageBox.warning(self, "Could not set default", str(exc))
            return
        self._refresh_profiles()
        self._add_message("AURALITH", "Global default profile saved. Future tasks without an explicit profile will use it.")

    def _set_status(self, text: str, *, ready: bool) -> None:
        self.status_label.setText(text)
        self.status_label.setProperty("ready", ready)
        self.status_label.style().unpolish(self.status_label)
        self.status_label.style().polish(self.status_label)

    def _restore_pending_message(self) -> None:
        """Return a failed user message to the composer without keeping a duplicate."""
        if self._pending_message is None:
            return
        if (
            self.messages
            and self.messages[-1].role == "user"
            and self.messages[-1].content == self._pending_message
        ):
            self.messages.pop()
        if self._pending_message_card is not None:
            self.conversation_layout.removeWidget(self._pending_message_card)
            self._pending_message_card.deleteLater()
        self.prompt.setText(self._pending_message)
        self._pending_message = None
        self._pending_message_card = None

    def _on_task_failed(self, error: str) -> None:
        self._set_status("●  REQUEST FAILED — RETRY AVAILABLE", ready=False)
        self._restore_pending_message()
        self.prompt.setEnabled(True)
        self._update_profile_controls()
        self._add_message("AURALITH", error)
        self.prompt.setFocus()

    def _send_message(self) -> None:
        message = self.prompt.text().strip()
        if not message or self._worker is not None:
            return
        if self.model_picker.count() == 0:
            self._add_message("AURALITH", "No local model is available. Install one with Ollama, then press Refresh. Auralith will not download models automatically.")
            return
        if self.profile_picker.count() == 0 or (self.profile_picker.currentData() is None and self.runtime.config.global_default_profile_id is None):
            self._add_message("AURALITH", "Create a profile from an installed model, or set a global default profile before chatting.")
            return

        selected_profile_id = self.profile_picker.currentData()
        self.messages.append(ChatMessage(role="user", content=message))
        self._pending_message = message
        self._pending_message_card = self._add_message("YOU", message)
        self.prompt.clear()
        self.prompt.setEnabled(False)
        self.send_button.setEnabled(False)
        self._set_status("●  GENERATING…", ready=False)
        self._start_task(
            lambda: self.runtime.route_chat(list(self.messages), selected_profile_id),
            self._on_chat_routed,
        )

    def _on_chat_routed(self, result: Any) -> None:
        outcome, response = result
        if not outcome.is_success or response is None:
            self._set_status("●  ROUTING BLOCKED — RETRY AVAILABLE", ready=False)
            self._restore_pending_message()
            self.prompt.setEnabled(True)
            self._update_profile_controls()
            self._add_message("AURALITH", outcome.message or "The selected profile could not be used. No prompt was sent.")
            self.prompt.setFocus()
            return
        self._pending_message = None
        self._pending_message_card = None
        user_message = self.messages[-1]
        assistant_message = ChatMessage(role="assistant", content=response.content)
        try:
            if self.current_conversation_id is None:
                self.current_conversation_id = self.history.create_conversation().id
            self.history.append_message(self.current_conversation_id, user_message)
            self.history.append_message(self.current_conversation_id, assistant_message)
        except (OSError, ValueError) as exc:
            self._add_message("HISTORY", f"Could not save this conversation locally: {exc}")
        self.messages.append(assistant_message)
        self._add_message("AURALITH", response.content)
        self.prompt.setEnabled(True)
        self.send_button.setEnabled(self.model_picker.count() > 0)
        profile = outcome.profile
        source = outcome.source.value.replace("_", " ") if outcome.source else "unknown"
        self._set_status(f"●  {profile.name} • {response.provider} • {response.model}", ready=True)
        self._add_message("ROUTING", f"Profile: {profile.name} · Provider: {response.provider} · Model: {response.model} · Source: {source}")
        self.prompt.setFocus()

    def _add_message(self, speaker: str, text: str) -> QFrame:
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
        QTimer.singleShot(
            0,
            lambda: self.scroll_area.verticalScrollBar().setValue(
                self.scroll_area.verticalScrollBar().maximum()
            ),
        )
        return card

    def _clear_conversation_view(self) -> None:
        while self.conversation_layout.count() > 0:
            item = self.conversation_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def _begin_conversation(self) -> None:
        self.messages = []
        self.current_conversation_id = None
        self._clear_conversation_view()
        self.conversation_layout.addStretch(1)
        self.conversation_layout.addWidget(
            self._build_hero(), alignment=Qt.AlignmentFlag.AlignHCenter
        )
        self.conversation_layout.addStretch(1)

    def _reset_conversation(self) -> None:
        if self._worker is not None:
            return
        self._pending_message = None
        self._pending_message_card = None
        self._begin_conversation()

    def _show_history(self) -> None:
        if self._worker is not None:
            return
        conversations = self.history.list_conversations()
        if not conversations:
            QMessageBox.information(
                self, "Conversation history", "Your saved conversations will appear here."
            )
            return
        labels = [
            f"{item.title}  ·  {item.updated_at.astimezone().strftime('%Y-%m-%d %H:%M')}  ·  {item.id.hex[-6:]}"
            for item in conversations
        ]
        selected, accepted = QInputDialog.getItem(
            self, "Conversation history", "Choose a saved conversation:", labels, 0, False
        )
        if not accepted or not selected:
            return
        conversation = conversations[labels.index(selected)]
        action, accepted = QInputDialog.getItem(
            self,
            "Conversation actions",
            f"What would you like to do with '{conversation.title}'?",
            ["Open", "Rename", "Delete"],
            0,
            False,
        )
        if not accepted:
            return
        if action == "Rename":
            title, confirmed = QInputDialog.getText(
                self, "Rename conversation", "New conversation name:", text=conversation.title
            )
            if confirmed:
                try:
                    self.history.rename_conversation(conversation.id, title)
                except ValueError as exc:
                    QMessageBox.warning(self, "Could not rename conversation", str(exc))
            return
        if action == "Delete":
            answer = QMessageBox.question(
                self,
                "Delete conversation",
                f"Delete '{conversation.title}' and its saved messages? This cannot be undone.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Cancel,
            )
            if answer == QMessageBox.StandardButton.Yes:
                self.history.delete_conversation(conversation.id)
                if self.current_conversation_id == conversation.id:
                    self._begin_conversation()
            return

        self.current_conversation_id = conversation.id
        self._clear_conversation_view()
        self.messages = self.history.get_messages(conversation.id)
        if not self.messages:
            self.conversation_layout.addStretch(1)
            self.conversation_layout.addWidget(
                self._build_hero(), alignment=Qt.AlignmentFlag.AlignHCenter
            )
            self.conversation_layout.addStretch(1)
        else:
            for message in self.messages:
                speaker = "YOU" if message.role == "user" else "AURALITH"
                self._add_message(speaker, message.content)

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
            "Profiles are stored locally in the Auralith application configuration. This build "
            "supports local Ollama profiles only; cloud providers and credential management are not implemented.",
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
