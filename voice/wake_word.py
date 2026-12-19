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
    normalized = normalize_text(text)

    # Prioriza expressoes com mais palavras.
    aliases = sorted(
        WAKE_ALIASES,
        key=len,
        reverse=True
    )

    for alias in aliases:
        pattern = r"(?<!\w)" + re.escape(alias) + r"(?!\w)"

        match = re.search(pattern, normalized)

        if match:
            command = (
                normalized[:match.start()] +
                " " +
                normalized[match.end():]
            ).strip()

            command = re.sub(r"\s+", " ", command)

            return True, command

    return False, ""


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
