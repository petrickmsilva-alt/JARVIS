import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

ASSISTANT_NAME = os.getenv("ASSISTANT_NAME", "JARVIS")

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

OLLAMA_URL = os.getenv(
    "OLLAMA_URL",
    "http://localhost:11434"
)

OLLAMA_MODEL = os.getenv(
    "OLLAMA_MODEL",
    "llama3.2"
)

DATABASE_PATH = BASE_DIR / "database" / "jarvis.db"

LOG_PATH = BASE_DIR / "logs" / "jarvis.log"

VOSK_MODEL_PATH = BASE_DIR / "models" / "vosk-model-small-pt-0.3"
SILERO_VAD_MODEL_PATH = BASE_DIR / "models" / "silero_vad.onnx"

VOICE_LANGUAGE = "pt-BR"
VOICE_RATE = 175
VOICE_VOLUME = 1.0

# Identificador opcional de voz do Windows SAPI5.
# Deixe vazio para selecao automatica.
VOICE_ID = os.getenv("VOICE_ID", "")
