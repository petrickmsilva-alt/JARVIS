from pathlib import Path

root = Path(r"C:\JARVIS")
listener = root / "voice" / "listener.py"
tests = root / "tests" / "unit" / "test_voice_integration.py"

source = listener.read_text(encoding="utf-8")
old = """        if (
            confidence is None
            or confidence >= self.CONFIDENCE_THRESHOLD
            or not self.transcribe_audio
            or not audio_blocks
        ):
            return local_text"""
new = """        # Sem confiança numérica, a qualidade local é desconhecida:
        # solicite uma segunda transcrição em vez de aprovar silenciosamente.
        if (
            (confidence is not None and confidence >= self.CONFIDENCE_THRESHOLD)
            or not self.transcribe_audio
            or not audio_blocks
        ):
            return local_text"""
if old not in source:
    raise SystemExit("Trecho alvo do listener.py não encontrado; patch cancelado.")
listener.write_text(source.replace(old, new, 1), encoding="utf-8", newline="\n")

test_source = tests.read_text(encoding="utf-8")
anchor = """    def test_high_confidence_transcription_stays_local(self):"""
test = """    def test_missing_confidence_uses_cloud_fallback(self):
        from voice.listener import VoiceListener
        listener = VoiceListener.__new__(VoiceListener)
        listener.sample_rate = 16000
        listener.transcribe_audio = Mock(return_value="bom dia jarvis, abra o navegador")
        listener.on_status = Mock()
        result = listener._improve_transcription(
            "bom dia javi",
            {"text": "bom dia javi"},
            [b"audio"],
        )
        self.assertEqual(result, "bom dia jarvis, abra o navegador")
        listener.transcribe_audio.assert_called_once()

"""
if anchor not in test_source:
    raise SystemExit("Ponto de inserção do teste não encontrado; patch de testes cancelado.")
if "def test_missing_confidence_uses_cloud_fallback" not in test_source:
    tests.write_text(test_source.replace(anchor, test + anchor, 1), encoding="utf-8", newline="\n")
print("PATCH_LISTENER_OK")
print("PATCH_TEST_OK")
