from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal, QSettings, QTimer
from PySide6.QtGui import QAction, QCloseEvent, QColor, QFont, QPainter, QPen, QRadialGradient
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QFrame, QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QMainWindow, QMenu, QMessageBox, QPushButton, QScrollArea,
    QSizePolicy, QStyle, QSystemTrayIcon, QVBoxLayout, QWidget
)

from ai.engine import AIEngine
from core.memory import Memory, parse_remember_request
from core.services.settings import Settings
from core.services.windows_automation import WindowsAutomation
from voice.gui_worker import VoiceWorker


class AIWorker(QThread):
    completed = Signal(str)
    failed = Signal(str)

    def __init__(self, prompt: str, history: list[dict[str, str]], parent=None, memory_context: str = ""):
        super().__init__(parent)
        self.prompt = prompt
        self.history = history
        self.memory_context = memory_context

    def run(self) -> None:
        engine = None
        try:
            engine = AIEngine(Settings.from_environment())
            if not engine.available:
                self.failed.emit("O provedor de inteligência artificial não está disponível. Verifique a configuração.")
                return
            answer = engine.ask(
                self.prompt,
                conversation_history=self.history,
                memory_context=self.memory_context,
            )
            if answer:
                self.completed.emit(answer)
            else:
                self.failed.emit("O provedor de IA não retornou uma resposta. Verifique a conexão e os registros do JARVIS.")
        except Exception as exc:
            self.failed.emit(f"Falha na comunicação com a IA ({type(exc).__name__}).")
        finally:
            if engine:
                engine.close()


class MessageBubble(QFrame):
    def __init__(self, role: str, content: str):
        super().__init__()
        self.setObjectName("message_" + role)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(14, 10, 14, 10)
        outer.setSpacing(5)
        label = QLabel("DIRETOR" if role == "user" else "J.A.R.V.I.S")
        label.setObjectName("message_author")
        body = QLabel(content)
        body.setObjectName("message_body")
        body.setWordWrap(True)
        body.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        body.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        outer.addWidget(label)
        outer.addWidget(body)
        self.setMaximumWidth(760)


class VoiceOrb(QWidget):
    """Esfera holográfica central, reativa ao áudio e aos estados do JARVIS."""

    clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(500, 500)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Clique esquerdo: escuta JARVIS | Arraste com botão direito: mover esfera")
        self._drag_offset = None
        self.level = 0.0
        self.target_level = 0.0
        self.spectrum = [0.0] * 32
        self.phase = 0.0
        self.state = "idle"
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._animate)
        self.timer.start(33)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
            event.accept()
            return
        if event.button() == Qt.MouseButton.RightButton:
            self._drag_offset = event.globalPosition().toPoint() - self.window().frameGeometry().topLeft()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._drag_offset is not None and event.buttons() & Qt.MouseButton.RightButton:
            self.window().move(event.globalPosition().toPoint() - self._drag_offset)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.RightButton:
            self._drag_offset = None
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def set_audio_level(self, value: float):
        self.target_level = max(0.0, min(1.0, float(value)))

    def set_spectrum(self, values):
        try:
            self.spectrum = [max(0.0, min(1.0, float(value))) for value in list(values)[:32]]
            self.spectrum += [0.0] * (32 - len(self.spectrum))
        except (TypeError, ValueError):
            self.spectrum = [0.0] * 32

    def set_state(self, state: str):
        self.state = state
        if state != "listening":
            self.target_level = 0.0
        self.update()

    def _animate(self):
        import math
        self.phase += 0.055
        if self.state == "speaking":
            self.target_level = 0.25 + 0.18 * (0.5 + 0.5 * math.sin(self.phase * 2.1))
        elif self.state == "thinking":
            self.target_level = 0.12 + 0.07 * (0.5 + 0.5 * math.sin(self.phase * 0.8))
        elif self.state != "listening":
            self.target_level = 0.035
        self.level += (self.target_level - self.level) * 0.20
        self.update()

    def paintEvent(self, _event):
        import math
        from PySide6.QtCore import QPointF, QRectF

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        side = min(self.width(), self.height())
        center = QPointF(self.width() / 2, self.height() / 2)
        scale = min(1.0, side / 560.0)
        palette = {
            "listening": QColor("#42dcff"),
            "thinking": QColor("#a58bff"),
            "speaking": QColor("#58f2c5"),
            "processing": QColor("#ffc46d"),
            "idle": QColor("#3999c7"),
        }
        color = palette.get(self.state, palette["idle"])
        pulse = 1.0 + self.level * 0.10 + 0.012 * math.sin(self.phase * 1.4)
        radius = 142 * scale * pulse

        # Halo amplo e difuso.
        glow = QRadialGradient(center, 260 * scale)
        glow.setColorAt(0.0, QColor(color.red(), color.green(), color.blue(), 62))
        glow.setColorAt(0.48, QColor(color.red(), color.green(), color.blue(), 24))
        glow.setColorAt(1.0, QColor(color.red(), color.green(), color.blue(), 0))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(glow)
        painter.drawEllipse(QRectF(center.x()-260*scale, center.y()-260*scale, 520*scale, 520*scale))

        # Anéis orbitais externos.
        for index, width in enumerate((1.4, 1.0, 0.8)):
            orbit = radius + (27 + index * 18) * scale
            pen = QPen(QColor(color.red(), color.green(), color.blue(), 105 - index * 22), width * scale)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            rect = QRectF(center.x()-orbit, center.y()-orbit, orbit*2, orbit*2)
            painter.drawArc(rect, int((self.phase * 18 + index * 67) * 16), int((225 - index * 28) * 16))

        # Núcleo esférico com profundidade.
        shell = QRadialGradient(QPointF(center.x()-42*scale, center.y()-54*scale), radius*1.45)
        shell.setColorAt(0.0, QColor("#e9fdff"))
        shell.setColorAt(0.12, color.lighter(190))
        shell.setColorAt(0.38, color)
        shell.setColorAt(0.72, color.darker(250))
        shell.setColorAt(1.0, QColor("#020813"))
        painter.setPen(QPen(QColor(color.red(), color.green(), color.blue(), 220), 1.8*scale))
        painter.setBrush(shell)
        painter.drawEllipse(QRectF(center.x()-radius, center.y()-radius, radius*2, radius*2))

        # Núcleo luminoso interno.
        core_radius = radius * (0.42 + self.level * 0.025)
        core = QRadialGradient(QPointF(center.x()-12*scale, center.y()-16*scale), core_radius*1.8)
        core.setColorAt(0.0, QColor("#ffffff"))
        core.setColorAt(0.20, color.lighter(175))
        core.setColorAt(0.62, color.darker(125))
        core.setColorAt(1.0, QColor(color.red(), color.green(), color.blue(), 0))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(core)
        painter.drawEllipse(QRectF(center.x()-core_radius, center.y()-core_radius, core_radius*2, core_radius*2))

        # 64 pulsos espectrais ao redor da esfera.
        painter.setBrush(Qt.BrushStyle.NoBrush)
        for index in range(64):
            angle = (2 * math.pi * index / 64) + self.phase * 0.10
            wave = 0.5 + 0.5 * math.sin(index * 0.57 + self.phase * 1.7)
            measured = self.spectrum[index % 32] if self.state == "listening" else (
                0.24 + 0.42 * wave if self.state == "speaking" else 0.08 + 0.12 * wave
            )
            inner_r = radius + 13 * scale
            outer_r = inner_r + (5 + measured * 31) * scale
            painter.setPen(QPen(QColor(color.red(), color.green(), color.blue(), 175), max(1.0, 1.5*scale)))
            painter.drawLine(
                QPointF(center.x()+math.cos(angle)*inner_r, center.y()+math.sin(angle)*inner_r),
                QPointF(center.x()+math.cos(angle)*outer_r, center.y()+math.sin(angle)*outer_r),
            )

        label = {
            "listening": "ESCUTANDO",
            "thinking": "PROCESSANDO",
            "speaking": "JARVIS FALANDO",
            "processing": "ANALISANDO",
            "idle": "J.A.R.V.I.S",
        }.get(self.state, "J.A.R.V.I.S")
        painter.setPen(QPen(QColor("#c7efff"), 1))
        painter.setFont(QFont("Segoe UI", max(9, int(11*scale)), QFont.Weight.DemiBold))
        painter.drawText(
            QRectF(0, center.y()+radius+54*scale, self.width(), 26*scale),
            Qt.AlignmentFlag.AlignHCenter,
            label,
        )
        painter.end()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings = Settings.from_environment()
        self.preferences = QSettings("Brobond", "JARVIS")
        self._quit_requested = False
        self.memory = Memory(self.settings.database_path)
        existing_sessions = self.memory.list_sessions(1)
        self.session_id = (
            existing_sessions[0]["id"]
            if existing_sessions
            else self.memory.create_session()
        )
        self.worker: AIWorker | None = None
        self.voice_worker: VoiceWorker | None = None
        self._pending_text_message: str | None = None
        self._build_ui()
        self.auto_listen_checkbox.setChecked(
            self.preferences.value("voice/auto_listen", False, type=bool)
        )
        self.startup_checkbox.setChecked(self._startup_script().is_file())
        self._create_tray()
        self._load_sessions()
        self._restore_current_session()
        self._set_status("CONECTADO" if self.settings.ai_enabled else "IA OFFLINE")
        if self.auto_listen_checkbox.isChecked():
            QTimer.singleShot(1800, self._toggle_voice)

    def _build_ui(self):
        self.setWindowTitle("J.A.R.V.I.S | Central de Comando")
        self.setWindowFlags(Qt.WindowType.Window)
        screen = QApplication.primaryScreen()
        available = screen.availableGeometry() if screen else None
        target_width = min(1380, max(1020, available.width() - 40)) if available else 1280
        target_height = min(860, max(660, available.height() - 40)) if available else 780
        self.setMinimumSize(1020, 660)
        self.resize(target_width, target_height)

        central = QWidget()
        central.setObjectName("root")
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(18, 16, 18, 16)
        root.setSpacing(14)

        header = QFrame()
        header.setObjectName("header")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(20, 13, 20, 13)
        header_layout.setSpacing(12)
        brand = QLabel("J.A.R.V.I.S")
        brand.setObjectName("brand")
        subtitle = QLabel("CENTRAL DE INTELIGÊNCIA PESSOAL")
        subtitle.setObjectName("eyebrow")
        brand_group = QVBoxLayout()
        brand_group.setSpacing(1)
        brand_group.addWidget(brand)
        brand_group.addWidget(subtitle)
        header_layout.addLayout(brand_group)
        header_layout.addStretch(1)
        self.status = QLabel("INICIALIZANDO")
        self.status.setObjectName("statusPill")
        header_layout.addWidget(QLabel("●"))
        header_layout.addWidget(self.status)
        root.addWidget(header)

        body = QHBoxLayout()
        body.setSpacing(14)
        root.addLayout(body, 1)

        sidebar = QFrame()
        sidebar.setObjectName("panel")
        sidebar.setFixedWidth(226)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(14, 18, 14, 16)
        side.setSpacing(11)
        side_title = QLabel("WORKSPACE")
        side_title.setObjectName("eyebrow")
        side.addWidget(side_title)
        self.new_session_button = QPushButton("+  Nova conversa")
        self.new_session_button.setObjectName("primaryButton")
        self.new_session_button.clicked.connect(self._new_session)
        side.addWidget(self.new_session_button)
        sessions_title = QLabel("HISTÓRICO DE CONVERSAS")
        sessions_title.setObjectName("eyebrow")
        side.addWidget(sessions_title)
        self.sessions = QListWidget()
        self.sessions.setObjectName("sessions")
        self.sessions.setSpacing(4)
        self.sessions.currentItemChanged.connect(self._session_selected)
        side.addWidget(self.sessions, 1)
        side_note = QLabel("As conversas são armazenadas localmente.")
        side_note.setObjectName("muted")
        side_note.setWordWrap(True)
        side.addWidget(side_note)
        body.addWidget(sidebar)

        center_panel = QFrame()
        center_panel.setObjectName("panel")
        center = QVBoxLayout(center_panel)
        center.setContentsMargins(18, 16, 18, 16)
        center.setSpacing(12)
        center_heading = QHBoxLayout()
        heading = QLabel("CENTRAL DE COMANDO")
        heading.setObjectName("sectionTitle")
        self.voice_state_label = QLabel("NÚCLEO EM ESPERA")
        self.voice_state_label.setObjectName("muted")
        center_heading.addWidget(heading)
        center_heading.addStretch(1)
        center_heading.addWidget(self.voice_state_label)
        center.addLayout(center_heading)

        orb_stage = QFrame()
        orb_stage.setObjectName("orbStage")
        orb_layout = QVBoxLayout(orb_stage)
        orb_layout.setContentsMargins(8, 4, 8, 4)
        orb_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.voice_orb = VoiceOrb()
        self.voice_orb.setMinimumSize(260, 260)
        self.voice_orb.setMaximumHeight(310)
        self.voice_orb.clicked.connect(self._toggle_voice)
        orb_layout.addWidget(self.voice_orb, 0, Qt.AlignmentFlag.AlignCenter)
        center.addWidget(orb_stage, 0)

        conversation_header = QHBoxLayout()
        conversation_title = QLabel("CONVERSA ATUAL")
        conversation_title.setObjectName("sectionTitle")
        conversation_hint = QLabel("CONTEXTO PERSISTENTE")
        conversation_hint.setObjectName("muted")
        conversation_header.addWidget(conversation_title)
        conversation_header.addStretch(1)
        conversation_header.addWidget(conversation_hint)
        center.addLayout(conversation_header)

        self.chat_scroll = QScrollArea()
        self.chat_scroll.setObjectName("chatScroll")
        self.chat_scroll.setWidgetResizable(True)
        self.chat_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.chat_panel = QWidget()
        self.chat_panel.setObjectName("chatPanel")
        self.chat_layout = QVBoxLayout(self.chat_panel)
        self.chat_layout.setContentsMargins(8, 8, 8, 8)
        self.chat_layout.setSpacing(10)
        self.chat_layout.addStretch(1)
        self.chat_scroll.setWidget(self.chat_panel)
        center.addWidget(self.chat_scroll, 1)

        composer = QHBoxLayout()
        composer.setSpacing(9)
        self.prompt_input = QLineEdit()
        self.prompt_input.setObjectName("promptInput")
        self.prompt_input.setPlaceholderText("Escreva uma mensagem para o JARVIS...")
        self.prompt_input.returnPressed.connect(self._send_message)
        composer.addWidget(self.prompt_input, 1)
        self.brainstorm_button = QPushButton("Brainstorm")
        self.brainstorm_button.setToolTip("Iniciar um conselho de decisão com Anjo, Demônio e Juiz")
        self.brainstorm_button.clicked.connect(self._prepare_brainstorm)
        composer.addWidget(self.brainstorm_button)
        self.voice_button = QPushButton("🎙  Ativar voz")
        self.voice_button.setObjectName("secondaryButton")
        self.voice_button.clicked.connect(self._toggle_voice)
        composer.addWidget(self.voice_button)
        self.send_button = QPushButton("Enviar  ➤")
        self.send_button.setObjectName("primaryButton")
        self.send_button.clicked.connect(self._send_message)
        composer.addWidget(self.send_button)
        center.addLayout(composer)
        body.addWidget(center_panel, 1)

        rightbar = QFrame()
        rightbar.setObjectName("panel")
        rightbar.setFixedWidth(238)
        right = QVBoxLayout(rightbar)
        right.setContentsMargins(15, 18, 15, 16)
        right.setSpacing(12)
        right_title = QLabel("SISTEMA")
        right_title.setObjectName("eyebrow")
        right.addWidget(right_title)

        def metric(title: str, value: str):
            card = QFrame()
            card.setObjectName("metricCard")
            layout = QVBoxLayout(card)
            layout.setContentsMargins(12, 10, 12, 10)
            layout.setSpacing(4)
            name = QLabel(title.upper())
            name.setObjectName("eyebrow")
            result = QLabel(value)
            result.setObjectName("metricValue")
            layout.addWidget(name)
            layout.addWidget(result)
            right.addWidget(card)
            return result

        self.provider_value = metric("Provedor de IA", self.settings.ai_provider.upper())
        self.voice_value = metric("Sistema de voz", "PRONTO PARA ATIVAR")
        self.memory_value = metric("Memória local", "SQLITE · FTS5")
        self.agent_value = metric("Política de automação", "CONFIRMAÇÃO EXPLÍCITA")
        right.addStretch(1)
        preferences_title = QLabel("PREFERÊNCIAS")
        preferences_title.setObjectName("eyebrow")
        right.addWidget(preferences_title)
        self.auto_listen_checkbox = QCheckBox("Ativar voz ao iniciar")
        self.auto_listen_checkbox.toggled.connect(self._set_auto_listen)
        right.addWidget(self.auto_listen_checkbox)
        self.startup_checkbox = QCheckBox("Iniciar com Windows")
        self.startup_checkbox.toggled.connect(self._set_start_with_windows)
        right.addWidget(self.startup_checkbox)
        config_button = QPushButton("Configurar IA e voz")
        config_button.clicked.connect(self._configure_ai_voice)
        right.addWidget(config_button)
        diagnostic_button = QPushButton("Diagnóstico")
        diagnostic_button.clicked.connect(self._show_diagnostics)
        right.addWidget(diagnostic_button)
        clear_chat_button = QPushButton("Limpar conversa atual")
        clear_chat_button.clicked.connect(self._clear_current_history)
        right.addWidget(clear_chat_button)
        clear_memory_button = QPushButton("Apagar memórias salvas")
        clear_memory_button.clicked.connect(self._clear_memories)
        right.addWidget(clear_memory_button)
        privacy_note = QLabel("Ações sensíveis continuam exigindo confirmação explícita.")
        privacy_note.setObjectName("muted")
        privacy_note.setWordWrap(True)
        right.addWidget(privacy_note)
        body.addWidget(rightbar)

        self.setStyleSheet("""
            QMainWindow, QWidget#root { background: #080e18; color: #e8f2ff; }
            QFrame#header, QFrame#panel { background: #101a29; border: 1px solid #20334a; border-radius: 14px; }
            QFrame#orbStage { background: #0b1422; border: 1px solid #1c3047; border-radius: 12px; }
            QLabel#brand { color: #eaf8ff; font: 700 22pt "Segoe UI"; letter-spacing: 2px; }
            QLabel#eyebrow { color: #6e91ad; font: 700 8pt "Segoe UI"; letter-spacing: 1.2px; }
            QLabel#sectionTitle { color: #dceeff; font: 700 10pt "Segoe UI"; letter-spacing: 1px; }
            QLabel#muted { color: #7891a8; font: 9pt "Segoe UI"; }
            QLabel#statusPill { color: #70e5c1; background: #102d2d; border: 1px solid #20554e; border-radius: 9px; padding: 6px 10px; font: 700 8pt "Segoe UI"; }
            QFrame#metricCard { background: #0c1624; border: 1px solid #1b2e43; border-radius: 10px; }
            QLabel#metricValue { color: #a9dfff; font: 700 10pt "Segoe UI"; }
            QListWidget#sessions { background: transparent; border: 0; color: #b9cadd; outline: 0; }
            QListWidget#sessions::item { padding: 10px 8px; border-radius: 7px; }
            QListWidget#sessions::item:selected { background: #17324a; color: #80dcff; }
            QScrollArea#chatScroll { background: #0b1421; border: 1px solid #1b2e43; border-radius: 10px; }
            QWidget#chatPanel { background: transparent; }
            QFrame[objectName^="message_"] { background: #122238; border: 1px solid #203b56; border-radius: 10px; }
            QLabel#message_author { color: #69cfff; font: 700 8pt "Segoe UI"; }
            QLabel#message_body { color: #e0eaf5; font: 10pt "Segoe UI"; }
            QLineEdit#promptInput { background: #0b1421; color: #edf6ff; border: 1px solid #29445f; border-radius: 9px; padding: 12px 14px; font: 10pt "Segoe UI"; }
            QLineEdit#promptInput:focus { border: 1px solid #42bde8; }
            QPushButton { border: 0; border-radius: 9px; padding: 10px 13px; font: 700 9pt "Segoe UI"; }
            QPushButton#primaryButton { background: #087fae; color: white; }
            QPushButton#primaryButton:hover { background: #0b9acb; }
            QPushButton#secondaryButton { background: #1a2d43; color: #b9ddf5; border: 1px solid #2b4b67; }
            QPushButton#secondaryButton:hover { background: #223e59; }
            QCheckBox { color: #a9bfd2; spacing: 8px; font: 9pt "Segoe UI"; }
            QCheckBox::indicator { width: 15px; height: 15px; }
            QScrollBar:vertical { background: #0b1421; width: 8px; margin: 2px; }
            QScrollBar::handle:vertical { background: #29445f; border-radius: 4px; min-height: 24px; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
        """)

    def _startup_script(self) -> Path:
        appdata = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
        return (
            appdata / "Microsoft" / "Windows" / "Start Menu" /
            "Programs" / "Startup" / "JARVIS-Startup.cmd"
        )

    def _set_auto_listen(self, enabled: bool):
        self.preferences.setValue("voice/auto_listen", bool(enabled))

    def _set_start_with_windows(self, enabled: bool):
        script = self._startup_script()
        try:
            if enabled:
                root = Path(__file__).resolve().parents[2]
                pythonw = root / ".venv" / "Scripts" / "pythonw.exe"
                entrypoint = root / "scripts" / "start_jarvis_groq.py"
                if not pythonw.is_file() or not entrypoint.is_file():
                    raise FileNotFoundError("Executável Python ou inicializador Groq não encontrado.")
                script.parent.mkdir(parents=True, exist_ok=True)
                content = (
                    "@echo off\r\n"
                    f'start "" "{pythonw}" "{entrypoint}" --background\r\n'
                )
                script.write_text(content, encoding="utf-8")
            elif script.is_file():
                script.unlink()
        except OSError as exc:
            self.startup_checkbox.blockSignals(True)
            self.startup_checkbox.setChecked(not enabled)
            self.startup_checkbox.blockSignals(False)
            QMessageBox.warning(
                self, "Inicialização do JARVIS",
                f"Não foi possível atualizar a inicialização automática ({type(exc).__name__})."
            )

    def _create_tray(self):
        self.tray = None
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        icon = self.style().standardIcon(QStyle.StandardPixmap.SP_ComputerIcon)
        self.tray = QSystemTrayIcon(icon, self)
        self.tray.setToolTip("J.A.R.V.I.S — Assistente Pessoal")
        menu = QMenu(self)
        open_action = QAction("Abrir JARVIS", self)
        open_action.triggered.connect(self._show_from_tray)
        quit_action = QAction("Encerrar JARVIS", self)
        quit_action.triggered.connect(self._quit_from_tray)
        hide_action = QAction("Ocultar esfera", self)
        hide_action.triggered.connect(self.hide)
        menu.addAction(open_action)
        menu.addAction(hide_action)
        menu.addSeparator()
        menu.addAction(quit_action)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._tray_activated)
        self.tray.show()

    def _show_from_tray(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def _tray_activated(self, reason):
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self._show_from_tray()

    def _quit_from_tray(self):
        self._quit_requested = True
        self.close()

    def _set_status(self, value: str):
        self.status.setText(value)
        if hasattr(self, "voice_state_label"):
            self.voice_state_label.setText(value.upper())

    def _clear_messages(self):
        while self.chat_layout.count():
            item = self.chat_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        self.chat_layout.addStretch(1)

    def _add_message(self, role: str, content: str):
        bubble = MessageBubble(role, content)
        index = max(0, self.chat_layout.count() - 1)
        self.chat_layout.insertWidget(index, bubble, 0, Qt.AlignmentFlag.AlignRight if role == "user" else Qt.AlignmentFlag.AlignLeft)
        self.chat_scroll.verticalScrollBar().setValue(self.chat_scroll.verticalScrollBar().maximum())

    def _restore_current_session(self):
        self._clear_messages()
        history = self.memory.get_history(self.session_id, limit=100)
        if history:
            for message in history:
                self._add_message(message["role"], message["content"])
        else:
            self._add_message("assistant", "Olá, Diretor. Sou o JARVIS. Minha conexão com a inteligência artificial está pronta. Como posso ajudar?")

    def _show_welcome(self):
        self._clear_messages()
        self._add_message("assistant", "Olá, Diretor. Sou o JARVIS. Minha conexão com a inteligência artificial está pronta. Como posso ajudar?")

    def _load_sessions(self):
        self.sessions.blockSignals(True)
        self.sessions.clear()
        selected = None
        for session in self.memory.list_sessions(100):
            item = QListWidgetItem(session["title"])
            item.setData(Qt.ItemDataRole.UserRole, session["id"])
            self.sessions.addItem(item)
            if session["id"] == self.session_id:
                selected = item
        if selected:
            self.sessions.setCurrentItem(selected)
        self.sessions.blockSignals(False)

    def _new_session(self):
        if (self.worker and self.worker.isRunning()) or (self.voice_worker and self.voice_worker.isRunning()):
            return
        self.session_id = self.memory.create_session()
        self._load_sessions()
        self._show_welcome()
        self._set_status("CONECTADO" if self.settings.ai_enabled else "IA OFFLINE")

    def _session_selected(self, current, previous):
        if not current or (self.worker and self.worker.isRunning()) or (self.voice_worker and self.voice_worker.isRunning()):
            return
        session_id = current.data(Qt.ItemDataRole.UserRole)
        if not session_id or session_id == self.session_id:
            return
        self.session_id = session_id
        self._clear_messages()
        history = self.memory.get_history(session_id, limit=100)
        if not history:
            self._show_welcome()
        else:
            for message in history:
                self._add_message(message["role"], message["content"])

    def _prepare_brainstorm(self):
        existing = self.prompt_input.text().strip()
        self.prompt_input.setText("Brainstorm sobre minha ideia: " + existing)
        self.prompt_input.setFocus()

    def _configure_ai_voice(self):
        if (self.worker and self.worker.isRunning()) or (self.voice_worker and self.voice_worker.isRunning()):
            QMessageBox.information(self, "Configuração", "Pare a voz e aguarde a resposta atual antes de configurar.")
            return
        from interface.views.config_dialog import ConfigDialog
        if ConfigDialog(self).exec():
            self.settings = Settings.from_environment()
            self.provider_value.setText(self.settings.ai_provider.upper())
            self._set_status("CONECTADO" if self.settings.ai_enabled else "IA OFFLINE")

    def _show_diagnostics(self):
        from importlib.util import find_spec
        checks = [f"Provedor configurado: {self.settings.ai_provider}",
                  "IA configurada: " + ("sim" if self.settings.ai_enabled else "não"),
                  "Voz neural (pacote): " + ("instalado" if find_spec("edge_tts") else "ausente"),
                  "Modelo Vosk: " + ("encontrado" if __import__("config").VOSK_MODEL_PATH.is_dir() else "não encontrado")]
        try:
            import sounddevice as sd
            devices = sd.query_devices()
            checks.append("Entradas de áudio detectadas: " + str(sum(1 for d in devices if d["max_input_channels"] > 0)))
        except Exception:
            checks.append("Microfone: não foi possível consultar dispositivos")
        checks.append("Este diagnóstico não testa conexão, credenciais ou reprodução de áudio.")
        QMessageBox.information(self, "Diagnóstico", "\n".join(checks))

    def _clear_current_history(self):
        if (self.worker and self.worker.isRunning()) or (self.voice_worker and self.voice_worker.isRunning()):
            QMessageBox.information(self, "Privacidade", "Pare a voz e aguarde a resposta atual primeiro.")
            return
        if QMessageBox.question(self, "Apagar conversa", "Apagar permanentemente as mensagens desta conversa? Esta ação não apaga memórias salvas nem logs.") != QMessageBox.StandardButton.Yes:
            return
        self.memory.clear_session_history(self.session_id)
        self._load_sessions()
        self._restore_current_session()

    def _clear_memories(self):
        if (self.worker and self.worker.isRunning()) or (self.voice_worker and self.voice_worker.isRunning()):
            QMessageBox.information(self, "Privacidade", "Pare a voz e aguarde a resposta atual primeiro.")
            return
        if QMessageBox.question(self, "Apagar memórias", "Apagar permanentemente todas as memórias salvas? As conversas e logs não serão apagados.") != QMessageBox.StandardButton.Yes:
            return
        self.memory.clear_saved_memories()
        QMessageBox.information(self, "Privacidade", "Memórias salvas apagadas.")

    def _send_message(self):
        if self.worker and self.worker.isRunning():
            self._set_status("AGUARDE A RESPOSTA ATUAL")
            return
        prompt = self.prompt_input.text().strip()
        if not prompt:
            return
        remember_content = parse_remember_request(prompt)
        list_memories_request = prompt.casefold().strip() in {
            "listar memorias", "listar memorias salvas", "listar memórias",
            "listar memórias salvas", "quais memórias você tem",
            "quais memorias voce tem", "o que você lembra de mim",
            "o que voce lembra de mim",
        }
        # Comandos locais permitidos usam o mesmo roteador da voz.
        # O texto digitado nunca é enviado ao shell: WindowsAutomation
        # só executa alvos explícitos presentes em sua allowlist.
        automation_answer = WindowsAutomation().execute(prompt)
        if (
            not self.settings.ai_enabled
            and remember_content is None
            and not list_memories_request
            and automation_answer is None
        ):
            QMessageBox.warning(self, "JARVIS offline", "Configure o provedor de IA antes de enviar mensagens.")
            return
        self.prompt_input.clear()
        self.memory.save("user", prompt, self.session_id)
        self._add_message("user", prompt)
        self._load_sessions()
        if remember_content is not None:
            try:
                self.memory.remember(remember_content)
                answer = "Entendido, Diretor. Registrei essa informação na memória de longo prazo do JARVIS."
            except Exception as exc:
                answer = f"Não consegui salvar essa informação na memória ({type(exc).__name__})."
            self.memory.save("assistant", answer, self.session_id)
            self._add_message("assistant", answer)
            self._load_sessions()
            self._set_status("MEMÓRIA ATUALIZADA" if answer.startswith("Entendido") else "ATENÇÃO")
            return
        if list_memories_request:
            records = self.memory.list_memories(10)
            answer = (
                "Ainda não há memórias de longo prazo salvas."
                if not records else
                "Estas são as memórias salvas:\n" + "\n".join(
                    f"{index}. [{item['category']}] {item['content'][:180]}"
                    for index, item in enumerate(records, 1)
                )
            )
            self.memory.save("assistant", answer, self.session_id)
            self._add_message("assistant", answer)
            self._load_sessions()
            self._set_status("MEMÓRIA CONSULTADA")
            return
        if automation_answer is not None:
            self.memory.save("assistant", automation_answer, self.session_id)
            self._add_message("assistant", automation_answer)
            self._load_sessions()
            self._set_status("COMANDO LOCAL EXECUTADO" if automation_answer.startswith("Abrindo") else "ATENÇÃO")
            return
        history = self.memory.get_history(self.session_id, limit=20)
        self.send_button.setEnabled(False)
        self.prompt_input.setEnabled(False)
        self._set_status("PROCESSANDO")
        self.worker = AIWorker(
            prompt,
            history,
            self,
            memory_context=self.memory.build_context(prompt),
        )
        self.worker.completed.connect(self._on_response)
        self.worker.failed.connect(self._on_failure)
        self.worker.finished.connect(self._worker_finished)
        self.worker.start()

    def _on_response(self, answer: str):
        self.memory.save("assistant", answer, self.session_id)
        self._add_message("assistant", answer)
        self._load_sessions()
        self._set_status("CONECTADO")

    def _on_failure(self, message: str):
        self._add_message("assistant", message)
        self._set_status("ATENÇÃO")

    def _worker_finished(self):
        self.send_button.setEnabled(True)
        self.prompt_input.setEnabled(True)
        self.prompt_input.setFocus()
        if self.status.text() == "PROCESSANDO":
            self._set_status("CONECTADO")
        self.worker = None

    def _toggle_voice(self):
        if self.voice_worker and self.voice_worker.isRunning():
            self.voice_button.setEnabled(False)
            self._set_status("ENCERRANDO MICROFONE")
            self.voice_worker.stop()
            return

        # A captura de voz e o canal de texto são independentes.
        # Iniciar/encerrar voz não bloqueia o envio de mensagens digitadas.
        history = self.memory.get_history(self.session_id, limit=20)
        self.voice_worker = VoiceWorker(history, self)
        self.voice_worker.state_changed.connect(self._on_voice_state)
        self.voice_worker.audio_level.connect(self._on_voice_level)
        self.voice_worker.audio_spectrum.connect(self.voice_orb.set_spectrum)
        self.voice_worker.interaction.connect(self._on_voice_interaction)
        self.voice_worker.failed.connect(self._on_voice_failure)
        self.voice_worker.finished.connect(self._on_voice_finished)
        self.voice_button.setText("■  Parar voz")
        self.voice_value.setText("INICIALIZANDO")
        self.voice_state_label.setText("INICIALIZANDO MICROFONE")
        self.voice_button.setProperty("active", True)
        self.voice_button.style().unpolish(self.voice_button)
        self.voice_button.style().polish(self.voice_button)
        self.voice_worker.start()

    def _on_voice_state(self, state: str):
        self._set_status(state)
        self.voice_value.setText(state.upper()[:42])
        normalized = state.casefold()
        if "ouvindo" in normalized or "reconhecido:" in normalized or "não ativado" in normalized:
            self.voice_orb.set_state("listening")
        elif "falando" in normalized:
            self.voice_orb.set_state("speaking")
        elif any(token in normalized for token in ("consultando", "respondeu", "inicializando", "planejando", "executando", "tarefa", "aguardando confirmação")):
            self.voice_orb.set_state("thinking")
        elif "transcri" in normalized or "microfone" in normalized:
            self.voice_orb.set_state("processing")
        elif "desativada" in normalized or "erro" in normalized:
            self.voice_orb.set_state("idle")

    def _on_voice_level(self, level: float):
        self.voice_orb.set_audio_level(level)

    def _on_voice_interaction(self, prompt: str, answer: str):
        if prompt.casefold().strip() in {"nova conversa", "iniciar nova conversa", "nova sessão", "nova sessao"}:
            self.session_id = self.memory.create_session()
            self._load_sessions()
            self._clear_messages()
        self.memory.save("user", prompt, self.session_id)
        self.memory.save("assistant", answer, self.session_id)
        self._add_message("user", prompt)
        self._add_message("assistant", answer)
        self._load_sessions()
        self._set_status("RESPOSTA CONCLUÍDA")

    def _on_voice_failure(self, message: str):
        self._set_status("ERRO DE VOZ")
        self.voice_value.setText("VERIFICAR MICROFONE")
        self.voice_orb.set_state("idle")
        if self.tray:
            self.tray.showMessage("J.A.R.V.I.S", message, QSystemTrayIcon.MessageIcon.Warning, 4000)

    def _resume_pending_text_after_voice_stop(self):
        worker = self.voice_worker
        if worker is None or self._pending_text_message is None:
            return
        if worker.isRunning():
            QTimer.singleShot(250, self._resume_pending_text_after_voice_stop)
            return
        # Fallback idempotente caso o sinal finished tenha sido perdido/atrasado.
        self._on_voice_finished()

    def _on_voice_finished(self):
        if self.voice_worker is None:
            return
        self.voice_button.setEnabled(True)
        self.voice_button.setText("🎙  Ativar voz")
        self.voice_value.setText("PRONTO PARA ATIVAR")
        self.voice_state_label.setText("NÚCLEO EM ESPERA")
        self.voice_orb.set_state("idle")
        self.voice_button.setProperty("active", False)
        self.voice_button.style().unpolish(self.voice_button)
        self.voice_button.style().polish(self.voice_button)
        self._set_status("CONECTADO" if self.settings.ai_enabled else "IA OFFLINE")
        self.voice_worker = None
        # O término da captura não pode reabilitar o compositor se uma
        # resposta digitada ainda estiver sendo processada.
        text_busy = bool(self.worker and self.worker.isRunning())
        self.prompt_input.setEnabled(not text_busy)
        self.send_button.setEnabled(not text_busy)
        self.send_button.setText("Aguarde..." if text_busy else "Enviar  ➤")

    def closeEvent(self, event: QCloseEvent):
        if self.tray and self.tray.isVisible() and not self._quit_requested:
            self.hide()
            self.tray.showMessage(
                "J.A.R.V.I.S",
                "O JARVIS continua em execução na bandeja do sistema.",
                QSystemTrayIcon.MessageIcon.Information,
                2500,
            )
            event.ignore()
            return
        if self.voice_worker and self.voice_worker.isRunning():
            self._set_status("ENCERRANDO SISTEMA DE VOZ")
            self.voice_worker.stop()
            if not self.voice_worker.wait(20000):
                self._set_status("AGUARDE O ENCERRAMENTO DO MICROFONE")
                event.ignore()
                return
        if self.worker and self.worker.isRunning():
            self._set_status("AGUARDANDO RESPOSTA")
            if not self.worker.wait(35000):
                event.ignore()
                return
        self.memory.close()
        event.accept()
