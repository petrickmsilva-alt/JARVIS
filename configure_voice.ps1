
# ============================================================
# J.A.R.V.I.S ULTIMATE - INTEGRACAO COMPLETA DE VOZ
# Windows 10 | Python | Vosk | SoundDevice | pyttsx3
# ============================================================

$ErrorActionPreference = "Stop"

$Project = "C:\JARVIS"
$Python = "$Project\.venv\Scripts\python.exe"

Write-Host ""
Write-Host "============================================" -ForegroundColor Cyan
Write-Host " J.A.R.V.I.S - INTEGRACAO DO SISTEMA DE VOZ" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan

if (-not (Test-Path $Python)) {
    throw "Python nao encontrado: $Python"
}

# Criar pastas, sem apagar arquivos existentes
New-Item -ItemType Directory -Force -Path "$Project\voice" | Out-Null
New-Item -ItemType Directory -Force -Path "$Project\core" | Out-Null
New-Item -ItemType Directory -Force -Path "$Project\logs" | Out-Null
New-Item -ItemType Directory -Force -Path "$Project\database" | Out-Null

# ============================================================
# 1. NORMALIZACAO E PALAVRA DE ATIVACAO
# ============================================================

Write-Host "[1/5] Criando wake_word.py..." -ForegroundColor Yellow

$WakeWord = @'
import re
import unicodedata

WAKE_WORDS = ("jarvis", "jervis", "javis")


def normalize_text(text: str) -> str:
    text = (text or "").lower().strip()
    text = unicodedata.normalize("NFKD", text)
    text = "".join(
        char for char in text
        if not unicodedata.combining(char)
    )
    text = re.sub(r"[^\w\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def extract_wake_command(text: str):
    normalized = normalize_text(text)

    pattern = r"\b(?:jarvis|jervis|javis)\b"
    match = re.search(pattern, normalized)

    if not match:
        return False, ""

    command = (
        normalized[:match.start()] +
        " " +
        normalized[match.end():]
    ).strip()

    command = re.sub(r"\s+", " ", command)

    return True, command
'@

Set-Content -Path "$Project\voice\wake_word.py" -Value $WakeWord -Encoding UTF8

# ============================================================
# 2. SISTEMA DE VOZ
# ============================================================

Write-Host "[2/5] Criando speaker.py..." -ForegroundColor Yellow

$Speaker = @'
import pyttsx3

from config import VOICE_RATE, VOICE_VOLUME, VOICE_ID


class JarvisSpeaker:

    def __init__(self):
        self.engine = pyttsx3.init("sapi5")
        self.engine.setProperty("rate", VOICE_RATE)
        self.engine.setProperty("volume", VOICE_VOLUME)

        self.voices = self.engine.getProperty("voices")
        self.selected_voice = self._select_voice()

        if self.selected_voice:
            self.engine.setProperty("voice", self.selected_voice.id)
            print(
                "Voz selecionada:",
                self.selected_voice.name
            )
        else:
            print("AVISO: nenhuma voz do Windows foi encontrada.")

    def _select_voice(self):
        if not self.voices:
            return None

        # Preferencia por identificador definido pelo usuario
        if VOICE_ID:
            for voice in self.voices:
                if VOICE_ID.lower() in voice.id.lower():
                    return voice

            print("AVISO: VOICE_ID nao corresponde a uma voz instalada.")

        # Preferir vozes em portugues
        portuguese = []

        for voice in self.voices:
            info = (
                str(voice.name) + " " +
                str(voice.id) + " " +
                str(getattr(voice, "languages", ""))
            ).lower()

            if "pt-br" in info or "portuguese" in info or "portugues" in info:
                portuguese.append(voice)

        candidates = portuguese if portuguese else list(self.voices)

        # Tentar identificar uma voz masculina pelos metadados/nome.
        male_candidates = []

        for voice in candidates:
            gender = str(getattr(voice, "gender", "")).lower()
            name = (str(voice.name) + " " + str(voice.id)).lower()

            if "male" in gender or any(
                token in name
                for token in ("male", "antonio", "daniel", "ricardo")
            ):
                male_candidates.append(voice)

        if male_candidates:
            return male_candidates[0]

        # Se nao houver identificacao masculina, usar a voz
        # em portugues disponivel. O Windows pode oferecer
        # somente vozes femininas.
        return candidates[0] if candidates else None

    def speak(self, text):
        if not text:
            return

        print(f"JARVIS: {text}")

        self.engine.say(str(text))
        self.engine.runAndWait()

    def list_voices(self):
        print("\nVOZES INSTALADAS NO WINDOWS:\n")

        for index, voice in enumerate(self.voices):
            print(f"{index}: {voice.name}")
            print(f"   ID: {voice.id}")
            print(f"   Genero: {getattr(voice, 'gender', 'nao informado')}")
            print()
'@

Set-Content -Path "$Project\voice\speaker.py" -Value $Speaker -Encoding UTF8

# ============================================================
# 3. MICROFONE E RECONHECIMENTO DE VOZ
# ============================================================

Write-Host "[3/5] Criando listener.py..." -ForegroundColor Yellow

$Listener = @'
import json
import queue
import re
import time

import sounddevice as sd
from vosk import Model, KaldiRecognizer, SetLogLevel

from config import VOSK_MODEL_PATH
from voice.wake_word import extract_wake_command


class VoiceListener:

    SAMPLE_RATE = 16000
    BLOCK_SIZE = 8000

    def __init__(self, speaker, on_command, should_stop=None):
        self.speaker = speaker
        self.on_command = on_command
        self.should_stop = should_stop or (lambda: False)

        self.audio_queue = queue.Queue(maxsize=40)
        self.muted = False
        self.awaiting_command = False

        self.stop_requested = False

        SetLogLevel(-1)

        print("Carregando modelo de reconhecimento...")
        self.model = Model(str(VOSK_MODEL_PATH))
        self.recognizer = self._new_recognizer()

        print("Modelo de voz carregado.")

    def _new_recognizer(self):
        return KaldiRecognizer(self.model, self.SAMPLE_RATE)

    def _audio_callback(self, indata, frames, time_info, status):
        if self.muted:
            return

        if status:
            print("Aviso de audio:", status)

        audio_data = bytes(indata)

        try:
            self.audio_queue.put_nowait(audio_data)
        except queue.Full:
            try:
                self.audio_queue.get_nowait()
            except queue.Empty:
                pass

            try:
                self.audio_queue.put_nowait(audio_data)
            except queue.Full:
                pass

    def _clear_audio_queue(self):
        while True:
            try:
                self.audio_queue.get_nowait()
            except queue.Empty:
                break

    def _speak(self, text):
        if not text:
            return

        # Impede que o microfone reconheca a voz do proprio JARVIS.
        self.muted = True
        self._clear_audio_queue()

        try:
            self.speaker.speak(text)
        finally:
            time.sleep(0.35)
            self._clear_audio_queue()
            self.recognizer = self._new_recognizer()
            self.muted = False

    def _process_text(self, text):
        text = (text or "").strip().lower()

        if not text:
            return

        print(f"VOCE: {text}")

        found_wake, command = extract_wake_command(text)

        if found_wake:
            self.awaiting_command = False

            if command:
                response = self.on_command(command)
                self._speak(response)
            else:
                self.awaiting_command = True
                self._speak("Pois nao, senhor. Estou ouvindo.")

        elif self.awaiting_command:
            self.awaiting_command = False
            response = self.on_command(text)
            self._speak(response)

        if self.should_stop():
            self.stop_requested = True

    def run(self):
        print("\n========================================")
        print(" JARVIS ESTA OUVINDO")
        print(" Diga: JARVIS")
        print(" Para encerrar: JARVIS, sair")
        print("========================================\n")

        try:
            with sd.RawInputStream(
                samplerate=self.SAMPLE_RATE,
                blocksize=self.BLOCK_SIZE,
                dtype="int16",
                channels=1,
                callback=self._audio_callback
            ):
                while not self.stop_requested:
                    if self.should_stop():
                        break

                    try:
                        audio_data = self.audio_queue.get(timeout=0.5)
                    except queue.Empty:
                        continue

                    if self.muted:
                        continue

                    if self.recognizer.AcceptWaveform(audio_data):
                        result = json.loads(
                            self.recognizer.Result()
                        )

                        recognized_text = result.get("text", "")

                        if recognized_text:
                            self._process_text(recognized_text)

        except KeyboardInterrupt:
            print("\nInterrupcao solicitada.")

        except Exception as error:
            print("\nERRO NO SISTEMA DE AUDIO:")
            print(error)

            try:
                devices = sd.query_devices()
                print("\nDISPOSITIVOS DE AUDIO DISPONIVEIS:")
                print(devices)
            except Exception:
                pass

            raise

        print("\nSistema de reconhecimento encerrado.")
'@

Set-Content -Path "$Project\voice\listener.py" -Value $Listener -Encoding UTF8

# ============================================================
# 4. ASSISTENTE PRINCIPAL
# ============================================================

Write-Host "[4/5] Integrando core/assistant.py..." -ForegroundColor Yellow

$Assistant = @'
from datetime import datetime

from config import ASSISTANT_NAME
from core.memory import Memory
from voice.speaker import JarvisSpeaker
from voice.listener import VoiceListener


class JarvisAssistant:

    def __init__(self):
        self.memory = Memory()
        self.running = True

        self.speaker = JarvisSpeaker()

        self.listener = VoiceListener(
            speaker=self.speaker,
            on_command=self.handle_command,
            should_stop=lambda: not self.running
        )

    def handle_command(self, command):
        command = (command or "").strip().lower()

        if not command:
            return "Nao consegui entender o comando."

        self.memory.save("user", command)

        response = self._execute_command(command)

        self.memory.save("assistant", response)

        return response

    def _execute_command(self, command):

        if command in ("sair", "encerrar", "desligar", "fechar"):
            self.running = False
            return "Encerrando os sistemas. Ate logo, senhor."

        if command in ("ajuda", "comandos", "o que voce pode fazer"):
            return (
                "Comandos disponiveis: ajuda, status, "
                "horas, data e sair. "
                "Minha inteligencia conversacional sera integrada "
                "na proxima etapa."
            )

        if command in ("status", "situacao do sistema"):
            return (
                "Todos os modulos basicos estao inicializados. "
                "Reconhecimento de voz e memoria disponiveis."
            )

        if "hora" in command:
            current_time = datetime.now().strftime("%H:%M")
            return f"Agora sao {current_time}."

        if "data" in command or "dia e hoje" in command:
            current_date = datetime.now().strftime("%d/%m/%Y")
            return f"Hoje e {current_date}."

        if command in ("ola", "oi", "bom dia", "boa tarde", "boa noite"):
            return "Ola, senhor. Como posso ajudar?"

        return (
            "Comando recebido: " + command +
            ". Ainda nao tenho uma funcao configurada para essa solicitacao."
        )

    def start(self):
        try:
            self.speaker.speak(
                f"{ASSISTANT_NAME} inicializado. "
                "Sistemas de voz operacionais. "
                "Aguardando palavra de ativacao."
            )

            self.listener.run()

        finally:
            self.running = False
            self.memory.close()
            print("JARVIS encerrado.")
'@

Set-Content -Path "$Project\core\assistant.py" -Value $Assistant -Encoding UTF8

# ============================================================
# 5. VALIDACAO
# ============================================================

Write-Host "[5/5] Validando arquivos Python..." -ForegroundColor Yellow

& $Python -m py_compile `
    "$Project\voice\wake_word.py" `
    "$Project\voice\speaker.py" `
    "$Project\voice\listener.py" `
    "$Project\core\assistant.py"

if ($LASTEXITCODE -ne 0) {
    throw "Erro de sintaxe em um dos arquivos Python."
}

& $Python -c "from voice.wake_word import extract_wake_command; from voice.speaker import JarvisSpeaker; from voice.listener import VoiceListener; from core.assistant import JarvisAssistant; print('INTEGRACAO PYTHON: OK')"

if ($LASTEXITCODE -ne 0) {
    throw "Falha ao importar os modulos do JARVIS."
}

Write-Host ""
Write-Host "============================================" -ForegroundColor Green
Write-Host " INTEGRACAO DE VOZ CONCLUIDA" -ForegroundColor Green
Write-Host "============================================" -ForegroundColor Green
Write-Host ""
Write-Host "Arquivos criados:"
Write-Host "voice\wake_word.py"
Write-Host "voice\speaker.py"
Write-Host "voice\listener.py"
Write-Host "core\assistant.py"
Write-Host ""
Write-Host "A memoria existente foi preservada."
Write-Host ""
Write-Host "Proximo passo: testar o microfone e a voz."
