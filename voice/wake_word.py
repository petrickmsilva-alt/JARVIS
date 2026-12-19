import re
import unicodedata

# Formas reconhecidas pelo Vosk como possiveis
# interpretacoes da palavra JARVIS.
WAKE_ALIASES = (
    "jarvis",
    "jervis",
    "javis",
    "javi",
    "jarbas",
    "jarras",
)

def normalize_text(text: str) -> str:
    text = (text or "").lower().strip()

    text = unicodedata.normalize("NFKD", text)

    text = "".join(
        char for char in text
        if not unicodedata.combining(char)
    )

    text = re.sub(r"[^\w\s]", " ", text)
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def extract_wake_command(text: str):
    # Os aliases são ASCII; procure no texto original para preservar acentos,
    # pontuação e nomes próprios no comando enviado à IA.
    original = (text or "").strip()
    aliases = "|".join(re.escape(alias) for alias in sorted(WAKE_ALIASES, key=len, reverse=True))
    match = re.search(r"(?<!\w)(?:" + aliases + r")(?!\w)", original, flags=re.IGNORECASE)
    if not match:
        return False, ""
    before = original[:match.start()].strip().rstrip(",;:").strip()
    after = original[match.end():].lstrip(" \t,;:").strip()
    command = " ".join(part for part in (before, after) if part)
    return True, command if any(char.isalnum() for char in command) else ""


if __name__ == "__main__":
    tests = [
        "jarvis",
        "jervis",
        "javis",
        "jarbas",
        "jarras",
        "ja vi",
        "jarvis abrir navegador",
        "jarbas status",
        "ativar",
        "bom dia",
    ]

    print("\nTESTE DE RECONHECIMENTO:\n")

    for phrase in tests:
        found, command = extract_wake_command(phrase)

        print(
            f"{phrase:25} -> "
            f"{'ATIVADO' if found else 'IGNORADO':10} "
            f"{command}"
        )
