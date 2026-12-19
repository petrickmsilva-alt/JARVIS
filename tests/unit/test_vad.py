from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import onnxruntime

from voice.vad import SileroVAD


class FakeSileroSession:
    def __init__(self):
        self.calls = []

    def get_inputs(self):
        return [
            SimpleNamespace(name="input"),
            SimpleNamespace(name="state"),
            SimpleNamespace(name="sr"),
        ]

    def run(self, _outputs, inputs):
        self.calls.append(inputs)
        state = inputs["state"]
        return [np.asarray([[0.73]], dtype=np.float32), state.copy()]


class SileroVADTests(unittest.TestCase):
    def test_process_buffers_partial_frame_and_returns_speech_probability(self):
        with tempfile.TemporaryDirectory() as temp:
            model_path = Path(temp) / "silero.onnx"
            model_path.write_bytes(b"fake-model")
            fake_session = FakeSileroSession()
            with patch.object(
                onnxruntime, "InferenceSession", return_value=fake_session
            ):
                vad = SileroVAD(model_path, sample_rate=16000)
                half_frame = np.zeros(256, dtype=np.int16).tobytes()
                self.assertEqual(vad.process(half_frame), 0.0)
                self.assertEqual(len(fake_session.calls), 0)

                probability = vad.process(half_frame)
                self.assertAlmostEqual(probability, 0.73, places=5)
                self.assertEqual(len(fake_session.calls), 1)
                self.assertEqual(fake_session.calls[0]["input"].shape, (1, 512))
                self.assertEqual(int(fake_session.calls[0]["sr"]), 16000)

    def test_reset_clears_recurrent_state_and_pending_samples(self):
        with tempfile.TemporaryDirectory() as temp:
            model_path = Path(temp) / "silero.onnx"
            model_path.write_bytes(b"fake-model")
            fake_session = FakeSileroSession()
            with patch.object(
                onnxruntime, "InferenceSession", return_value=fake_session
            ):
                vad = SileroVAD(model_path)
                vad.process(np.ones(100, dtype=np.int16).tobytes())
                self.assertEqual(vad.pending.size, 100)
                vad.state[:] = 1.0
                vad.reset()
                self.assertEqual(vad.pending.size, 0)
                self.assertTrue(np.all(vad.state == 0.0))

    def test_rejects_unsupported_sample_rate(self):
        with tempfile.TemporaryDirectory() as temp:
            model_path = Path(temp) / "silero.onnx"
            model_path.write_bytes(b"fake-model")
            with self.assertRaises(ValueError):
                SileroVAD(model_path, sample_rate=44100)

    def test_real_model_accepts_silence_when_available(self):
        model_path = Path(__file__).resolve().parents[2] / "models" / "silero_vad.onnx"
        if not model_path.is_file():
            self.skipTest("Modelo ONNX não está presente neste checkout.")
        vad = SileroVAD(model_path)
        silence = np.zeros(4000, dtype=np.int16).tobytes()
        probability = vad.process(silence)
        self.assertGreaterEqual(probability, 0.0)
        self.assertLessEqual(probability, 1.0)



class FakeVAD:
    def __init__(self, probabilities):
        self.probabilities = iter(probabilities)
        self.reset_count = 0

    def process(self, _audio):
        return next(self.probabilities, 0.0)

    def reset(self):
        self.reset_count += 1


class FakeRecognizer:
    def __init__(self, results, accepted=None):
        self.results = iter(results)
        self.accepted = iter(accepted or [])

    def AcceptWaveform(self, _audio):
        return next(self.accepted, False)

    def Result(self):
        text = next(self.results, "")
        return __import__("json").dumps({"text": text, "result": []})

    def FinalResult(self):
        return '{"text": "", "result": []}'

    def PartialResult(self):
        return '{"partial": ""}'


class VADSegmentationTests(unittest.TestCase):
    def _listener(self, probabilities, recognized_parts, accepted):
        from collections import deque
        from unittest.mock import Mock
        from voice.listener import VoiceListener

        listener = VoiceListener.__new__(VoiceListener)
        listener.vad = FakeVAD(probabilities)
        listener.recognizer = FakeRecognizer(recognized_parts, accepted)
        listener._new_recognizer = Mock(return_value=FakeRecognizer([], []))
        listener.utterance_audio = []
        listener.pending_text_parts = []
        listener.pending_results = []
        listener.pre_roll = deque(maxlen=2)
        listener.speech_active = False
        listener.silence_blocks = 0
        listener.last_partial = ""
        listener.awaiting_command = False
        listener.conversation_mode = True
        listener.MAX_UTTERANCE_BLOCKS = 240
        listener.VAD_THRESHOLD = 0.45
        listener.SILENCE_BLOCKS_TO_FINALIZE = 4
        listener._improve_transcription = Mock(side_effect=lambda text, result, blocks: text)
        listener._process_text = Mock()
        listener.on_status = Mock()
        listener.logger = Mock()
        return listener

    def test_groups_vosk_segments_across_short_natural_pause(self):
        listener = self._listener(
            [0.9, 0.1, 0.9, 0.1, 0.1, 0.1, 0.1],
            ["bom dia", "fecha a janela"],
            [True, False, True, False, False, False, False],
        )

        for index in range(7):
            listener._consume_audio(bytes([index + 1, 0]))

        listener._improve_transcription.assert_called_once()
        combined_text = listener._improve_transcription.call_args.args[0]
        self.assertEqual(combined_text, "bom dia fecha a janela")
        listener._process_text.assert_called_once_with("bom dia fecha a janela")
        self.assertEqual(len(listener._improve_transcription.call_args.args[2]), 7)
        self.assertEqual(listener.vad.reset_count, 1)

    def test_keeps_preroll_to_preserve_beginning_of_phrase(self):
        listener = self._listener(
            [0.0, 0.0, 0.9, 0.1, 0.1, 0.1, 0.1],
            ["abrir navegador"],
            [False, False, True, False, False, False, False],
        )

        for index in range(7):
            listener._consume_audio(bytes([index + 1, 0]))

        audio_blocks = listener._improve_transcription.call_args.args[2]
        self.assertEqual(audio_blocks[0], bytes([1, 0]))
        self.assertEqual(audio_blocks[1], bytes([2, 0]))
        self.assertEqual(audio_blocks[2], bytes([3, 0]))

if __name__ == "__main__":
    unittest.main()
