
import json
import sounddevice as sd
from vosk import Model, KaldiRecognizer

print("Carregando modelo...")
model = Model("models/vosk-model-small-pt-0.3")
recognizer = KaldiRecognizer(model, 16000)

print("\nFale: JARVIS")
print("Depois fale: Ola, JARVIS")
print("Pressione Ctrl+C para encerrar.\n")

with sd.RawInputStream(
    samplerate=16000,
    blocksize=8000,
    dtype="int16",
    channels=1
) as stream:
    while True:
        data, overflowed = stream.read(4000)

        if recognizer.AcceptWaveform(bytes(data)):
            result = json.loads(recognizer.Result())
            text = result.get("text", "")
            if text:
                print("RECONHECIDO:", text)
