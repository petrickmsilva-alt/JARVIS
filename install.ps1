
# ==========================================
# J.A.R.V.I.S ULTIMATE
# INSTALADOR PRINCIPAL - WINDOWS 10
# ==========================================

$ErrorActionPreference = "Stop"

$Project = "C:\JARVIS"

Write-Host ""
Write-Host "======================================" -ForegroundColor Cyan
Write-Host "       J.A.R.V.I.S ULTIMATE"
Write-Host "       INICIALIZANDO INSTALADOR"
Write-Host "======================================" -ForegroundColor Cyan
Write-Host ""

# 1. Verificar Windows
Write-Host "[1/7] Verificando sistema..." -ForegroundColor Yellow

$os = Get-CimInstance Win32_OperatingSystem
Write-Host "Sistema: $($os.Caption)"
Write-Host "Versao: $($os.Version)"

# 2. Detectar hardware
Write-Host ""
Write-Host "[2/7] Detectando hardware..." -ForegroundColor Yellow

$computer = Get-CimInstance Win32_ComputerSystem
$ramGB = [math]::Round($computer.TotalPhysicalMemory / 1GB, 2)

Write-Host "Memoria RAM: $ramGB GB"

$gpus = Get-CimInstance Win32_VideoController

foreach ($gpu in $gpus) {
    Write-Host "GPU: $($gpu.Name)"
}

$cpu = Get-CimInstance Win32_Processor
Write-Host "Processador: $($cpu.Name)"

# 3. Verificar Python
Write-Host ""
Write-Host "[3/7] Verificando Python..." -ForegroundColor Yellow

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    throw "Python nao encontrado no PATH. Reinstale Python marcando Add Python to PATH."
}

$pythonVersion = python -c "import sys; print('.'.join(map(str, sys.version_info[:3])))"
$parsedVersion = [version]$pythonVersion

Write-Host "Python encontrado: $pythonVersion"

if ($parsedVersion -lt [version]"3.10") {
    throw "JARVIS exige Python 3.10 ou superior."
}

# 4. Criar estrutura
Write-Host ""
Write-Host "[4/7] Criando estrutura..." -ForegroundColor Yellow

$folders = @(
    "core",
    "ai",
    "voice",
    "automation",
    "interface",
    "interface\assets",
    "database",
    "logs",
    "scripts"
)

New-Item -ItemType Directory -Force -Path $Project | Out-Null

foreach ($folder in $folders) {
    New-Item -ItemType Directory -Force `
        -Path "$Project\$folder" | Out-Null

    New-Item -ItemType File -Force `
        -Path "$Project\$folder\__init__.py" | Out-Null
}

Set-Location $Project

# 5. Criar ambiente virtual
Write-Host ""
Write-Host "[5/7] Criando ambiente Python..." -ForegroundColor Yellow

if (-not (Test-Path "$Project\.venv\Scripts\python.exe")) {
    python -m venv "$Project\.venv"
}

$venvPython = "$Project\.venv\Scripts\python.exe"

# Atualizar pip
& $venvPython -m pip install --upgrade pip

if ($LASTEXITCODE -ne 0) {
    throw "Falha ao atualizar pip."
}

# 6. Criar dependencias
Write-Host ""
Write-Host "[6/7] Instalando dependencias..." -ForegroundColor Yellow

$requirements = @'
openai
python-dotenv
requests
psutil
pyttsx3
PySide6
'@

Set-Content -Path "$Project\requirements.txt" `
    -Value $requirements -Encoding UTF8

& $venvPython -m pip install -r "$Project\requirements.txt"

if ($LASTEXITCODE -ne 0) {
    throw "Falha na instalacao das dependencias."
}

# 7. Criar arquivos iniciais
Write-Host ""
Write-Host "[7/7] Criando arquivos iniciais..." -ForegroundColor Yellow

$config = @'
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
'@

Set-Content "$Project\config.py" $config -Encoding UTF8

$main = @'
from core.assistant import JarvisAssistant

def main():
    print("=" * 48)
    print("       J.A.R.V.I.S ULTIMATE")
    print("       SISTEMA INICIALIZADO")
    print("=" * 48)

    assistant = JarvisAssistant()
    assistant.start()

if __name__ == "__main__":
    main()
'@

Set-Content "$Project\main.py" $main -Encoding UTF8

$assistant = @'
from config import ASSISTANT_NAME
from core.memory import Memory

class JarvisAssistant:

    def __init__(self):
        self.memory = Memory()
        self.running = True

    def start(self):
        print(f"\n{ASSISTANT_NAME}: Bom dia, senhor.")
        print("Sistema basico operacional.")
        print("Digite 'ajuda' para ver os comandos.")
        print("Digite 'sair' para encerrar.\n")

        while self.running:
            try:
                command = input("VOCE: ").strip()

                if not command:
                    continue

                command_lower = command.lower()

                if command_lower in ("sair", "encerrar", "exit"):
                    self.running = False
                    print(f"{ASSISTANT_NAME}: Ate logo, senhor.")
                    break

                elif command_lower == "ajuda":
                    print("Comandos: ajuda, status, sair")

                elif command_lower == "status":
                    print(f"{ASSISTANT_NAME}: Sistema operacional.")
                    print("Memoria e banco de dados ativos.")

                else:
                    print(
                        f"{ASSISTANT_NAME}: "
                        "Modulo de inteligencia sera ativado "
                        "na proxima etapa."
                    )

            except KeyboardInterrupt:
                self.running = False
                print("\nEncerrando JARVIS...")

            except Exception as error:
                print(f"Erro: {error}")

        self.memory.close()
'@

Set-Content "$Project\core\assistant.py" $assistant -Encoding UTF8

$memory = @'
import sqlite3
from config import DATABASE_PATH

class Memory:

    def __init__(self):
        self.connection = sqlite3.connect(DATABASE_PATH)

        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        self.connection.commit()

    def save(self, role, content):
        self.connection.execute(
            "INSERT INTO conversations (role, content) VALUES (?, ?)",
            (role, content)
        )
        self.connection.commit()

    def close(self):
        self.connection.close()
'@

Set-Content "$Project\core\memory.py" $memory -Encoding UTF8

$envExample = @'
ASSISTANT_NAME=JARVIS
OPENAI_API_KEY=
OLLAMA_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2
'@

Set-Content "$Project\.env.example" $envExample -Encoding UTF8

if (-not (Test-Path "$Project\.env")) {
    Copy-Item "$Project\.env.example" "$Project\.env"
}

$gitignore = @'
.venv/
.env
__pycache__/
*.pyc
logs/
'@

Set-Content "$Project\.gitignore" $gitignore -Encoding UTF8

$startScript = @'
$ErrorActionPreference = "Stop"

$Project = "C:\JARVIS"
$Python = "$Project\.venv\Scripts\python.exe"

if (-not (Test-Path $Python)) {
    throw "Ambiente Python nao encontrado. Execute install.ps1 primeiro."
}

Set-Location $Project

& $Python "$Project\main.py"
'@

Set-Content "$Project\start.ps1" $startScript -Encoding UTF8

# Testar imports
Write-Host ""
Write-Host "Testando dependencias..." -ForegroundColor Yellow

& $venvPython -c "import openai, dotenv, requests, psutil, pyttsx3, PySide6"

if ($LASTEXITCODE -ne 0) {
    throw "O teste de dependencias falhou."
}

Write-Host ""
Write-Host "======================================" -ForegroundColor Green
Write-Host "       JARVIS INSTALADO!"
Write-Host "======================================" -ForegroundColor Green
Write-Host ""
Write-Host "Pasta: $Project"
Write-Host "RAM detectada: $ramGB GB"
Write-Host "Python: $pythonVersion"
Write-Host ""
Write-Host "Para iniciar:"
Write-Host "cd C:\JARVIS" -ForegroundColor Cyan
Write-Host ".\start.ps1" -ForegroundColor Cyan
Write-Host ""
