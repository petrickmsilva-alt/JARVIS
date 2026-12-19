import sys,time,threading
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from voice.speaker import JarvisSpeaker
stop=threading.Event()
timer=threading.Timer(3.6,stop.set)
timer.start()
started=time.perf_counter()
ok=JarvisSpeaker().speak(
 "Diretor, este é um teste de interrupção da voz neural. O áudio deve parar imediatamente quando o sinal for acionado. Continuarei falando por vários segundos para validar o cancelamento.",
 stop_event=stop,
)
timer.join()
elapsed=time.perf_counter()-started
print("EDGE_TTS_INTERRUPT_OK",not ok)
print("INTERRUPT_TOTAL_SECONDS",round(elapsed,3))
print("STOP_EVENT_SET",stop.is_set())
assert not ok and stop.is_set() and elapsed < 7
