from __future__ import annotations

import threading

from PySide6.QtCore import QThread, Signal

from ai.engine import AIEngine
from core.services.settings import Settings
from voice.listener import VoiceListener


class DictationWorker(QThread):
    """Uma fala para o campo de texto; nunca envia nem executa o conteúdo."""
    transcribed = Signal(str)
    state_changed = Signal(str)
    failed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.stop_event = threading.Event()

    def stop(self):
        self.stop_event.set()

    def run(self):
        engine = None
        try:
            self.state_changed.emit("INICIANDO DITADO")
            engine = AIEngine(Settings.from_environment())
            listener = VoiceListener(
                speaker=None,
                on_command=self._on_transcribed,
                should_stop=self.stop_event.is_set,
                stop_event=self.stop_event,
                on_status=self.state_changed.emit,
                transcribe_audio=engine.transcribe_audio if engine.available else None,
            )
            listener.dictation_mode = True
            listener.conversation_mode = True
            if not self.stop_event.is_set():
                listener.run()
        except Exception:
            self.failed.emit("Não foi possível ditar. Confira o microfone e o modelo de reconhecimento de voz.")
        finally:
            if engine:
                engine.close()

    def _on_transcribed(self, text):
        if not self.stop_event.is_set():
            self.transcribed.emit(text)
