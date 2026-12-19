import threading
import unittest
from unittest.mock import Mock, patch

from voice.wake_word import extract_wake_command
from voice.gui_worker import VoiceWorker, _approval_intent
from voice.speaker import JarvisSpeaker


class FakeSpeechEngine:
    def __init__(self, stop_event=None):
        self.stop_event = stop_event
        self.busy = True
        self.iterations = 0
        self.stopped = False
        self.loop_started = False
        self.loop_ended = False

    def setProperty(self, *_args):
        pass

    def getProperty(self, name):
        return [] if name == "voices" else None

    def say(self, _text):
        pass

    def startLoop(self, _use_driver_loop):
        self.loop_started = True

    def iterate(self):
        self.iterations += 1
        if self.stop_event and self.iterations == 2:
            self.stop_event.set()
        elif not self.stop_event and self.iterations >= 3:
            self.busy = False

    def isBusy(self):
        return self.busy

    def stop(self):
        self.stopped = True
        self.busy = False

    def endLoop(self):
        self.loop_ended = True


class WakeWordTests(unittest.TestCase):
    def test_supported_wake_aliases_extract_command(self):
        for phrase in ("jarvis abrir navegador", "jervis status", "javis que horas são"):
            with self.subTest(phrase=phrase):
                found, command = extract_wake_command(phrase)
                self.assertTrue(found)
                self.assertTrue(command)

    def test_ordinary_phrase_does_not_activate_wake_word(self):
        for phrase in ("ja vi o relatório", "bom dia", "preciso de ajuda"):
            with self.subTest(phrase=phrase):
                found, command = extract_wake_command(phrase)
                self.assertFalse(found)
                self.assertEqual(command, "")

    def test_wake_command_preserves_accents_and_punctuation(self):
        found, command = extract_wake_command("Jarvis, qual é a previsão para Goiás?")
        self.assertTrue(found)
        self.assertEqual(command, "qual é a previsão para Goiás?")

    def test_phrase_without_command_is_activation_only(self):
        found, command = extract_wake_command("JARVIS")
        self.assertTrue(found)
        self.assertEqual(command, "")


class VoiceWorkerCommandTests(unittest.TestCase):
    def test_explicit_voice_request_saves_long_term_memory(self):
        import tempfile
        from pathlib import Path
        from core.memory import Memory

        with tempfile.TemporaryDirectory() as folder:
            memory = Memory(Path(folder) / "voice.sqlite")
            worker = VoiceWorker([])
            worker.memory = memory
            answer = worker._handle_command(
                "Jarvis, lembre que a Brobond Wear é minha marca de roupas masculinas."
            )
            self.assertIn("memória de longo prazo", answer)
            results = memory.search_memories("Brobond Wear roupas masculinas")
            self.assertEqual(len(results), 1)
            self.assertIn("minha marca", results[0]["content"])
            memory.close()

    def test_voice_can_list_saved_memories_without_calling_ai(self):
        import tempfile
        from pathlib import Path
        from core.memory import Memory

        with tempfile.TemporaryDirectory() as folder:
            memory = Memory(Path(folder) / "voice.sqlite")
            memory.remember("A Brobond Wear é a marca do Diretor.")
            worker = VoiceWorker([])
            worker.memory = memory
            answer = worker._handle_command("listar memórias salvas")
            self.assertIn("Brobond Wear", answer)
            self.assertIn("Estas são as memórias salvas", answer)
            memory.close()

    def test_ai_command_uses_session_history_and_appends_turn(self):
        worker = VoiceWorker([{"role": "user", "content": "Meu nome é Diretor"}])
        worker.engine = Mock()
        worker.engine.act.return_value = "Olá, Diretor."
        result = worker._handle_command("Quem sou eu?")
        worker.engine.act.assert_called_once_with(
            "Quem sou eu?",
            conversation_history=[{"role": "user", "content": "Meu nome é Diretor"}],
            runtime=worker.agent_runtime,
            memory_context="",
        )
        self.assertEqual(result, "Olá, Diretor.")
        self.assertEqual(worker.history[-2]["role"], "user")
        self.assertEqual(worker.history[-1]["content"], "Olá, Diretor.")

    def test_voice_greeting_is_answered_locally_in_portuguese(self):
        worker = VoiceWorker([])
        worker.engine = Mock()
        result = worker._handle_command("bom dia")
        self.assertIn("Bom dia, Diretor", result)
        worker.engine.ask.assert_not_called()

    def test_accented_greeting_is_normalized(self):
        worker = VoiceWorker([])
        worker.engine = Mock()
        result = worker._handle_command("olá")
        self.assertIn("Olá, Diretor", result)
        worker.engine.ask.assert_not_called()

    def test_local_time_command_does_not_call_ai(self):
        worker = VoiceWorker([])
        worker.engine = Mock()
        result = worker._handle_command("hora")
        self.assertIn("Agora são", result)
        worker.engine.ask.assert_not_called()

    def test_stop_command_sets_stop_event(self):
        worker = VoiceWorker([])
        worker.engine = Mock()
        result = worker._handle_command("sair")
        self.assertTrue(worker.stop_event.is_set())
        self.assertIn("Encerrando", result)
        worker.engine.ask.assert_not_called()

    @patch("core.services.windows_automation.platform.system", return_value="Windows")
    @patch("core.services.windows_automation.subprocess.Popen")
    def test_voice_worker_executes_allowlisted_local_command_without_ai(self, popen, _platform):
        worker = VoiceWorker([])
        worker.engine = Mock()
        answer = worker._handle_command("abrir calculadora")
        self.assertEqual(answer, "Abrindo Calculadora.")
        popen.assert_called_once_with(["calc.exe"], shell=False, close_fds=True)
        worker.engine.ask.assert_not_called()

    @patch("core.services.windows_automation.platform.system", return_value="Windows")
    @patch("core.services.windows_automation.subprocess.Popen")
    def test_voice_worker_routes_spoken_imperative_to_calculator(self, popen, _platform):
        worker = VoiceWorker([])
        worker.engine = Mock()
        answer = worker._handle_command("abra a calculadora")
        self.assertEqual(answer, "Abrindo Calculadora.")
        popen.assert_called_once_with(["calc.exe"], shell=False, close_fds=True)
        worker.engine.ask.assert_not_called()

    @patch("core.services.windows_automation.platform.system", return_value="Windows")
    @patch("core.services.windows_automation.webbrowser.open_new_tab", return_value=True)
    def test_voice_worker_routes_spoken_browser_request(self, open_browser, _platform):
        worker = VoiceWorker([])
        worker.engine = Mock()
        answer = worker._handle_command("bom dia, abra o navegador")
        self.assertEqual(answer, "Abrindo o navegador padrão.")
        open_browser.assert_called_once_with("about:blank")
        worker.engine.ask.assert_not_called()

class VoiceApprovalTests(unittest.TestCase):
    def test_natural_spoken_confirmations_are_recognized(self):
        for phrase in ("confirmo", "eu confirmo", "sim eu confirmo", "eu aceito", "sim eu aceito", "eu autorizo", "pode executar"):
            with self.subTest(phrase=phrase):
                self.assertEqual(_approval_intent(phrase), "confirm")

    def test_natural_spoken_cancellations_are_recognized(self):
        for phrase in ("cancela", "eu cancelo", "nao autorizo", "eu nao aceito", "sim nao autorizo"):
            with self.subTest(phrase=phrase):
                self.assertEqual(_approval_intent(phrase), "cancel")

    def test_pending_action_is_confirmed_by_jarvis_i_confirm(self):
        worker = VoiceWorker([])
        worker.agent_runtime.pending_action = ("computer_press_keys", {"combination": "alt+f4"})
        def confirm_and_clear():
            worker.agent_runtime.pending_action = None
            return "Tecla enviada."

        with patch.object(worker.agent_runtime, "confirm_pending", side_effect=confirm_and_clear) as confirm:
            answer = worker._handle_command("eu confirmo")
        confirm.assert_called_once_with()
        self.assertIn("Autorização confirmada", answer)
        self.assertIsNone(worker.agent_runtime.pending_action)

    def test_unrecognized_phrase_does_not_discard_pending_approval(self):
        worker = VoiceWorker([])
        pending = ("computer_press_keys", {"combination": "alt+f4"})
        worker.agent_runtime.pending_action = pending
        with patch.object(worker.agent_runtime, "confirm_pending") as confirm:
            answer = worker._handle_command("pode ser")
        confirm.assert_not_called()
        self.assertEqual(worker.agent_runtime.pending_action, pending)
        self.assertIn("Ainda aguardo sua decisão", answer)

    def test_confirmation_normalizes_asr_punctuation_and_repeated_phrase(self):
        from voice.gui_worker import _approval_intent
        for phrase in ("eu confirmo.", "EU CONFIRMO!", "eu confirmo. eu confirmo.", "sim, eu confirmo."):
            with self.subTest(phrase=phrase):
                self.assertEqual(_approval_intent(phrase), "confirm")

    def test_spoken_cancellation_cancels_pending_action(self):
        worker = VoiceWorker([])
        worker.agent_runtime.pending_action = ("computer_press_keys", {"combination": "alt+f4"})
        answer = worker._handle_command("eu nao autorizo")
        self.assertIn("cancelada", answer)
        self.assertIsNone(worker.agent_runtime.pending_action)


    def test_pending_approval_accepts_confirmation_without_repeating_wake_word(self):
        from voice.listener import VoiceListener
        listener = VoiceListener.__new__(VoiceListener)
        listener.on_status = Mock()
        listener.has_pending_approval = Mock(return_value=True)
        listener.logger = Mock()
        listener.on_command = Mock(return_value="Autorização confirmada.")
        listener._speak = Mock()
        listener.awaiting_command = False
        listener.should_stop = Mock(return_value=False)
        listener.stop_requested = False

        listener._process_text("eu confirmo")

        listener.on_command.assert_called_once_with("eu confirmo")
        listener._speak.assert_called_once_with("Autorização confirmada.")

    def test_phrase_without_wake_is_still_ignored_without_pending_approval(self):
        from voice.listener import VoiceListener
        listener = VoiceListener.__new__(VoiceListener)
        listener.on_status = Mock()
        listener.has_pending_approval = Mock(return_value=False)
        listener.logger = Mock()
        listener.on_command = Mock()
        listener._speak = Mock()
        listener.awaiting_command = False
        listener.conversation_mode = False
        listener.should_stop = Mock(return_value=False)
        listener.stop_requested = False

        listener._process_text("eu confirmo")

        listener.on_command.assert_not_called()
        listener._speak.assert_not_called()

    def test_wake_word_activates_persistent_conversation_mode(self):
        from voice.listener import VoiceListener
        listener = VoiceListener.__new__(VoiceListener)
        listener.on_status = Mock()
        listener.has_pending_approval = Mock(return_value=False)
        listener.logger = Mock()
        listener.on_command = Mock()
        listener._speak = Mock()
        listener.awaiting_command = False
        listener.conversation_mode = False
        listener.should_stop = Mock(return_value=False)
        listener.stop_requested = False

        listener._process_text("jarvis, modo conversa")

        self.assertTrue(listener.conversation_mode)
        listener.on_command.assert_not_called()
        listener._speak.assert_called_once()
        self.assertIn("Não precisa repetir Jarvis", listener._speak.call_args.args[0])

    def test_conversation_mode_routes_ordinary_speech_without_wake_word(self):
        from voice.listener import VoiceListener
        listener = VoiceListener.__new__(VoiceListener)
        listener.on_status = Mock()
        listener.has_pending_approval = Mock(return_value=False)
        listener.logger = Mock()
        listener.on_command = Mock(return_value="Estou ouvindo.")
        listener._speak = Mock()
        listener.awaiting_command = False
        listener.conversation_mode = True
        listener.should_stop = Mock(return_value=False)
        listener.stop_requested = False

        listener._process_text("lindão, como você está?")

        listener.on_command.assert_called_once_with("lindão, como você está?")
        listener._speak.assert_called_once_with("Estou ouvindo.")
        self.assertTrue(listener.conversation_mode)

    def test_conversation_mode_can_be_ended_without_wake_word(self):
        from voice.listener import VoiceListener
        listener = VoiceListener.__new__(VoiceListener)
        listener.on_status = Mock()
        listener.has_pending_approval = Mock(return_value=False)
        listener.logger = Mock()
        listener.on_command = Mock()
        listener._speak = Mock()
        listener.awaiting_command = False
        listener.conversation_mode = True
        listener.should_stop = Mock(return_value=False)
        listener.stop_requested = False

        listener._process_text("encerrar conversa")

        self.assertFalse(listener.conversation_mode)
        listener.on_command.assert_not_called()
        listener._speak.assert_called_once()


class InterruptibleSpeechTests(unittest.TestCase):
    def test_neural_voice_is_primary_and_uses_mci_audio_path(self):
        speaker = JarvisSpeaker()
        with patch.object(speaker, "_generate_edge_audio", return_value=b"mp3-bytes"), \
             patch.object(speaker, "_play_mp3", return_value=True) as play:
            self.assertTrue(speaker.speak("Olá, Diretor."))
        play.assert_called_once_with(b"mp3-bytes", None)

    def test_neural_voice_failure_without_local_female_voice(self):
        speaker = JarvisSpeaker()
        with patch.object(speaker, "_speak_edge", side_effect=TimeoutError), \
             patch.object(speaker, "_ensure_sapi_engine"):
            self.assertFalse(speaker.speak("Resposta de contingência."))

    def test_sapi_voice_selection_prefers_female_portuguese_voice(self):
        from types import SimpleNamespace
        speaker = JarvisSpeaker()
        speaker.voices = [SimpleNamespace(
            name="Microsoft Maria Desktop - Portuguese(Brazil)",
            id="pt-BR-Maria",
            gender="Female",
            languages="pt-BR",
        )]
        with patch.dict("os.environ", {"EDGE_TTS_VOICE": "pt-BR-FranciscaNeural"}):
            self.assertEqual(speaker._select_voice(), speaker.voices[0])

    def test_sapi_voice_selection_rejects_male_portuguese_voice(self):
        from types import SimpleNamespace
        speaker = JarvisSpeaker()
        speaker.voices = [SimpleNamespace(name="Antonio", id="pt-BR-Antonio", gender="Male", languages="pt-BR")]
        with patch.dict("os.environ", {"EDGE_TTS_VOICE": "pt-BR-FranciscaNeural"}):
            self.assertIsNone(speaker._select_voice())

    def test_stop_during_neural_voice_does_not_start_local_fallback(self):
        speaker = JarvisSpeaker()
        stop_event = threading.Event()
        stop_event.set()
        with patch.object(speaker, "_speak_edge", side_effect=RuntimeError), \
             patch.object(speaker, "_speak_sapi") as fallback:
            self.assertFalse(speaker.speak("Resposta interrompida.", stop_event))
        fallback.assert_not_called()

    def test_speech_loop_stops_immediately_when_event_is_set(self):
        stop_event = threading.Event()
        engine = FakeSpeechEngine(stop_event)
        speaker = JarvisSpeaker(engine=engine)

        completed = speaker.speak("resposta de teste", stop_event=stop_event)

        self.assertFalse(completed)
        self.assertTrue(engine.stopped)
        self.assertTrue(engine.loop_started)
        self.assertTrue(engine.loop_ended)
        self.assertEqual(engine.iterations, 2)

    def test_speech_loop_finishes_normally(self):
        engine = FakeSpeechEngine()
        speaker = JarvisSpeaker(engine=engine)

        completed = speaker.speak("resposta de teste")

        self.assertTrue(completed)
        self.assertFalse(engine.stopped)
        self.assertTrue(engine.loop_ended)
        self.assertEqual(engine.iterations, 3)

    def test_input_device_resolution_prefers_named_wasapi_endpoint(self):
        from voice.listener import VoiceListener
        devices = [
            {"name": "Microphone (2- High Definition Audio Device)", "max_input_channels": 2, "hostapi": 0, "default_samplerate": 44100},
            {"name": "Microphone (2- High Definition Audio Device)", "max_input_channels": 2, "hostapi": 1, "default_samplerate": 44100},
        ]
        hostapis = [{"name": "MME"}, {"name": "Windows WASAPI"}]
        with patch.dict("os.environ", {"JARVIS_INPUT_DEVICE": "Microphone (2- High Definition Audio Device)"}), \
             patch("voice.listener.sd.query_devices", return_value=devices), \
             patch("voice.listener.sd.query_hostapis", return_value=hostapis), \
             patch("voice.listener.sd.check_input_settings") as check:
            self.assertEqual(VoiceListener._resolve_input_device(), (1, 44100))
        check.assert_called_once_with(device=1, channels=1, samplerate=44100, dtype="int16")
    def test_default_input_is_used_without_specific_configuration(self):
        from voice.listener import VoiceListener
        devices = [{"name": "Mic principal", "max_input_channels": 1, "hostapi": 0, "default_samplerate": 48000}]
        with patch.dict("os.environ", {"JARVIS_INPUT_DEVICE": ""}), \
             patch("voice.listener.sd.query_devices", return_value=devices), \
             patch("voice.listener.sd.query_hostapis", return_value=[{"name": "WASAPI"}]), \
             patch("voice.listener.sd.default") as default, \
             patch("voice.listener.sd.check_input_settings"):
            default.device = (0, -1)
            self.assertEqual(VoiceListener._resolve_input_device(), (0, 48000))

    def test_unknown_explicit_microphone_is_not_silently_replaced(self):
        from voice.listener import VoiceListener
        with patch.dict("os.environ", {"JARVIS_INPUT_DEVICE": "inexistente"}), \
             patch("voice.listener.sd.query_devices", return_value=[]), \
             patch("voice.listener.sd.query_hostapis", return_value=[]):
            with self.assertRaises(RuntimeError):
                VoiceListener._resolve_input_device()

    def test_resampler_converts_one_44100hz_block_to_4000_16khz_samples(self):
        import math
        from array import array
        from voice.listener import VoiceListener
        source = array("h", [
            int(8000 * math.sin(2 * math.pi * 440 * index / 44100))
            for index in range(11025)
        ])
        converted = VoiceListener._resample_audio(source.tobytes(), 44100, 16000)
        output = array("h")
        output.frombytes(converted)
        self.assertEqual(len(output), 4000)
        self.assertGreater(max(output), 7000)
        self.assertLess(min(output), -7000)
    def test_audio_segment_is_wrapped_as_mono_16khz_pcm_wav(self):
        import io
        import wave
        from voice.listener import VoiceListener
        wav_bytes = VoiceListener._wav_bytes(bytes(320), sample_rate=16000)
        with wave.open(io.BytesIO(wav_bytes), "rb") as wav:
            self.assertEqual(wav.getnchannels(), 1)
            self.assertEqual(wav.getframerate(), 16000)
            self.assertEqual(wav.getsampwidth(), 2)
            self.assertEqual(wav.getnframes(), 160)

    def test_low_confidence_transcription_uses_cloud_fallback(self):
        from voice.listener import VoiceListener
        listener = VoiceListener.__new__(VoiceListener)
        listener.sample_rate = 16000
        listener.transcribe_audio = Mock(return_value="bom dia jarvis")
        listener.on_status = Mock()
        result = listener._improve_transcription(
            "bom dia javi",
            {"result": [{"conf": 0.25}, {"conf": 0.30}]},
            [b"audio"],
        )
        self.assertEqual(result, "bom dia jarvis")
        listener.transcribe_audio.assert_called_once()

    def test_missing_confidence_uses_cloud_fallback(self):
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

    def test_high_confidence_wake_command_uses_cloud_transcription_and_preserves_wake_word(self):
        from voice.listener import VoiceListener
        listener = VoiceListener.__new__(VoiceListener)
        listener.sample_rate = 16000
        listener.transcribe_audio = Mock(return_value="fecha bloco de notas")
        listener.on_status = Mock()
        result = listener._improve_transcription(
            "bom dia jarvis",
            {"result": [{"conf": 0.95}, {"conf": 0.91}]},
            [b"audio"],
        )
        self.assertEqual(result, "jarvis fecha bloco de notas")
        listener.transcribe_audio.assert_called_once()

    def test_ambiguous_local_approval_is_not_authorized_by_cloud_alone(self):
        from voice.listener import VoiceListener
        listener = VoiceListener.__new__(VoiceListener)
        listener.sample_rate = 16000
        listener.has_pending_approval = Mock(return_value=True)
        listener.transcribe_audio = Mock(return_value="eu confirmo.")
        listener.on_status = Mock()
        result = listener._improve_transcription(
            "eu confiro",
            {"result": [{"conf": 0.98}]},
            [b"audio"],
        )
        self.assertEqual(result, "confirmação não reconhecida")
        listener.transcribe_audio.assert_called_once()

    def test_pending_approval_agrees_or_safely_cancels(self):
        from voice.listener import VoiceListener
        listener = VoiceListener.__new__(VoiceListener)
        listener.sample_rate = 16000
        listener.has_pending_approval = Mock(return_value=True)
        listener.on_status = Mock()
        listener.transcribe_audio = Mock(return_value="eu confirmo")
        self.assertEqual(listener._improve_transcription("confirmo", {}, [b"audio"]), "eu confirmo")
        self.assertEqual(listener._improve_transcription("Jarvis, confirmo", {}, [b"audio"]), "jarvis eu confirmo")
        listener.transcribe_audio.return_value = "eu confirmo"
        self.assertEqual(listener._improve_transcription("não autorizo", {}, [b"audio"]), "cancelar")

    def test_dictation_routes_text_without_execution_or_speech(self):
        from voice.listener import VoiceListener
        listener = VoiceListener.__new__(VoiceListener)
        listener.dictation_mode = True
        listener.on_command = Mock()
        listener._speak = Mock()
        listener.stop_requested = False
        listener._process_text("Olá, são três opções.")
        listener.on_command.assert_called_once_with("Olá, são três opções.")
        listener._speak.assert_not_called()
        self.assertTrue(listener.stop_requested)

    def test_high_confidence_without_wake_word_uses_cloud_fallback(self):
        from voice.listener import VoiceListener
        listener = VoiceListener.__new__(VoiceListener)
        listener.sample_rate = 16000
        listener.transcribe_audio = Mock(return_value="jarvis bom dia abra o navegador")
        listener.on_status = Mock()
        result = listener._improve_transcription(
            "bom dia abra o navegador",
            {"result": [{"conf": 0.95}, {"conf": 0.91}]},
            [b"audio"],
        )
        self.assertEqual(result, "jarvis bom dia abra o navegador")
        listener.transcribe_audio.assert_called_once()

    def test_greeting_does_not_invent_a_wake_word(self):
        from voice.listener import VoiceListener
        listener = VoiceListener.__new__(VoiceListener)
        listener.sample_rate = 16000
        listener.transcribe_audio = Mock(return_value="E aí")
        listener.on_status = Mock()
        result = listener._improve_transcription(
            "bom dia você está me ouvindo",
            {"result": [{"conf": 0.94}, {"conf": 0.91}, {"conf": 0.93}]},
            [b"audio"],
        )
        self.assertEqual(result, "bom dia você está me ouvindo")
        listener.transcribe_audio.assert_called_once()

    def test_high_confidence_local_sentence_survives_collapsed_cloud_transcript(self):
        from voice.listener import VoiceListener
        listener = VoiceListener.__new__(VoiceListener)
        listener.sample_rate = 16000
        listener.transcribe_audio = Mock(return_value="Obrigado.")
        listener.on_status = Mock()
        local = "quero conversar com você sobre o planejamento da empresa"
        result = listener._improve_transcription(
            local,
            {"result": [{"conf": 0.94}, {"conf": 0.91}, {"conf": 0.93}, {"conf": 0.90}]},
            [b"audio"],
        )
        self.assertEqual(result, local)
        listener.transcribe_audio.assert_called_once()
        listener.on_status.assert_any_call("TRANSCRIÇÃO LOCAL DE ALTA CONFIANÇA")

    def test_low_confidence_local_greeting_does_not_recover_wake(self):
        from voice.listener import VoiceListener
        listener = VoiceListener.__new__(VoiceListener)
        listener.sample_rate = 16000
        listener.transcribe_audio = Mock(return_value="E aí")
        listener.on_status = Mock()
        result = listener._improve_transcription(
            "bom dia você está me ouvindo",
            {"result": [{"conf": 0.40}, {"conf": 0.45}, {"conf": 0.43}]},
            [b"audio"],
        )
        self.assertEqual(result, "E aí")
        listener.transcribe_audio.assert_called_once()

    def test_spectrum_analyzer_returns_32_bounded_frequency_bands(self):
        import math
        from array import array
        from voice.listener import VoiceListener
        samples = array("h", [
            int(6000 * math.sin(2 * math.pi * 440 * index / 16000))
            for index in range(4000)
        ])
        bands = VoiceListener._spectrum_bands(samples.tobytes(), sample_rate=16000)
        self.assertEqual(len(bands), 32)
        self.assertTrue(all(0.0 <= value <= 1.0 for value in bands))
        self.assertGreater(max(bands), 0.0)
        peak_band = max(range(len(bands)), key=bands.__getitem__)
        self.assertIn(peak_band, range(12, 17))

    def test_listener_queue_is_bounded_for_low_latency(self):
        from voice.listener import VoiceListener
        self.assertEqual(VoiceListener.BLOCK_SIZE, 4000)
        self.assertEqual(VoiceListener.AUDIO_QUEUE_BLOCKS, 12)

    def test_listener_exposes_partial_recognition_without_triggering_command(self):
        import json
        import queue
        from voice.listener import VoiceListener

        class FakeRecognizer:
            def AcceptWaveform(self, _audio):
                return False
            def PartialResult(self):
                return json.dumps({"partial": "jarvis"})

        class FakeStream:
            def __enter__(self):
                return self
            def __exit__(self, *_args):
                return False

        listener = VoiceListener.__new__(VoiceListener)
        listener.input_device = 12
        listener.capture_sample_rate = 44100
        listener.sample_rate = 16000
        listener.block_size = 11025
        listener.audio_queue = queue.Queue(maxsize=12)
        listener.audio_queue.put(bytes(8))
        listener.muted = False
        listener.stop_event = threading.Event()
        listener.stop_requested = False
        listener.last_partial = ""
        listener.utterance_audio = []
        listener.on_audio_level = lambda _level: None
        listener.on_audio_spectrum = lambda _spectrum: None
        listener.transcribe_audio = None
        listener.should_stop = iter([False, True]).__next__
        listener.recognizer = FakeRecognizer()
        statuses = []
        listener.on_status = statuses.append

        with patch("voice.listener.sd.query_devices", return_value={"name": "Microphone test"}), patch("voice.listener.sd.RawInputStream", return_value=FakeStream()):
            listener.run()

        self.assertIn("OUVINDO: jarvis", statuses)
        self.assertNotIn("PALAVRA DE ATIVAÇÃO DETECTADA", statuses)


if __name__ == "__main__":
    unittest.main()
