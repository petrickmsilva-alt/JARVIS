$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$envPath = Join-Path $projectRoot ".env"
$examplePath = Join-Path $projectRoot ".env.example"
$backupDir = Join-Path $projectRoot "backups"

if (-not (Test-Path -LiteralPath $envPath)) {
    if (-not (Test-Path -LiteralPath $examplePath)) {
        throw "Arquivo .env.example não encontrado."
    }
    Copy-Item -LiteralPath $examplePath -Destination $envPath
}

$secureKey = Read-Host "Cole a chave da sua conta Groq Free (a entrada ficará oculta)" -AsSecureString
$bstr = [IntPtr]::Zero
$apiKey = $null

try {
    $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secureKey)
    $apiKey = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)

    if ([string]::IsNullOrWhiteSpace($apiKey)) {
        throw "A chave Groq não pode ficar vazia."
    }

    New-Item -ItemType Directory -Path $backupDir -Force | Out-Null
    $backupPath = Join-Path $backupDir ("env-before-groq-" + (Get-Date -Format "yyyyMMdd-HHmmss") + ".bak")
    Copy-Item -LiteralPath $envPath -Destination $backupPath

    $managed = [ordered]@{
        "AI_PROVIDER" = "groq"
        "GROQ_API_KEY" = $apiKey
        "GROQ_MODEL" = "openai/gpt-oss-120b"
        "GROQ_TRANSCRIPTION_MODEL" = "whisper-large-v3-turbo"
        "ALLOW_PAID_AI" = "0"
    }

    $seen = @{}
    $updatedLines = [System.Collections.Generic.List[string]]::new()

    foreach ($line in [System.IO.File]::ReadAllLines($envPath)) {
        if ($line -match '^\s*(AI_PROVIDER|GROQ_API_KEY|GROQ_MODEL|GROQ_TRANSCRIPTION_MODEL|ALLOW_PAID_AI)\s*=') {
            $name = $Matches[1]
            $updatedLines.Add("$name=$($managed[$name])")
            $seen[$name] = $true
        }
        else {
            $updatedLines.Add($line)
        }
    }

    foreach ($name in $managed.Keys) {
        if (-not $seen.ContainsKey($name)) {
            $updatedLines.Add("$name=$($managed[$name])")
        }
    }

    $encoding = [System.Text.UTF8Encoding]::new($false)
    [System.IO.File]::WriteAllLines($envPath, $updatedLines, $encoding)

    Write-Host "Configuração do JARVIS para Groq Free concluída." -ForegroundColor Green
    Write-Host "Backup criado em: $backupPath"
    Write-Host "A chave não foi exibida nem incluída na saída."
    Write-Host "Feche e abra o JARVIS para carregar a configuração."
}
finally {
    if ($bstr -ne [IntPtr]::Zero) {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
    }
    $apiKey = $null
    $secureKey = $null
}
