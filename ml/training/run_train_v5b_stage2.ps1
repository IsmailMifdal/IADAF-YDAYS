# Continual SFT v5b stage-2 (KO docs / carte-grise / AR) + export GGUF Q4 (+ Q5 optionnel)
param(
    [switch]$SkipPrefetch,
    [switch]$SkipExport,
    [switch]$AlsoQ5,
    [int]$MaxSteps = 0
)

$ErrorActionPreference = "Continue"
$PSNativeCommandUseErrorActionPreference = $false
$Root = Split-Path -Parent $PSScriptRoot
$Python = if (Test-Path "$Root\.venv\Scripts\python.exe") {
    "$Root\.venv\Scripts\python.exe"
} else { "python" }

$env:KMP_DUPLICATE_LIB_OK = "TRUE"
$env:OMP_NUM_THREADS = "1"
$env:PYTHONUTF8 = "1"
$env:PYTHONIOENCODING = "utf-8"
if ($MaxSteps -gt 0) { $env:IADAF_MAX_STEPS = "$MaxSteps" }

Write-Host "== v5b stage-2 quality ==" -ForegroundColor Cyan

$baseText = "$Root\artifacts\base_models\Ministral-3-14B-Instruct-2512-BF16-text"
$baseRaw = "$Root\artifacts\base_models\Ministral-3-14B-Instruct-2512-BF16"
if (-not $SkipPrefetch) {
    if (-not (Test-Path "$baseText\config.json")) {
        if (-not (Test-Path "$baseRaw\config.json")) {
            Write-Host "Prefetch Ministral 14B BF16…" -ForegroundColor Yellow
            & $Python "$Root\artifacts\base_models\prefetch_bases.py" --only v5b
            if ($LASTEXITCODE -ne 0) { throw "prefetch v5b failed" }
        }
        Write-Host "Export text-only Ministral…" -ForegroundColor Yellow
        & $Python "$Root\artifacts\base_models\export_ministral_text.py" --only v5b
        if ($LASTEXITCODE -ne 0) { throw "export_ministral_text failed" }
    }
}

Write-Host "Build stage-2 mix…"
& $Python "$Root\datasets\build_instruct_stage2_v5b.py"
if ($LASTEXITCODE -ne 0) { throw "build stage2 failed" }

$outLora = "$Root\artifacts\lora_v5b"
# Backup previous adapter
$bak = "$Root\artifacts\lora_v5b_pre_stage2"
if ((Test-Path "$outLora\adapter_model.safetensors") -and -not (Test-Path $bak)) {
    Copy-Item $outLora $bak -Recurse -Force
    Write-Host "Backup LoRA → $bak"
}

Write-Host "Train stage-2…"
& $Python "$Root\training\train_qlora.py" `
    --config "$Root\configs\model_v5b_stage2.yaml" `
    --data "$Root\datasets\processed\instruct_train_v5b_stage2.jsonl" `
    --out $outLora `
    --backend transformers
if ($LASTEXITCODE -ne 0) { throw "train stage2 failed" }

if (-not $SkipExport) {
    Write-Host "Export GGUF Q4_K_M…"
    & $Python "$Root\training\export_gguf.py" `
        --config "$Root\configs\model_v5b_stage2.yaml" `
        --adapter $outLora `
        --merged "$Root\artifacts\merged_v5b" `
        --gguf-dir "$Root\artifacts\gguf"
    if ($LASTEXITCODE -ne 0) { throw "export_gguf failed" }

    # Actual convert+quantize if llama.cpp present
    $convert = @(
        "C:\llama.cpp\convert_hf_to_gguf.py",
        "C:\llama.cpp\convert-hf-to-gguf.py"
    ) | Where-Object { Test-Path $_ } | Select-Object -First 1
    $quant = @(
        "C:\llama.cpp\bin-cuda\llama-quantize.exe",
        "C:\llama.cpp\bin\llama-quantize.exe"
    ) | Where-Object { Test-Path $_ } | Select-Object -First 1
    $merged = "$Root\artifacts\merged_v5b"
    if ($convert -and $quant -and (Test-Path $merged)) {
        $f16 = "$Root\artifacts\gguf\iadaf-ministral3-14b-v5b-Q4_K_M-f16.gguf"
        $q4 = "$Root\artifacts\gguf\iadaf-ministral3-14b-v5b-Q4_K_M.gguf"
        & $Python $convert $merged --outfile $f16 --outtype f16
        & $quant $f16 $q4 Q4_K_M
        if ($AlsoQ5) {
            $q5 = "$Root\artifacts\gguf\iadaf-ministral3-14b-v5b-Q5_K_M.gguf"
            & $quant $f16 $q5 Q5_K_M
            Write-Host "Q5 → $q5"
        }
        Remove-Item $f16 -Force -ErrorAction SilentlyContinue
        Remove-Item $merged -Recurse -Force -ErrorAction SilentlyContinue
    } else {
        Write-Host "Merged/convert auto skip — lance convert manuellement si besoin" -ForegroundColor DarkYellow
    }
}

Write-Host "Done stage-2. Serve + eval docs/multilang/quality." -ForegroundColor Green
