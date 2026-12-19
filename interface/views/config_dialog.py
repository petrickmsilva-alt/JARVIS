from __future__ import annotations

import os
from pathlib import Path

from dotenv import set_key
from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QFormLayout, QLabel, QLineEdit,
    QMessageBox, QPushButton, QSpinBox, QVBoxLayout,
)

from config import BASE_DIR
from voice.speaker import JarvisSpeaker


class VoicePreview(QThread):
    result = Signal(bool)

    def run(self):
        try:
            self.result.emit(JarvisSpeaker().speak("Olá, Diretor. Sistemas operacionais. Como posso ajudar?"))
        except Exception:
            self.result.emit(False)


class ConfigDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Configuração de IA e voz")
        self.preview_worker = None
        layout = QVBoxLayout(self)
        note = QLabel("As chaves ficam no .env local. Voz neural e provedores online enviam dados aos respectivos serviços. Os estilos mecânicos alteram tom e velocidade, não aplicam efeito eletrônico. A voz britânica não é a voz oficial do filme.")
        note.setWordWrap(True)
        layout.addWidget(note)
        form = QFormLayout()
        self.provider = QComboBox()
        for label, value in (("Groq", "groq"), ("Ollama local", "ollama"), ("OpenAI (pago)", "openai"), ("Desligado", "off")):
            self.provider.addItem(label, value)
        idx = self.provider.findData(os.getenv("AI_PROVIDER", "groq"))
        self.provider.setCurrentIndex(max(idx, 0))
        form.addRow("Provedor", self.provider)
        self.key = QLineEdit()
        self.key.setEchoMode(QLineEdit.EchoMode.Password)
        self.key.setPlaceholderText("Opcional: deixe vazio para manter a chave existente")
        form.addRow("Nova chave do provedor", self.key)
        self.microphone = QComboBox()
        self.microphone.addItem("Padrão do Windows", "")
        selected_device = os.getenv("JARVIS_INPUT_DEVICE", "").strip()
        try:
            import sounddevice as sd
            names = sorted({str(device["name"]) for device in sd.query_devices() if int(device.get("max_input_channels", 0)) > 0})
            for name in names:
                self.microphone.addItem(name, name)
        except Exception:
            pass
        device_index = self.microphone.findData(selected_device)
        if device_index < 0:
            self.microphone.addItem(selected_device + " — indisponível", selected_device)
            device_index = self.microphone.count() - 1
        self.microphone.setCurrentIndex(device_index)
        self.microphone.setToolTip("Escolha o microfone ou use a entrada padrão do Windows.")
        form.addRow("Microfone", self.microphone)
        self.voice = QComboBox()
        for label, value in (("Antônio — português brasileiro", "pt-BR-AntonioNeural"), ("Ryan — inglês britânico, estilo assistente", "en-GB-RyanNeural"), ("Francisca — português brasileiro", "pt-BR-FranciscaNeural"), ("Thalita — português brasileiro", "pt-BR-ThalitaMultilingualNeural"), ("Sonia — inglês britânico", "en-GB-SoniaNeural")):
            self.voice.addItem(label, value)
        current = os.getenv("EDGE_TTS_VOICE", "pt-BR-AntonioNeural")
        idx = self.voice.findData(current)
        if idx < 0:
            self.voice.addItem(current + " — personalizada", current)
            idx = self.voice.count() - 1
        self.voice.setCurrentIndex(idx)
        form.addRow("Voz neural", self.voice)
        self.rate = QSpinBox(); self.rate.setRange(-50, 50); self.rate.setSuffix(" %")
        self.pitch = QSpinBox(); self.pitch.setRange(-50, 50); self.pitch.setSuffix(" Hz")
        for widget, name in ((self.rate, "EDGE_TTS_RATE"), (self.pitch, "EDGE_TTS_PITCH")):
            try: widget.setValue(int(os.getenv(name, "0").rstrip("%Hz")))
            except ValueError: widget.setValue(0)
        form.addRow("Velocidade", self.rate)
        form.addRow("Tom", self.pitch)
        self.profile = QComboBox()
        self.profile.addItem("Natural / personalizado", "custom")
        self.profile.addItem("Mecânica grave (ajuste de tom e velocidade)", "mechanical_low")
        self.profile.addItem("Mecânica aguda (ajuste de tom e velocidade)", "mechanical_high")
        profile_index = self.profile.findData(os.getenv("EDGE_TTS_PROFILE", "custom"))
        self.profile.setCurrentIndex(max(0, profile_index))
        self.profile.currentIndexChanged.connect(self._apply_profile)
        form.addRow("Estilo da voz", self.profile)
        layout.addLayout(form)
        self.preview = QPushButton("Ouvir amostra (online)")
        self.preview.clicked.connect(self._preview)
        layout.addWidget(self.preview)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _apply_profile(self):
        profile = self.profile.currentData()
        if profile == "mechanical_low":
            self.rate.setValue(-12); self.pitch.setValue(-20)
        elif profile == "mechanical_high":
            self.rate.setValue(-8); self.pitch.setValue(16)

    def _voice_values(self):
        return {"EDGE_TTS_VOICE": self.voice.currentData(), "EDGE_TTS_RATE": str(self.rate.value()), "EDGE_TTS_PITCH": str(self.pitch.value()), "EDGE_TTS_PROFILE": self.profile.currentData()}

    def _preview(self):
        # Preview usa as preferências escolhidas, sem persistir em disco.
        previous = {key: os.environ.get(key) for key in self._voice_values()}
        os.environ.update(self._voice_values())
        self.preview.setEnabled(False)
        self.preview_worker = VoicePreview(self)
        def finished():
            for key, value in previous.items():
                if value is None: os.environ.pop(key, None)
                else: os.environ[key] = value
            self.preview.setEnabled(True)
        self.preview_worker.result.connect(lambda ok: None if ok else QMessageBox.warning(self, "Voz", "Não foi possível reproduzir a amostra. Verifique conexão e áudio."))
        self.preview_worker.finished.connect(finished)
        self.preview_worker.start()

    def _save(self):
        if self.preview_worker and self.preview_worker.isRunning():
            QMessageBox.information(self, "Voz", "Aguarde o fim da amostra antes de salvar.")
            return
        values = self._voice_values()
        provider = self.provider.currentData()
        if provider == "openai" and QMessageBox.question(self, "OpenAI", "A OpenAI pode gerar custos. Autoriza o uso pago?") != QMessageBox.StandardButton.Yes:
            return
        values["AI_PROVIDER"] = provider
        values["JARVIS_INPUT_DEVICE"] = self.microphone.currentData()
        if provider == "openai": values["ALLOW_PAID_AI"] = "1"
        if self.key.text().strip():
            if provider not in ("groq", "openai"):
                QMessageBox.warning(self, "Chave", "Selecione Groq ou OpenAI para salvar uma chave.")
                return
            values["GROQ_API_KEY" if provider == "groq" else "OPENAI_API_KEY"] = self.key.text().strip()
        path = Path(BASE_DIR) / ".env"
        try:
            path.touch(exist_ok=True)
            for key, value in values.items(): set_key(str(path), key, value)
        except OSError:
            QMessageBox.warning(self, "Configuração", "Não foi possível salvar o arquivo .env local.")
            return
        os.environ.update(values)
        self.key.clear()
        self.accept()

    def reject(self):
        if self.preview_worker and self.preview_worker.isRunning():
            QMessageBox.information(self, "Voz", "Aguarde o fim da amostra.")
            return
        super().reject()
