$ErrorActionPreference = "Stop"

$Project = "C:\JARVIS"
$Python = "$Project\.venv\Scripts\python.exe"

if (-not (Test-Path $Python)) {
    throw "Ambiente Python nao encontrado. Execute install.ps1 primeiro."
}

Set-Location $Project

& $Python "$Project\main.py"
