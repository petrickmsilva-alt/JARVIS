import os, time, json, math, struct, traceback
from datetime import datetime
ROOT=r"C:\JARVIS"; LOG=ROOT+r"\diagnostics\device12_vosk_test.log"
os.makedirs(os.path.dirname(LOG),exist_ok=True)
def log(s):
    with open(LOG,"a",encoding="utf-8") as f:f.write(s+"\n")
    print(s,flush=True)
try:
    import sounddevice as sd
    from vosk import Model, KaldiRecognizer
    model_path=ROOT+r"\models\vosk-model-small-pt-0.3"
    log("\n=== DEVICE 12 VOSK TEST "+datetime.now().isoformat()+" ===")
    log("LOADING_VOSK_MODEL")
    model=Model(model_path)
    log("VOSK_MODEL_READY")
    idx=12; d=sd.query_devices(idx); rate=int(round(d["default_samplerate"]))
    log(f"READY device={idx} name={d['name']} rate={rate}")
    for n in (5,4,3,2,1):
        log(f"STARTING_IN={n}");time.sleep(1)
    log("SPEAK_NOW_CAPTURE_STARTED")
    rec=KaldiRecognizer(model,float(rate));rec.SetWords(True)
    raw_total=0; chunks=0; rms_acc=0; peak=0
    with sd.RawInputStream(device=idx,samplerate=rate,channels=1,dtype="int16",blocksize=int(rate*.25)) as stream:
        end=time.monotonic()+8
        while time.monotonic()<end:
            data,overflow=stream.read(int(rate*.25))
            b=bytes(data); raw_total+=len(b);chunks+=1
            n=len(b)//2
            vals=struct.unpack("<"+"h"*n,b[:n*2]) if n else ()
            if vals:
                peak=max(peak,max(abs(v) for v in vals))
                rms_acc += sum(v*v for v in vals)
            if rec.AcceptWaveform(b):
                log("VOSK_SEGMENT "+rec.Result())
            else:
                partial=json.loads(rec.PartialResult()).get("partial","")
                if partial: log("VOSK_PARTIAL "+partial)
    final=json.loads(rec.FinalResult())
    samples=raw_total//2
    log("VOSK_FINAL "+json.dumps(final,ensure_ascii=False))
    log("AUDIO_METRICS "+json.dumps({"device":idx,"sample_rate":rate,"seconds":round(samples/rate,2),"rms":round(math.sqrt(rms_acc/samples),2) if samples else 0,"peak":peak,"chunks":chunks},ensure_ascii=False))
    log("VOSK_TEST_COMPLETE")
except Exception:log("FATAL "+traceback.format_exc())
