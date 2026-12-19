import os,time,json,math,struct,traceback
from datetime import datetime
ROOT=r"C:\JARVIS";LOG=ROOT+r"\diagnostics\wasapi_16k_vosk_test.log"
os.makedirs(os.path.dirname(LOG),exist_ok=True)
def log(s):
 with open(LOG,"a",encoding="utf-8") as f:f.write(s+"\n")
 print(s,flush=True)
try:
 import sounddevice as sd
 from vosk import Model,KaldiRecognizer
 idx=12; rate=16000
 log("\n=== WASAPI 16K TEST "+datetime.now().isoformat()+" ===")
 log("DEVICE "+json.dumps(sd.query_devices(idx),ensure_ascii=False))
 sd.check_input_settings(device=idx,samplerate=rate,channels=1,dtype="int16")
 log("INPUT_SETTINGS_16K_OK")
 model=Model(ROOT+r"\models\vosk-model-small-pt-0.3")
 rec=KaldiRecognizer(model,float(rate));rec.SetWords(True)
 log("MODEL_READY")
 for n in (5,4,3,2,1):log("STARTING_IN="+str(n));time.sleep(1)
 log("SPEAK_NOW_CAPTURE_STARTED")
 total=0;peak=0;sq=0
 with sd.RawInputStream(device=idx,samplerate=rate,channels=1,dtype="int16",blocksize=4000) as stream:
  end=time.monotonic()+10
  while time.monotonic()<end:
   data,overflow=stream.read(4000);b=bytes(data);n=len(b)//2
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
 log("WASAPI_16K_COMPLETE")
except Exception:log("FATAL "+traceback.format_exc())
