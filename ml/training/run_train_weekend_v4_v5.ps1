# IADAF — train week-end séquentiel v4 → v5A → v5B
# Usage (vendredi soir, depuis la racine du repo) :
#   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
#   .\ml\training\run_train_weekend_v4_v5.ps1
#
# Options :
#   -SkipExport          pas d'export GGUF (plus rapide, LoRA seulement)
#   -AllowLowHit         ignore la gate RAG Hit@3
#   -ContinueOnError     enchaîne même si un track échoue
#   -Only v4,v5a,v5b     sous-ensemble (défaut: les 3)
#   -Smoke               MaxSteps=20 + SkipExport (validation rapide)
param(
    [string[]]$Only = @("v4", "v5a", "v5b"),
    [switch]$SkipExport,
    [switch]$AllowLowHit,
    [switch]$ContinueOnError,
    [switch]$Smoke,
    [int]$MaxSteps = 0
)

$ErrorActionPreference = "Stop"
# PS7+ : warnings stderr Python (torch) ≠ échec
$PSNativeCommandUseErrorActionPreference = $false
# ml/training → ml → repo root
$MlRoot = Split-Path -Parent $PSScriptRoot
$RepoRoot = Split-Path -Parent $MlRoot
Set-Location $RepoRoot

$venvPy = Join-Path $RepoRoot "ml\.venv\Scripts\python.exe"
if (Test-Path $venvPy) {
    $env:IADAF_PYTHON = $venvPy
}

$logDir = Join-Path $RepoRoot "ml\artifacts\results\current\weekend_train"
New-Item -ItemType Directory -Force -Path $logDir | Out-Null
$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$masterLog = Join-Path $logDir "weekend_$stamp.log"

function Write-Log([string]$msg, [string]$color = "Cyan") {
    $line = "[{0}] {1}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $msg
    Write-Host $line -ForegroundColor $color
    Add-Content -Path $masterLog -Value $line
}

function Assert-BaseReady([string]$relPath, [string]$label) {
    $p = Join-Path $RepoRoot $relPath
    if (-not (Test-Path $p)) {
        throw "Base manquante pour $label : $p — lancez: py -3.12 ml\.tools\fetch_train_deps.py --models-only"
    }
    $weights = Get-ChildItem $p -Recurse -File -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -match '\.safetensors$' }
    $bytes = ($weights | Measure-Object Length -Sum).Sum
    if (-not $weights -or $bytes -lt 1GB) {
        throw "Base incomplète pour $label ($p, weights={0:n2} GB)" -f (($bytes / 1GB))
    }
    Write-Log ("OK base {0}: {1:n2} GB weights" -f $label, ($bytes / 1GB)) "DarkGray"
}

Write-Log "=== IADAF weekend train start ==="
Write-Log "Repo: $RepoRoot"
Write-Log "Python: $env:IADAF_PYTHON"
Write-Log ("Tracks: {0}" -f ($Only -join ", "))

if ($Smoke) {
    $MaxSteps = 20
    $SkipExport = $true
    Write-Log "SMOKE mode: MaxSteps=20 SkipExport" "Yellow"
}

# Préflight CUDA
& $env:IADAF_PYTHON -c "import torch; assert torch.cuda.is_available(), 'no CUDA'; print(torch.cuda.get_device_name(0), round(torch.cuda.get_device_properties(0).total_memory/1024**3,1), 'GB')"
if ($LASTEXITCODE -ne 0) { throw "Python CUDA KO — activez ml\.venv ou IADAF_PYTHON" }

# Bases requises selon tracks
$need = @{}
foreach ($t in $Only) {
    switch ($t.ToLowerInvariant()) {
        "v4"  { $need["v4"]  = "ml\artifacts\base_models\Qwen3-8B" }
        "v5a" { $need["v5a"] = "ml\artifacts\base_models\Ministral-3-8B-Instruct-2512-BF16-text" }
        "v5b" { $need["v5b"] = "ml\artifacts\base_models\Ministral-3-14B-Instruct-2512-BF16-text" }
        default { throw "Track inconnu: $t (attendu v4|v5a|v5b)" }
    }
}
foreach ($k in $need.Keys) { Assert-BaseReady $need[$k] $k }

# Datasets
foreach ($ds in @(
    "ml\datasets\processed\instruct_train_v4.jsonl",
    "ml\datasets\processed\instruct_train_v5.jsonl"
)) {
    $p = Join-Path $RepoRoot $ds
    if (-not (Test-Path $p)) { throw "Dataset manquant: $p" }
}

Write-Host ""
Write-Host "Arrêtez llama-server / TRT-LLM maintenant (VRAM exclusive)." -ForegroundColor Yellow
Write-Log "Starting sequential trains…"

$results = @()
foreach ($t in $Only) {
    $tag = $t.ToLowerInvariant()
    $trackLog = Join-Path $logDir "${tag}_$stamp.log"
    Write-Log ">>> START $tag" "Green"

    # Hashtable splat — NE PAS passer @("-SkipBuild") (ça finit en $Config positionnel).
    $trainParams = @{ SkipBuild = $true }
    if ($SkipExport) { $trainParams["SkipExport"] = $true }
    if ($AllowLowHit) { $trainParams["AllowLowHit"] = $true }
    if ($MaxSteps -gt 0) { $trainParams["MaxSteps"] = $MaxSteps }

    $script = $null
    if ($tag -eq "v4") {
        $script = Join-Path $RepoRoot "ml\training\run_train_v4.ps1"
    } elseif ($tag -eq "v5a") {
        $script = Join-Path $RepoRoot "ml\training\run_train_v5.ps1"
        $trainParams["Variant"] = "A"
    } elseif ($tag -eq "v5b") {
        $script = Join-Path $RepoRoot "ml\training\run_train_v5.ps1"
        $trainParams["Variant"] = "B"
    }

    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    $prevEap = $ErrorActionPreference
    try {
        # stderr Python (warnings) ne doit pas tuer le pipeline
        $ErrorActionPreference = "Continue"
        & $script @trainParams *>&1 |
            ForEach-Object {
                if ($_ -is [System.Management.Automation.ErrorRecord]) { $_.ToString() } else { $_ }
            } |
            Tee-Object -FilePath $trackLog
        if (-not $?) {
            throw "train script a échoué (voir $trackLog)"
        }
        $sw.Stop()
        Write-Log ("<<< DONE {0} in {1:n1} min" -f $tag, $sw.Elapsed.TotalMinutes) "Green"
        $results += [pscustomobject]@{ track = $tag; ok = $true; minutes = [math]::Round($sw.Elapsed.TotalMinutes, 1) }
    } catch {
        $sw.Stop()
        $errText = $_ | Out-String
        Write-Log ("<<< FAIL {0} after {1:n1} min — {2}" -f $tag, $sw.Elapsed.TotalMinutes, $errText.Trim()) "Red"
        if (Test-Path $trackLog) {
            Write-Log ("--- tail {0} ---" -f $trackLog) "DarkYellow"
            Get-Content $trackLog -Tail 40 | ForEach-Object { Write-Log $_ "DarkYellow" }
        }
        $results += [pscustomobject]@{ track = $tag; ok = $false; minutes = [math]::Round($sw.Elapsed.TotalMinutes, 1); error = $errText.Trim() }
        if (-not $ContinueOnError) {
            Write-Log "Stop (pas de -ContinueOnError). Logs: $logDir"
            exit 1
        }
    } finally {
        $ErrorActionPreference = $prevEap
    }
}

Write-Log "=== SUMMARY ==="
$results | ForEach-Object {
    $status = if ($_.ok) { "OK" } else { "FAIL" }
    Write-Log ("{0,-4} {1,-4} {2} min" -f $_.track, $status, $_.minutes)
}
$summaryPath = Join-Path $logDir "summary_$stamp.json"
$results | ConvertTo-Json | Set-Content -Path $summaryPath -Encoding UTF8
Write-Log "Logs: $logDir"
Write-Log "Master: $masterLog"

if ($results | Where-Object { -not $_.ok }) { exit 1 }
Write-Log "All tracks finished OK." "Green"
exit 0
