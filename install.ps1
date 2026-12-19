# Instala dependências sem reescrever código, dados ou configurações existentes.
$ErrorActionPreference = "Stop"
$Project = $PSScriptRoot
Set-Location $Project
if (-not (Test-Path (Join-Path $Project "requirements.txt"))) {
    throw "requirements.txt nao encontrado. Obtenha o projeto completo primeiro."
}
if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    throw "Python 3.11 ou superior nao encontrado no PATH."
}
& python -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)"
if ($LASTEXITCODE -ne 0) { throw "JARVIS exige Python 3.11 ou superior." }
$Python = Join-Path $Project ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) {
    & python -m venv (Join-Path $Project ".venv")
    if ($LASTEXITCODE -ne 0) { throw "Falha ao criar ambiente virtual." }
}
& $Python -m pip install -r (Join-Path $Project "requirements.txt")
if ($LASTEXITCODE -ne 0) { throw "Falha ao instalar dependencias; arquivos do projeto foram preservados." }
$envFile = Join-Path $Project ".env"
if (-not (Test-Path $envFile)) {
    Copy-Item (Join-Path $Project ".env.example") $envFile
    Write-Host "Arquivo .env criado. Configure a IA pela interface do JARVIS."
}
Write-Host "Instalacao concluida. Execute .\start.ps1"
