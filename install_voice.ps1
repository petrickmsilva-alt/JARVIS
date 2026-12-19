
# ============================================
# J.A.R.V.I.S ULTIMATE - FASE 2
# INSTALACAO DO SISTEMA DE VOZ
# VERSAO CORRIGIDA E COMPLETA
# ============================================

$ErrorActionPreference = "Stop"

$Project = "C:\JARVIS"
$Python = "$Project\.venv\Scripts\python.exe"
$Models = "$Project\models"
$ModelName = "vosk-model-small-pt-0.3"
$ModelPath = "$Models\$ModelName"
$ZipPath = "$Models\$ModelName.zip"
$RequirementsPath = "$Project\requirements.txt"
$ConfigPath = "$Project\config.py"

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "     J.A.R.V.I.S ULTIMATE - FASE 2" -ForegroundColor Cyan
Write-Host "       INSTALACAO DO SISTEMA DE VOZ" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# ------------------------------------------------
# 1. VERIFICAR AMBIENTE
# ------------------------------------------------

Write-Host "[1/6] Verificando ambiente Python..." -ForegroundColor Yellow

if (-not (Test-Path $Project)) {
    throw "Pasta do projeto nao encontrada: $Project"
}

if (-not (Test-Path $Python)) {
    throw "Python do ambiente virtual nao encontrado. Execute primeiro install.ps1."
}

& $Python --version

if ($LASTEXITCODE -ne 0) {
    throw "Nao foi possivel executar o Python."
}

New-Item -ItemType Directory -Force -Path $Models | Out-Null
New-Item -ItemType Directory -Force -Path "$Project\voice" | Out-Null

# ------------------------------------------------
# 2. INSTALAR DEPENDENCIAS
# ------------------------------------------------

Write-Host ""
Write-Host "[2/6] Instalando bibliotecas..." -ForegroundColor Yellow

$requirements = @'
openai
python-dotenv
requests
psutil
pyttsx3
PySide6
vosk
sounddevice
'@

Set-Content -Path $RequirementsPath -Value $requirements -Encoding UTF8

& $Python -m pip install --upgrade pip

if ($LASTEXITCODE -ne 0) {
    throw "Falha ao atualizar o pip."
}

& $Python -m pip install -r $RequirementsPath

if ($LASTEXITCODE -ne 0) {
    throw "Falha ao instalar as dependencias."
}

# ------------------------------------------------
# 3. BAIXAR MODELO VOSK
# ------------------------------------------------

Write-Host ""
Write-Host "[3/6] Verificando modelo de reconhecimento..." -ForegroundColor Yellow

$ModelValid = $false

if (Test-Path $ModelPath) {
    Write-Host "Modelo encontrado. Testando carregamento..." -ForegroundColor Cyan

    & $Python -c "from vosk import Model; Model(r'$ModelPath'); print('MODELO VOSK VALIDADO')"

    if ($LASTEXITCODE -eq 0) {
        $ModelValid = $true
    }
}

if (-not $ModelValid) {

    Write-Host "Modelo ausente ou invalido. Preparando download..." -ForegroundColor Yellow

    if (Test-Path $ModelPath) {
        Remove-Item -LiteralPath $ModelPath -Recurse -Force
    }

    if (-not (Test-Path $ZipPath)) {

        [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

        $Url = "https://alphacephei.com/vosk/models/$ModelName.zip"

        Write-Host "Baixando modelo de portugues brasileiro..."
        Write-Host "O download pode demorar alguns minutos."

        Invoke-WebRequest -Uri $Url -OutFile $ZipPath
    }

    if (-not (Test-Path $ZipPath)) {
        throw "O arquivo ZIP do modelo nao foi encontrado."
    }

    Write-Host "Extraindo modelo..." -ForegroundColor Cyan

    Expand-Archive -LiteralPath $ZipPath -DestinationPath $Models -Force

    if (-not (Test-Path $ModelPath)) {
        throw "A pasta do modelo nao foi criada corretamente."
    }

    Remove-Item -LiteralPath $ZipPath -Force

    Write-Host "Validando carregamento do modelo..." -ForegroundColor Cyan

    & $Python -c "from vosk import Model; Model(r'$ModelPath'); print('MODELO VOSK VALIDADO')"

    if ($LASTEXITCODE -ne 0) {
        throw "O modelo Vosk foi extraido, mas nao pode ser carregado."
    }
}

# ------------------------------------------------
# 4. ATUALIZAR CONFIGURACAO
# ------------------------------------------------

Write-Host ""
Write-Host "[4/6] Atualizando configuracao..." -ForegroundColor Yellow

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

VOSK_MODEL_PATH = BASE_DIR / "models" / "vosk-model-small-pt-0.3"

VOICE_LANGUAGE = "pt-BR"
VOICE_RATE = 175
VOICE_VOLUME = 1.0

# Identificador opcional de voz do Windows SAPI5.
# Deixe vazio para selecao automatica.
VOICE_ID = os.getenv("VOICE_ID", "")
'@

Set-Content -Path $ConfigPath -Value $config -Encoding UTF8

# ------------------------------------------------
# 5. TESTAR BIBLIOTECAS
# ------------------------------------------------

Write-Host ""
Write-Host "[5/6] Testando bibliotecas..." -ForegroundColor Yellow

& $Python -c "import vosk; print('VOSK: OK')"

if ($LASTEXITCODE -ne 0) {
    throw "Falha ao importar Vosk."
}

& $Python -c "import sounddevice; print('SOUNDDEVICE: OK')"

if ($LASTEXITCODE -ne 0) {
    throw "Falha ao importar SoundDevice."
}

& $Python -c "import pyttsx3; print('PYTTSX3: OK')"

if ($LASTEXITCODE -ne 0) {
    throw "Falha ao importar pyttsx3."
}

& $Python -c "from config import VOSK_MODEL_PATH; from vosk import Model; Model(str(VOSK_MODEL_PATH)); print('CONFIGURACAO E MODELO: OK')"

if ($LASTEXITCODE -ne 0) {
    throw "Falha ao validar configuracao ou modelo."
}

# ------------------------------------------------
# 6. CONCLUSAO
# ------------------------------------------------

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "       JARVIS VOICE ENGINE INSTALADO" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "Projeto: $Project"
Write-Host "Modelo: $ModelName"
Write-Host "Idioma: Portugues brasileiro"
Write-Host "Reconhecimento: Vosk"
Write-Host "Microfone: SoundDevice"
Write-Host "Sintese de voz: Windows SAPI5"
Write-Host ""
Write-Host "Todas as verificacoes foram concluidas." -ForegroundColor Green
Write-Host ""
Write-Host "PROXIMA ETAPA: configurar os modulos Python de voz."
Write-Host ""

