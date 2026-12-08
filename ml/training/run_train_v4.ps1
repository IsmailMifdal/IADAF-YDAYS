# IADAF v4 — QLoRA on instruct_train_v4.jsonl
param(
    [string]$Config = "",
    [switch]$SkipExport,
    [switch]$SkipBuild,
    [switch]$CuratedOnly,
    [double]$Scale = 1.0,
    [int]$MaxSteps = 0,
    [double]$MinHitAt3 = 0.80,
    [switch]$AllowLowHit
)

# Continue : les warnings torch/HF sur stderr ne doivent PAS tuer le script (PS 5.1/7).
# Les vrais échecs sont détectés via $LASTEXITCODE.
$ErrorActionPreference = "Continue"
$PSNativeCommandUseErrorActionPreference = $false
$Root = Split-Path -Parent $PSScriptRoot

function Select-TrainPython {
    $candidates = @()
    if ($env:IADAF_PYTHON) { $candidates += $env:IADAF_PYTHON }
    if (Test-Path "$Root\.venv\Scripts\python.exe") {
        $candidates += "$Root\.venv\Scripts\python.exe"
    }
    $candidates += "python"
    foreach ($c in $candidates) {
        & $c -c "import torch; assert torch.cuda.is_available()" 2>$null | Out-Null
        if ($LASTEXITCODE -eq 0) { return $c }
    }
    foreach ($c in $candidates) {
        if ($c -eq "python") { return $c }
        if (Test-Path $c) { return $c }
    }
    return "python"
}

function Invoke-TrainPython {
    param([Parameter(Mandatory = $true)][string[]]$PyArgs)
    # Stream stdout+stderr ; warnings stderr ≠ fatal ; échec = exit code uniquement.
    & $script:Python @PyArgs 2>&1 | ForEach-Object {
        if ($_ -is [System.Management.Automation.ErrorRecord]) {
            Write-Host $_.ToString() -ForegroundColor DarkYellow
        } else {
            Write-Host $_
        }
    }
    return $LASTEXITCODE
}

$Python = Select-TrainPython

$env:KMP_DUPLICATE_LIB_OK = "TRUE"
$env:OMP_NUM_THREADS = "1"
$env:PYTHONUTF8 = "1"
$env:PYTHONIOENCODING = "utf-8"

if (-not $Config) { $Config = "$Root\configs\model_v4.yaml" }

Write-Host "== IADAF ML train chat v4 ==" -ForegroundColor Cyan
Write-Host "Config: $Config"
Write-Host "Python: $Python"
$code = Invoke-TrainPython -PyArgs @("-c", "import torch; print('CUDA:', torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else '')")
if ($code -ne 0) {
    throw "Python sans torch CUDA. Active conda base ou mets IADAF_PYTHON vers un interpréteur GPU."
}

$data = "$Root\datasets\processed\instruct_train_v4.jsonl"
if (-not $SkipBuild) {
    Write-Host "Building SFT v4 mix…"
    $buildArgs = @(
        "$Root\datasets\build_instruct_v4.py",
        "--out", $data,
        "--scale", "$Scale"
    )
    if ($CuratedOnly) { $buildArgs += "--curated-only" }
    $code = Invoke-TrainPython -PyArgs $buildArgs
    if ($code -ne 0) { throw "build_instruct_v4.py failed" }
}

if (-not (Test-Path $data)) {
    throw "Dataset manquant: $data — lancez download_v4.py puis build_instruct_v4.py"
}

Write-Host "Go/no-go Hit@3 RAG (seuil $MinHitAt3)…" -ForegroundColor Yellow
$code = Invoke-TrainPython -PyArgs @("$Root\eval\run_rag_hit.py", "--threshold", "$MinHitAt3")
if ($code -ne 0 -and -not $AllowLowHit) {
    throw "Hit@3 under $MinHitAt3 — improve RAG before train (or pass -AllowLowHit)."
}

Write-Host "Arrête llama-server / TRT-LLM avant le train (libère la VRAM)." -ForegroundColor Yellow

$outLora = "$Root\artifacts\lora_v4"
$outMerged = "$Root\artifacts\merged_v4"

$trainArgs = @(
    "$Root\training\train_qlora.py",
    "--config", $Config,
    "--data", $data,
    "--out", $outLora
)
if ($MaxSteps -gt 0) {
    $env:IADAF_MAX_STEPS = "$MaxSteps"
}

$code = Invoke-TrainPython -PyArgs $trainArgs
if ($code -ne 0) {
    throw "train_qlora.py a échoué (code $code)."
}

if ($SkipExport) {
    Write-Host "Skip export (--SkipExport)." -ForegroundColor Yellow
    exit 0
}

$code = Invoke-TrainPython -PyArgs @(
    "$Root\training\export_gguf.py",
    "--config", $Config,
    "--adapter", $outLora,
    "--merged", $outMerged,
    "--gguf-dir", "$Root\artifacts\gguf"
)
if ($code -ne 0) {
    throw "export_gguf.py a échoué (code $code)"
}

Write-Host "Done. Artefacts: $outLora + GGUF v4" -ForegroundColor Green
