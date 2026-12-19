$ErrorActionPreference = "Stop"

$Project = $PSScriptRoot
$Python = "$Project\.venv\Scripts\python.exe"

if (-not (Test-Path $Python)) {
    throw "Ambiente Python nao encontrado. Execute install.ps1 primeiro."
}

Set-Location $Project

# Nunca substituir configurações ou chaves existentes.
$EnvFile = Join-Path $Project ".env"
$EnvExample = Join-Path $Project ".env.example"
if (-not (Test-Path $EnvFile)) {
    if (-not (Test-Path $EnvExample)) {
        throw "Modelo .env.example nao encontrado. Atualize os arquivos do JARVIS."
    }
    Copy-Item $EnvExample $EnvFile
    Write-Host "Arquivo .env criado a partir do modelo. Configure o provedor de IA antes de usar o Brainstorm." -ForegroundColor Yellow
}

& $Python "$Project\main.py"
