import os,time,json,math,struct,traceback
from datetime import datetime
ROOT=r"C:\JARVIS";LOG=ROOT+r"\diagnostics\wasapi_44100_vosk_test.log"
os.makedirs(os.path.dirname(LOG),exist_ok=True)
def log(s):
 with open(LOG,"a",encoding="utf-8") as f:f.write(s+"\n")
 print(s,flush=True)
try:
 import sounddevice as sd
 from vosk import Model,KaldiRecognizer
 idx=12;rate=44100
 log("\n=== WASAPI 44100 TEST "+datetime.now().isoformat()+" ===")
 sd.check_input_settings(device=idx,samplerate=rate,channels=1,dtype="int16")
 model=Model(ROOT+r"\models\vosk-model-small-pt-0.3")
 rec=KaldiRecognizer(model,float(rate));rec.SetWords(True)
 log("MODEL_READY DEVICE12_WASAPI_44100")
 for n in (5,4,3,2,1):log("STARTING_IN="+str(n));time.sleep(1)
 log("SPEAK_NOW_CAPTURE_STARTED")
 total=0;peak=0;sq=0
 with sd.RawInputStream(device=idx,samplerate=rate,channels=1,dtype="int16",blocksize=11025) as stream:
  end=time.monotonic()+10
  while time.monotonic()<end:
   data,overflow=stream.read(11025);b=bytes(data);n=len(b)//2
   vals=struct.unpack("<"+"h"*n,b[:n*2]) if n else ()
   if vals:
    total+=n;sq+=sum(v*v for v in vals);peak=max(peak,max(abs(v) for v in vals))
   if rec.AcceptWaveform(b):
    result=json.loads(rec.Result());log("VOSK_SEGMENT "+json.dumps(result,ensure_ascii=False))
   else:
    p=json.loads(rec.PartialResult()).get("partial","")
    if p:log("VOSK_PARTIAL "+p)
 log("VOSK_FINAL "+json.dumps(json.loads(rec.FinalResult()),ensure_ascii=False))
 log("METRICS "+json.dumps({"seconds":round(total/rate,2),"rms":round(math.sqrt(sq/total),2) if total else 0,"peak":peak},ensure_ascii=False))
 log("WASAPI_44100_COMPLETE")
except Exception:log("FATAL "+traceback.format_exc())
