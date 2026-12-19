from pathlib import Path
p = Path(r"C:\JARVIS\interface\views\main_window.py")
source = p.read_text(encoding="utf-8")

start = source.index("class VoiceOrb(QWidget):")
end = source.index("\n\nclass MainWindow(QMainWindow):", start)
orb = '''class VoiceOrb(QWidget):
    """Esfera holográfica central, reativa ao áudio e aos estados do JARVIS."""

    clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(500, 500)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Clique para ativar ou interromper a escuta do JARVIS")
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
        super().mousePressEvent(event)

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
'''
source = source[:start] + orb + source[end:]

start = source.index("    def _build_ui(self):")
end = source.index("\n    def _startup_script(self)", start)
build = '''    def _build_ui(self):
        self.setWindowTitle("J.A.R.V.I.S | Holographic Interface")
        self.resize(760, 820)
        self.setMinimumSize(640, 700)

        central = QWidget()
        central.setObjectName("root")
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(24, 18, 24, 18)
        root.setSpacing(8)

        header = QHBoxLayout()
        brand = QLabel("J.A.R.V.I.S")
        brand.setObjectName("holo_brand")
        header.addWidget(brand)
        header.addStretch(1)
        self.status = QLabel("INICIALIZANDO")
        self.status.setObjectName("holo_status")
        header.addWidget(self.status)
        root.addLayout(header)

        root.addStretch(1)
        self.voice_orb = VoiceOrb()
        self.voice_orb.clicked.connect(self._toggle_voice)
        root.addWidget(self.voice_orb, 8)
        root.addStretch(1)

        footer = QLabel("ASSISTENTE PESSOAL  •  CONTROLE POR VOZ")
        footer.setObjectName("holo_footer")
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.addWidget(footer)

        # Componentes de compatibilidade permanecem ocultos: histórico, sessões,
        # preferências e persistência continuam ativos sem exibir a antiga caixa.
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
            QWidget#root { background: #030914; color: #dff7ff; }
            QLabel#holo_brand { color: #a9eaff; font-family: Segoe UI; font-size: 15px; font-weight: 700; letter-spacing: 5px; }
            QLabel#holo_status { color: #62cbea; font-family: Segoe UI; font-size: 9px; font-weight: 700; letter-spacing: 2px; padding: 7px 10px; }
            QLabel#holo_footer { color: #426d86; font-family: Segoe UI; font-size: 9px; letter-spacing: 3px; padding: 8px; }
        """)
'''
source = source[:start] + build + source[end:]

# Voice interactions persist normally; no chat bubbles are rendered in the orb-only interface.
old = '''        self.memory.save("user", prompt, self.session_id)
        self.memory.save("assistant", answer, self.session_id)
        self._add_message("user", prompt)
        self._add_message("assistant", answer)
        self._load_sessions()
'''
new = '''        self.memory.save("user", prompt, self.session_id)
        self.memory.save("assistant", answer, self.session_id)
        self._load_sessions()
        self._set_status("RESPOSTA CONCLUÍDA")
'''
source = source.replace(old, new, 1)
source = source.replace('''    def _on_voice_failure(self, message: str):
        self._add_message("assistant", message)
        self._set_status("ERRO DE VOZ")
''','''    def _on_voice_failure(self, message: str):
        self._set_status("ERRO DE VOZ")
        self.voice_orb.set_state("idle")
        if self.tray:
            self.tray.showMessage("J.A.R.V.I.S", message, QSystemTrayIcon.MessageIcon.Warning, 4000)
''')
p.write_text(source, encoding="utf-8")
print("ORB_UI_PATCH_OK", len(source.splitlines()))
