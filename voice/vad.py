from __future__ import annotations

from pathlib import Path


class SileroVAD:
    """Detector Silero VAD ONNX, sem PyTorch, torchaudio ou GPU."""

    FRAME_SAMPLES = 512

    def __init__(self, model_path: str | Path, sample_rate: int = 16000):
        if sample_rate not in (8000, 16000):
            raise ValueError("Silero VAD aceita somente 8 kHz ou 16 kHz.")
        path = Path(model_path)
        if not path.is_file():
            raise FileNotFoundError(f"Modelo Silero VAD não encontrado: {path}")

        import numpy as np
        import onnxruntime as ort

        options = ort.SessionOptions()
        options.intra_op_num_threads = 1
        options.inter_op_num_threads = 1
        options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_BASIC

        self._np = np
        self.sample_rate = int(sample_rate)
        self.session = ort.InferenceSession(
            str(path),
            sess_options=options,
            providers=["CPUExecutionProvider"],
        )
        self._input_names = {item.name for item in self.session.get_inputs()}
        required = {"input", "state", "sr"}
        if not required.issubset(self._input_names):
            raise RuntimeError(
                "Modelo Silero VAD incompatível; entradas encontradas: "
                + ", ".join(sorted(self._input_names))
            )
        self.reset()

    def reset(self) -> None:
        self.state = self._np.zeros((2, 1, 128), dtype=self._np.float32)
        self.pending = self._np.empty((0,), dtype=self._np.float32)

    def process(self, pcm16_mono: bytes) -> float:
        if not pcm16_mono:
            return 0.0

        samples = self._np.frombuffer(pcm16_mono, dtype=self._np.int16)
        if samples.size == 0:
            return 0.0
        samples = samples.astype(self._np.float32) / 32768.0
        if self.pending.size:
            samples = self._np.concatenate((self.pending, samples))

        probabilities = []
        cursor = 0
        while samples.size - cursor >= self.FRAME_SAMPLES:
            frame = samples[cursor:cursor + self.FRAME_SAMPLES]
            outputs = self.session.run(
                None,
                {
                    "input": frame.reshape(1, self.FRAME_SAMPLES),
                    "state": self.state,
                    "sr": self._np.asarray(self.sample_rate, dtype=self._np.int64),
                },
            )
            probabilities.append(float(outputs[0][0][0]))
            self.state = outputs[1]
            cursor += self.FRAME_SAMPLES

        self.pending = samples[cursor:].copy()
        return max(probabilities, default=0.0)
