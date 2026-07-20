"""Nova UI — PyQt6 modern chat interface."""

import json
from pathlib import Path

from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QIcon, QPalette, QPixmap
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpacerItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from aegis_tts import VOICES

THEMES = {
    "dark": {
        "bg": "#0d1117",
        "surface": "#161b22",
        "surface2": "#21262d",
        "primary": "#58a6ff",
        "text": "#f0f6fc",
        "text_sec": "#8b949e",
        "user_bubble": "#1f6feb",
        "ai_bubble": "#21262d",
        "border": "#30363d",
    },
    "light": {
        "bg": "#ffffff",
        "surface": "#f6f8fa",
        "surface2": "#eaeef2",
        "primary": "#0969da",
        "text": "#1f2328",
        "text_sec": "#656d76",
        "user_bubble": "#0969da",
        "ai_bubble": "#f6f8fa",
        "border": "#d0d7de",
    },
    "purple": {
        "bg": "#0d0418",
        "surface": "#1a0a2e",
        "surface2": "#2d1152",
        "primary": "#a855f7",
        "text": "#f0e6ff",
        "text_sec": "#a78bfa",
        "user_bubble": "#7c3aed",
        "ai_bubble": "#1a0a2e",
        "border": "#3b1f6e",
    },
}


class BubbleWidget(QFrame):
    def __init__(self, text: str, is_user: bool, theme: dict):
        super().__init__()
        self.setObjectName("bubble")
        bg = theme["user_bubble"] if is_user else theme["ai_bubble"]
        align = "right" if is_user else "left"

        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 4, 8, 4)

        if not is_user:
            layout.addSpacing(48)

        label = QLabel(text)
        label.setWordWrap(True)
        label.setStyleSheet(
            f"""
            color: {'#ffffff' if is_user else theme['text']};
            font-size: 14px;
            padding: 8px 12px;
            border-radius: 12px;
            background-color: {bg};
            max-width: 500px;
        """
        )
        layout.addWidget(label)

        if is_user:
            layout.addSpacing(48)

        self.setLayout(layout)


class ChatArea(QScrollArea):
    def __init__(self, theme: dict):
        super().__init__()
        self.theme = theme
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setStyleSheet(f"background-color: {theme['bg']}; border: none;")

        self.container = QWidget()
        self.layout = QVBoxLayout(self.container)
        self.layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.layout.setSpacing(4)
        self.layout.addStretch()

        self.setWidget(self.container)

    def add_message(self, text: str, is_user: bool):
        bubble = BubbleWidget(text, is_user, self.theme)
        self.layout.insertWidget(self.layout.count() - 1, bubble)
        QTimer.singleShot(50, self._scroll_to_bottom)

    def _scroll_to_bottom(self):
        sb = self.verticalScrollBar()
        sb.setValue(sb.maximum())


class SettingsDialog(QDialog):
    saved = pyqtSignal(dict)

    def __init__(self, config: dict, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Aegis Settings")
        self.setMinimumWidth(420)
        self.setStyleSheet(
            """
            QDialog { background-color: #161b22; color: #f0f6fc; }
            QLabel { color: #f0f6fc; font-size: 13px; }
            QLineEdit, QComboBox { background: #21262d; color: #f0f6fc; 
                border: 1px solid #30363d; padding: 6px; border-radius: 6px; }
            QCheckBox { color: #f0f6fc; }
        """
        )

        self.config = config.copy()
        layout = QFormLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(20, 20, 20, 20)

        title = QLabel("⚙️ Aegis Configuration")
        title.setStyleSheet("font-size: 18px; font-weight: bold; padding-bottom: 12px;")
        layout.addRow(title)

        self.api_key = QLineEdit(config.get("api_key", ""))
        self.api_key.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addRow("API Key:", self.api_key)

        self.base_url = QLineEdit(config.get("base_url", ""))
        layout.addRow("Base URL:", self.base_url)

        self.model = QLineEdit(config.get("model", ""))
        layout.addRow("Model:", self.model)

        self.voice = QComboBox()
        self.voice.addItems(list(VOICES.keys()))
        idx = self.voice.findText(config.get("voice", "Charon"))
        if idx >= 0:
            self.voice.setCurrentIndex(idx)
        layout.addRow("Voice:", self.voice)

        self.theme = QComboBox()
        self.theme.addItems(list(THEMES.keys()))
        idx = self.theme.findText(config.get("theme", "dark"))
        if idx >= 0:
            self.theme.setCurrentIndex(idx)
        layout.addRow("Theme:", self.theme)

        self.stt_cb = QCheckBox("Enable voice input")
        self.stt_cb.setChecked(config.get("stt_enabled", True))
        layout.addRow("", self.stt_cb)

        self.tts_cb = QCheckBox("Enable voice output")
        self.tts_cb.setChecked(config.get("tts_enabled", True))
        layout.addRow("", self.tts_cb)

        self.user_name = QLineEdit(config.get("user_name", ""))
        layout.addRow("Your Name:", self.user_name)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._on_save)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def _on_save(self):
        self.config["api_key"] = self.api_key.text().strip()
        self.config["base_url"] = self.base_url.text().strip()
        self.config["model"] = self.model.text().strip()
        self.config["voice"] = self.voice.currentText()
        self.config["theme"] = self.theme.currentText()
        self.config["stt_enabled"] = self.stt_cb.isChecked()
        self.config["tts_enabled"] = self.tts_cb.isChecked()
        self.config["user_name"] = self.user_name.text().strip()
        self.saved.emit(self.config)
        self.accept()


class AegisUI(QMainWindow):
    send_text = pyqtSignal(str)
    toggle_voice = pyqtSignal()
    open_settings = pyqtSignal()

    # Thread-safe signals for cross-thread UI updates
    sig_stream_start = pyqtSignal()
    sig_stream_chunk = pyqtSignal(str)
    sig_stream_end = pyqtSignal(str)
    sig_add_message = pyqtSignal(str, bool)
    sig_set_status = pyqtSignal(str)
    sig_set_mic = pyqtSignal(bool)
    sig_set_tool_log = pyqtSignal(str)

    def __init__(self, config: dict):
        super().__init__()
        self.config = config
        self.theme_name = config.get("theme", "dark")
        self.theme = THEMES.get(self.theme_name, THEMES["dark"])
        self._stream_label = None
        self._setup_ui()
        self._connect_signals()

    def _connect_signals(self):
        self.sig_stream_start.connect(self._on_stream_start)
        self.sig_stream_chunk.connect(self._on_stream_chunk)
        self.sig_stream_end.connect(self._on_stream_end)
        self.sig_add_message.connect(self._on_add_message)
        self.sig_set_status.connect(self._on_set_status)
        self.sig_set_mic.connect(self._on_set_mic)
        self.sig_set_tool_log.connect(self._on_tool_log_text)

    # --- Signal slots (run on main thread) ---
    def _on_stream_start(self):
        bubble = QWidget()
        bubble.setObjectName("bubble")
        layout = QHBoxLayout(bubble)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.addSpacing(48)
        label = QLabel("")
        label.setWordWrap(True)
        label.setStyleSheet(
            f"color: {self.theme['text']}; font-size: 14px; padding: 8px 12px; "
            f"border-radius: 12px; background-color: {self.theme['ai_bubble']}; "
            f"max-width: 500px;"
        )
        layout.addWidget(label)
        bubble.setLayout(layout)
        self.chat.layout.insertWidget(self.chat.layout.count() - 1, bubble)
        self._stream_label = label

    def _on_stream_chunk(self, text: str):
        if self._stream_label:
            self._stream_label.setText(text)

    def _on_stream_end(self, text: str):
        if self._stream_label:
            self._stream_label.setText(text)
            self._stream_label = None

    def _on_add_message(self, text: str, is_user: bool):
        self.chat.add_message(text, is_user)

    def _on_set_status(self, status: str):
        colors = {
            "listening": self.theme["primary"],
            "speaking": "#22c55e",
            "thinking": "#eab308",
            "idle": self.theme["text_sec"],
            "error": "#ef4444",
        }
        color = colors.get(status, self.theme["text_sec"])
        self.status_dot.setStyleSheet(f"color: {color}; font-size: 18px;")
        labels = {
            "listening": "Listening...",
            "speaking": "Speaking...",
            "thinking": "Thinking...",
            "idle": "Aegis",
            "error": "Error",
        }
        label = labels.get(status, "Aegis")
        if status == "listening" and self.config.get("stt_enabled"):
            label = "🎤 Listening..."
        self.status_label.setText(label)
        QApplication.processEvents()

    def _on_set_mic(self, active: bool):
        if active:
            self.mic_btn.setStyleSheet(
                f"QPushButton {{ background: {self.theme['primary']}; color: white; "
                f"border: none; border-radius: 20px; font-size: 16px; }}"
            )
        else:
            self.mic_btn.setStyleSheet(self._btn_style())

    def _on_tool_log_text(self, text: str):
        self.status_label.setText(text[:40])

    # --- End signal slots ---

    def _setup_ui(self):
        self.setWindowTitle("Aegis")
        self.setMinimumSize(480, 640)
        self.resize(520, 720)

        # Central widget
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Header
        header = QWidget()
        header.setFixedHeight(52)
        header.setStyleSheet(f"background-color: {self.theme['surface']}; border-bottom: 1px solid {self.theme['border']};")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(12, 4, 12, 4)

        self.status_dot = QLabel("●")
        self.status_dot.setStyleSheet(f"color: {self.theme['primary']}; font-size: 18px;")
        header_layout.addWidget(self.status_dot)

        self.status_label = QLabel("Aegis")
        self.status_label.setStyleSheet(f"color: {self.theme['text']}; font-size: 15px; font-weight: bold;")
        header_layout.addWidget(self.status_label)

        header_layout.addStretch()

        self.model_label = QLabel(self.config.get("model", "").split("/")[-1][:20])
        self.model_label.setStyleSheet(f"color: {self.theme['text_sec']}; font-size: 12px; padding-right: 8px;")
        header_layout.addWidget(self.model_label)

        settings_btn = QPushButton("⚙")
        settings_btn.setFixedSize(32, 32)
        settings_btn.setStyleSheet(f"""
            QPushButton {{ background: {self.theme['surface2']}; color: {self.theme['text']}; 
                border: 1px solid {self.theme['border']}; border-radius: 16px; font-size: 16px; }}
            QPushButton:hover {{ background: {self.theme['primary']}; color: white; }}
        """)
        settings_btn.clicked.connect(self.open_settings.emit)
        header_layout.addWidget(settings_btn)

        main_layout.addWidget(header)

        # Chat area
        self.chat = ChatArea(self.theme)
        main_layout.addWidget(self.chat, 1)

        self.chat.add_message(
            "✨ Hello! I'm Aegis, your expert AI assistant.\nAsk me anything, or use the mic to speak.",
            False,
        )

        # Input area
        input_widget = QWidget()
        input_widget.setStyleSheet(f"background-color: {self.theme['surface']}; border-top: 1px solid {self.theme['border']};")
        input_layout = QHBoxLayout(input_widget)
        input_layout.setContentsMargins(8, 8, 8, 8)
        input_layout.setSpacing(6)

        self.mic_btn = QPushButton("🎤")
        self.mic_btn.setFixedSize(40, 40)
        self.mic_btn.setToolTip("Toggle voice input")
        self.mic_btn.setStyleSheet(self._btn_style())
        self.mic_btn.clicked.connect(self.toggle_voice.emit)
        input_layout.addWidget(self.mic_btn)

        self.input_field = QLineEdit()
        self.input_field.setPlaceholderText("Type a message...")
        self.input_field.setStyleSheet(f"""
            QLineEdit {{ background: {self.theme['surface2']}; color: {self.theme['text']}; 
                border: 1px solid {self.theme['border']}; border-radius: 20px; 
                padding: 8px 16px; font-size: 14px; }}
            QLineEdit:focus {{ border-color: {self.theme['primary']}; }}
        """)
        self.input_field.returnPressed.connect(self._on_send)
        input_layout.addWidget(self.input_field, 1)

        self.send_btn = QPushButton("→")
        self.send_btn.setFixedSize(40, 40)
        self.send_btn.setToolTip("Send")
        self.send_btn.setStyleSheet(self._btn_style())
        self.send_btn.clicked.connect(self._on_send)
        input_layout.addWidget(self.send_btn)

        main_layout.addWidget(input_widget)

        # Global dark background
        self.setStyleSheet(f"background-color: {self.theme['bg']};")

    def _btn_style(self) -> str:
        return f"""
            QPushButton {{ background: {self.theme['surface2']}; color: {self.theme['text']}; 
                border: 1px solid {self.theme['border']}; border-radius: 20px; font-size: 16px; }}
            QPushButton:hover {{ background: {self.theme['primary']}; color: white; }}
        """

    def _on_send(self):
        text = self.input_field.text().strip()
        if text:
            self.input_field.clear()
            self.chat.add_message(text, True)
            self.send_text.emit(text)

    def set_status(self, status: str):
        colors = {
            "listening": self.theme["primary"],
            "speaking": "#22c55e",
            "thinking": "#eab308",
            "idle": self.theme["text_sec"],
            "error": "#ef4444",
        }
        color = colors.get(status, self.theme["text_sec"])
        self.status_dot.setStyleSheet(f"color: {color}; font-size: 18px;")

        labels = {
            "listening": "Listening...",
            "speaking": "Speaking...",
            "thinking": "Thinking...",
            "idle": "Aegis",
            "error": "Error",
        }
        label = labels.get(status, "Aegis")
        if status == "listening" and self.config.get("stt_enabled"):
            label = "🎤 Listening..."

        self.status_label.setText(label)
        QApplication.processEvents()

    def add_ai_message(self, text: str, finalize: bool = True):
        if finalize:
            self.chat.add_message(text, False)
            self.set_status("listening")

    def set_mic_active(self, active: bool):
        if active:
            self.mic_btn.setStyleSheet(
                f"""
                QPushButton {{ background: {self.theme['primary']}; color: white; 
                    border: none; border-radius: 20px; font-size: 16px; }}
            """
            )
            self.set_status("listening")
        else:
            self.mic_btn.setStyleSheet(self._btn_style())

    def show_settings(self):
        dialog = SettingsDialog(self.config, self)
        dialog.saved.connect(self._on_settings_saved)
        dialog.exec()

    def _on_settings_saved(self, cfg: dict):
        self.config.update(cfg)
        self.model_label.setText(cfg.get("model", "").split("/")[-1][:20])
        theme = THEMES.get(cfg.get("theme", "dark"), THEMES["dark"])
        self.chat.theme = theme
        # Simple update — full theme refresh would require rebuilding UI
        self.status_label.setStyleSheet(f"color: {theme['text']}; font-size: 15px; font-weight: bold;")

    def clear_chat(self):
        layout = self.chat.layout
        while layout.count() > 1:
            item = layout.takeAt(0)
            if item and item.widget():
                item.widget().deleteLater()
        self._stream_label = None

    def start_stream(self) -> QLabel:
        """Create an empty AI bubble and return the label for streaming."""
        bubble = QWidget()
        bubble.setObjectName("bubble")
        layout = QHBoxLayout(bubble)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.addSpacing(48)

        label = QLabel("")
        label.setWordWrap(True)
        label.setStyleSheet(
            f"""
            color: {self.theme['text']};
            font-size: 14px;
            padding: 8px 12px;
            border-radius: 12px;
            background-color: {self.theme['ai_bubble']};
            max-width: 500px;
        """
        )
        layout.addWidget(label)
        bubble.setLayout(layout)

        self.chat.layout.insertWidget(self.chat.layout.count() - 1, bubble)
        self._stream_label = label
        return label

    def update_stream(self, text: str):
        if self._stream_label:
            self._stream_label.setText(text)

    def finish_stream(self, text: str):
        if self._stream_label:
            self._stream_label.setText(text)
            self._stream_label = None
