import os, sys, time, json, math, struct, traceback
from datetime import datetime
ROOT = r"C:\JARVIS"
LOG = ROOT + r"\diagnostics\direct_input_capture.log"
os.makedirs(os.path.dirname(LOG), exist_ok=True)
def log(msg):
    with open(LOG, "a", encoding="utf-8") as f: f.write(msg + "\n")
    print(msg, flush=True)
try:
    import sounddevice as sd
    log("\n=== DIRECT BLOCKING INPUT CAPTURE " + datetime.now().isoformat() + " ===")
    log("DEFAULT_DEVICE=" + repr(sd.default.device))
    devices = sd.query_devices()
    for idx in (1, 6, 12):
        try:
            d = devices[idx]
            if int(d["max_input_channels"]) < 1:
                log(f"DEVICE {idx}: no input channels; skipped"); continue
            rate = int(round(d["default_samplerate"]))
            log(f"READY device={idx} name={d['name']} rate={rate} channels=1")
            for n in (5,4,3,2,1):
                log(f"STARTING_IN={n}"); time.sleep(1)
            log("SPEAK_NOW_CAPTURE_STARTED")
            chunks=[]
            with sd.RawInputStream(device=idx, samplerate=rate, channels=1, dtype="int16", blocksize=0) as stream:
                remaining = int(rate * 6)
                while remaining > 0:
                    frames = min(remaining, int(rate * 0.25))
                    data, overflowed = stream.read(frames)
                    chunks.append(bytes(data))
                    remaining -= frames
            raw=b"".join(chunks)
            count=len(raw)//2
            vals=struct.unpack("<"+"h"*count, raw[:count*2]) if count else ()
            squares=sum(v*v for v in vals)
            rms=math.sqrt(squares/count) if count else 0.0
            peak=max((abs(v) for v in vals), default=0)
            nonzero=sum(1 for v in vals if v)/count*100 if count else 0.0
            frame_n=max(1,int(rate*0.1)); frms=[]
            for p in range(0,count-frame_n+1,frame_n):
                seg=vals[p:p+frame_n]
                frms.append(math.sqrt(sum(v*v for v in seg)/len(seg)))
            result={"device":idx,"name":d["name"],"rate":rate,"seconds":round(count/rate,2),"rms":round(rms,2),"peak":peak,"nonzero_percent":round(nonzero,2),"frames_100ms":len(frms),"active_frames_over_250":sum(v>250 for v in frms),"max_frame_rms":round(max(frms) if frms else 0,2)}
            log("CAPTURE_RESULT "+json.dumps(result,ensure_ascii=False))
            if peak > 1000 and rms > 80:
                log("SIGNAL_DETECTED_STOPPING_DEVICE_SCAN"); break
            log("SIGNAL_LOW_TRY_NEXT_DEVICE")
        except Exception as e:
            log(f"DEVICE {idx} ERROR {type(e).__name__}: {e}")
    log("DIRECT_CAPTURE_COMPLETE")
except Exception:
    log("FATAL "+traceback.format_exc())
