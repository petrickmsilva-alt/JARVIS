
import json
import sounddevice as sd
from vosk import Model, KaldiRecognizer, SetLogLevel

SetLogLevel(-1)

print("Carregando modelo...")
model = Model("models/vosk-model-small-pt-0.3")

grammar = json.dumps([
    "jarvis",
    "jervis",
    "javis",
    "jarbas",
    "jarras",
    "ok jarvis",
    "jarvis status",
    "jarvis sair",
    "[unk]"
])

recognizer = KaldiRecognizer(model, 16000, grammar)

print("\nTESTE DE PALAVRA DE ATIVACAO")
print("Fale JARVIS, depois outras palavras.")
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
