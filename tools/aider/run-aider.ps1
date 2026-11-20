<#
.SYNOPSIS
    Lance Aider sur un backend de modèle donné, avec journalisation pour les métriques.

.EXAMPLE
    .\tools\aider\run-aider.ps1 -Backend local backend/main.py
    .\tools\aider\run-aider.ps1 -Backend groq -Message "Ajoute la route GET /departments" backend/main.py

.NOTES
    local  : LM Studio (Qwen 3.5 9B) sur la machine RTX 3070, via Tailscale  -> runs MESURÉS
    kaggle : même modèle servi par Ollama sur Kaggle, via tunnel cloudflared  -> runs MESURÉS (secours)
    groq   : API gratuite Groq, modèle différent                              -> développement seulement
#>
param(
    [Parameter(Mandatory)][ValidateSet("local", "kaggle", "groq")][string]$Backend,
    [string]$Message,
    [Parameter(ValueFromRemainingArguments)][string[]]$Files
)

$ErrorActionPreference = "Stop"
$root = Resolve-Path "$PSScriptRoot\..\.."
Set-Location $root

# --- Lecture de tools/aider/.env -------------------------------------------
$envFile = Join-Path $PSScriptRoot ".env"
if (-not (Test-Path $envFile)) { throw "Fichier manquant : $envFile (copier .env.example)" }
$cfg = @{}
foreach ($line in Get-Content $envFile) {
    if ($line -match '^\s*([A-Z_]+)\s*=\s*(.*)\s*$') { $cfg[$Matches[1]] = $Matches[2] }
}

# --- Choix du backend ------------------------------------------------------
$measured = $true
switch ($Backend) {
    "local" {
        $model = $cfg.LOCAL_MODEL; $base = $cfg.LOCAL_API_BASE
        $env:OPENAI_API_BASE = $base; $env:OPENAI_API_KEY = "lm-studio"
    }
    "kaggle" {
        $model = $cfg.KAGGLE_MODEL; $base = $cfg.KAGGLE_API_BASE
        $env:OPENAI_API_BASE = $base; $env:OPENAI_API_KEY = "ollama"
    }
    "groq" {
        if (-not $cfg.GROQ_API_KEY) { throw "GROQ_API_KEY vide dans $envFile" }
        $model = $cfg.GROQ_MODEL; $base = "https://api.groq.com/openai/v1"
        $env:GROQ_API_KEY = $cfg.GROQ_API_KEY
        $measured = $false
        Write-Warning "Backend groq : modèle différent du modèle de référence. Ne pas utiliser pour les mesures."
    }
}

# --- Vérification que le serveur répond (évite de mesurer une panne réseau) ---
if ($Backend -ne "groq") {
    try {
        $models = Invoke-RestMethod -Uri "$base/models" -TimeoutSec 10
        Write-Host "Serveur joignable : $base ($($models.data.Count) modèle(s))"
    } catch {
        throw "Serveur injoignable : $base. Vérifier que LM Studio/Ollama tourne et que Tailscale/le tunnel est actif."
    }
}

# --- Journaux : un dossier par session --------------------------------------
$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$logDir = Join-Path $root "logs\aider\$stamp-$Backend"
New-Item -ItemType Directory -Force $logDir | Out-Null

# Ligne de métadonnées (lue par le script de métriques)
$meta = [ordered]@{
    started_at = (Get-Date).ToString("o")
    backend    = $Backend
    model      = $model
    measured   = $measured
    user       = $env:USERNAME
    git_branch = (git rev-parse --abbrev-ref HEAD)
    git_head   = (git rev-parse --short HEAD)
    files      = $Files
    message    = $Message
    log_dir    = $logDir
}
$meta | ConvertTo-Json -Compress | Add-Content (Join-Path $root "logs\aider\runs.jsonl") -Encoding utf8

# --- Lancement -------------------------------------------------------------
$aiderArgs = @(
    "--config", "tools/aider/.aider.conf.yml",
    "--model", $model,
    "--chat-history-file", "$logDir\chat.md",
    "--input-history-file", "$logDir\input.txt",
    "--llm-history-file", "$logDir\llm.txt"
)
if ($Message) { $aiderArgs += @("--message", $Message) }
if ($Files)   { $aiderArgs += $Files }

$sw = [Diagnostics.Stopwatch]::StartNew()
aider @aiderArgs
$code = $LASTEXITCODE
$sw.Stop()

[ordered]@{ ended_at = (Get-Date).ToString("o"); log_dir = $logDir; exit_code = $code;
            duration_s = [math]::Round($sw.Elapsed.TotalSeconds, 1) } |
    ConvertTo-Json -Compress | Add-Content (Join-Path $root "logs\aider\runs.jsonl") -Encoding utf8
Write-Host "Session terminée en $([math]::Round($sw.Elapsed.TotalSeconds,1)) s — journaux : $logDir"
exit $code
