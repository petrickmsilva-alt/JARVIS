from pathlib import Path
p=Path(r"C:\JARVIS\interface\views\main_window.py")
s=p.read_text(encoding="utf-8")
s=s.replace('''        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Clique para ativar ou interromper a escuta do JARVIS")
        self.level = 0.0
''','''        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Clique esquerdo: escuta JARVIS | Arraste com botão direito: mover esfera")
        self._drag_offset = None
        self.level = 0.0
''')
s=s.replace('''    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
            event.accept()
            return
        super().mousePressEvent(event)

    def set_audio_level(self, value: float):
''','''    def mousePressEvent(self, event):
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
''')
start=s.index("    def _build_ui(self):")
end=s.index("\n    def _startup_script(self)",start)
build='''    def _build_ui(self):
        self.setWindowTitle("J.A.R.V.I.S | Holographic Interface")
        self.setWindowFlags(Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.resize(540, 540)
        self.setMinimumSize(520, 520)
        self.setMaximumSize(620, 620)

        central = QWidget()
        central.setObjectName("root")
        central.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.voice_orb = VoiceOrb()
        self.voice_orb.clicked.connect(self._toggle_voice)
        root.addWidget(self.voice_orb, 1)

        # Controles e histórico permanecem internos e ocultos para preservar
        # compatibilidade, memória, preferências e persistência SQLite.
        self.status = QLabel("INICIALIZANDO", self)
        self.status.hide()

        self.sessions = QListWidget(self)
        self.sessions.hide()
        self.chat_scroll = QScrollArea(self)
        self.chat_panel = QWidget()
        self.chat_layout = QVBoxLayout(self.chat_panel)
        self.chat_layout.addStretch(1)
        self.chat_scroll.setWidget(self.chat_panel)
        self.chat_scroll.hide()

        self.prompt_input = QLineEdit(self)
        self.prompt_input.returnPressed.connect(self._send_message)
        self.prompt_input.hide()
        self.send_button = QPushButton(self)
        self.send_button.clicked.connect(self._send_message)
        self.send_button.hide()
        self.voice_button = QPushButton(self)
        self.voice_button.clicked.connect(self._toggle_voice)
        self.voice_button.hide()

        self.auto_listen_checkbox = QCheckBox(self)
        self.auto_listen_checkbox.toggled.connect(self._set_auto_listen)
        self.auto_listen_checkbox.hide()
        self.startup_checkbox = QCheckBox(self)
        self.startup_checkbox.toggled.connect(self._set_start_with_windows)
        self.startup_checkbox.hide()

        self.setStyleSheet("""
            QMainWindow { background: transparent; }
            QWidget#root { background: transparent; }
        """)
'''
s=s[:start]+build+s[end:]
# Add a hide action to the tray menu; the app remains recoverable from the tray.
needle='''        menu.addAction(open_action)
        menu.addSeparator()
        menu.addAction(quit_action)
'''
replacement='''        hide_action = QAction("Ocultar esfera", self)
        hide_action.triggered.connect(self.hide)
        menu.addAction(open_action)
        menu.addAction(hide_action)
        menu.addSeparator()
        menu.addAction(quit_action)
'''
if needle not in s:
    raise SystemExit("TRAY_MENU_MARKER_NOT_FOUND")
s=s.replace(needle,replacement,1)
p.write_text(s,encoding="utf-8")
print("FLOATING_ORB_UI_PATCH_OK")
