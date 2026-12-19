import os,time,json,math,struct,traceback
from datetime import datetime
ROOT=r"C:\JARVIS";LOG=ROOT+r"\diagnostics\wasapi_stereo_channels_test.log"
os.makedirs(os.path.dirname(LOG),exist_ok=True)
def log(s):
 with open(LOG,"a",encoding="utf-8") as f:f.write(s+"\n")
 print(s,flush=True)
try:
 import sounddevice as sd
 from vosk import Model,KaldiRecognizer
 idx=12;rate=44100
 log("\n=== WASAPI STEREO CHANNEL TEST "+datetime.now().isoformat()+" ===")
 sd.check_input_settings(device=idx,samplerate=rate,channels=2,dtype="int16")
 model=Model(ROOT+r"\models\vosk-model-small-pt-0.3")
 recs=[KaldiRecognizer(model,float(rate)),KaldiRecognizer(model,float(rate))]
 log("MODEL_READY; CHANNELS=2")
 for n in (5,4,3,2,1):log("STARTING_IN="+str(n));time.sleep(1)
 log("SPEAK_NOW_CAPTURE_STARTED")
 sums=[0,0];counts=[0,0];peaks=[0,0];chunks=0
 with sd.RawInputStream(device=idx,samplerate=rate,channels=2,dtype="int16",blocksize=11025) as stream:
  end=time.monotonic()+10
  while time.monotonic()<end:
   data,overflow=stream.read(11025);b=bytes(data)
   vals=struct.unpack("<"+"h"*(len(b)//2),b[:len(b)//2*2])
   channels=[vals[0::2],vals[1::2]]
   for c in (0,1):
    a=channels[c]
    if a:
     sums[c]+=sum(v*v for v in a);counts[c]+=len(a);peaks[c]=max(peaks[c],max(abs(v) for v in a))
    cb=struct.pack("<"+"h"*len(a),*a)
    if recs[c].AcceptWaveform(cb):
     log(f"CHANNEL_{c+1}_SEGMENT "+json.dumps(json.loads(recs[c].Result()),ensure_ascii=False))
    else:
     p=json.loads(recs[c].PartialResult()).get("partial","")
     if p:log(f"CHANNEL_{c+1}_PARTIAL "+p)
   chunks+=1
 for c in (0,1):
  log(f"CHANNEL_{c+1}_FINAL "+json.dumps(json.loads(recs[c].FinalResult()),ensure_ascii=False))
  log(f"CHANNEL_{c+1}_METRICS "+json.dumps({"rms":round(math.sqrt(sums[c]/counts[c]),2) if counts[c] else 0,"peak":peaks[c],"samples":counts[c]},ensure_ascii=False))
 log("STEREO_TEST_COMPLETE")
except Exception:log("FATAL "+traceback.format_exc())
