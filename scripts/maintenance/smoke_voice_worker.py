import sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from PySide6.QtCore import QCoreApplication
from voice.gui_worker import VoiceWorker
app=QCoreApplication([])
worker=VoiceWorker([])
states=[]
errors=[]
worker.state_changed.connect(states.append)
worker.failed.connect(errors.append)
worker.start()
deadline=time.monotonic()+20
while time.monotonic()<deadline and "OUVINDO — DIGA JARVIS" not in states and not errors:
 app.processEvents(); time.sleep(0.05)
if "OUVINDO — DIGA JARVIS" in states:
 time.sleep(1.0)
 worker.stop()
worker.wait(15000)
app.processEvents()
print("VOICE_WORKER_REACHED_LISTENING","OUVINDO — DIGA JARVIS" in states)
print("VOICE_WORKER_FINISHED",not worker.isRunning())
print("VOICE_STATES",states)
print("VOICE_ERRORS",errors)
assert "OUVINDO — DIGA JARVIS" in states and not worker.isRunning() and not errors
