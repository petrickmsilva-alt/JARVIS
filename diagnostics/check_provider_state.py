from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.services.settings import Settings

settings = Settings.from_environment()
print("PROVIDER=" + str(settings.ai_provider))
print("GROQ_KEY_CONFIGURED=" + str(bool(getattr(settings, "groq_api_key", ""))))
print("OPENAI_KEY_CONFIGURED=" + str(bool(getattr(settings, "openai_api_key", ""))))
print("PAID_AI_ALLOWED=" + str(getattr(settings, "allow_paid_ai", False)))
print("GROQ_MODEL=" + str(getattr(settings, "groq_model", "")))
