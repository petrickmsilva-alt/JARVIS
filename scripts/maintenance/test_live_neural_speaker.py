import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from voice.speaker import JarvisSpeaker
speaker=JarvisSpeaker()
started=time.perf_counter()
ok=speaker.speak("Olá, Diretor. Agora estou usando a voz neural masculina Antonio, da Microsoft Edge.")
print("EDGE_SPEAKER_OK",ok)
print("TOTAL_SPEAK_SECONDS",round(time.perf_counter()-started,3))
