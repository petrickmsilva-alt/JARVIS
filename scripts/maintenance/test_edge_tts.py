import asyncio, tempfile, time, ctypes
from pathlib import Path
import edge_tts

async def main():
    voices = await edge_tts.list_voices()
    chosen = [v for v in voices if v.get("ShortName") == "pt-BR-AntonioNeural"]
    print("ANTONIO_VOICE_AVAILABLE", bool(chosen))
    print("PT_BR_MALE_VOICES", [v.get("ShortName") for v in voices if v.get("Locale") == "pt-BR" and v.get("Gender") == "Male"])
    if not chosen:
        return
    with tempfile.TemporaryDirectory(prefix="jarvis_tts_") as folder:
        audio = Path(folder) / "voice.mp3"
        started = time.perf_counter()
        await edge_tts.Communicate("Olá, Diretor. Esta é a nova voz masculina do JARVIS.", "pt-BR-AntonioNeural", rate="+8%").save(str(audio))
        print("EDGE_TTS_GENERATION_SECONDS", round(time.perf_counter()-started, 3))
        print("MP3_BYTES", audio.stat().st_size)
        winmm = ctypes.WinDLL("winmm")
        send = winmm.mciSendStringW
        send.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_void_p]
        send.restype = ctypes.c_uint
        alias = "jarvistest"
        err = send(f'open "{audio}" type mpegvideo alias {alias}', None, 0, None)
        print("MCI_OPEN_ERROR", err)
        if err:
            buf=ctypes.create_unicode_buffer(512); winmm.mciGetErrorStringW(err,buf,512); print("MCI_OPEN_MESSAGE",buf.value); return
        started = time.perf_counter()
        err = send(f"play {alias} wait", None, 0, None)
        print("MCI_PLAY_ERROR", err, "PLAY_SECONDS", round(time.perf_counter()-started,3))
        send(f"close {alias}", None, 0, None)
        assert err == 0
asyncio.run(main())
