# IADAF v5C: one QLoRA run of Ministral 3 14B from the corrected base
# (q/k permuted for transformers' RoPE), assistant-only loss, no gold.
#
#   .\ml\training\run_train_v5c.ps1                 # build, train, merge, GGUF
#   .\ml\training\run_train_v5c.ps1 -MaxSteps 20    # smoke run
#   .\ml\training\run_train_v5c.ps1 -SkipBuild -AlsoQ5
#
# Needs on the training machine: the CUDA training stack (torch, peft, trl,
# bitsandbytes), ml/datasets/processed/instruct_train_v5.jsonl
# (hf download iadaf/datasets-v5 --repo-type dataset --local-dir ml/datasets)
# and ml/artifacts/base_models/Ministral-3-14B-Instruct-2512-BF16-text-hf
# (export_ministral_text.py --only v5b, which now permutes q/k).
# NVFP4 for TRT-LLM afterwards: see ml/PLAN_AMELIORATION_V5B.md §5.
param(
    [switch]$SkipBuild,
    [switch]$SkipExport,
    [switch]$AlsoQ5,
    [int]$MaxSteps = 0
)

$ErrorActionPreference = "Stop"
$PSNativeCommandUseErrorActionPreference = $false
$Root = Split-Path -Parent $PSScriptRoot          # ml/
Set-Location (Split-Path -Parent $Root)           # repo root: config paths are "ml/..."
$Python = if (Test-Path "$Root\.venv\Scripts\python.exe") { "$Root\.venv\Scripts\python.exe" } else { "python" }

$env:KMP_DUPLICATE_LIB_OK = "TRUE"
$env:OMP_NUM_THREADS = "1"
$env:PYTHONUTF8 = "1"
$env:PYTHONIOENCODING = "utf-8"
if ($MaxSteps -gt 0) { $env:IADAF_MAX_STEPS = "$MaxSteps" }

function Invoke-Step([string]$What, [scriptblock]$Command) {
    & $Command
    if ($LASTEXITCODE -ne 0) { throw "$What a échoué (code $LASTEXITCODE)" }
}

$config = "$Root\configs\model_v5c.yaml"
$data = "$Root\datasets\processed\instruct_train_v5c.jsonl"
$base = "$Root\artifacts\base_models\Ministral-3-14B-Instruct-2512-BF16-text-hf"
$outLora = if ($MaxSteps -gt 0) { "$Root\artifacts\lora_v5c_smoke" } else { "$Root\artifacts\lora_v5c" }

if (-not (Test-Path "$base\config.json")) {
    throw "Base corrigée absente : $base (python ml\artifacts\base_models\export_ministral_text.py --only v5b)"
}
if (Test-Path "$base\iadaf_rope_fix.json") {
    Write-Host "Base : q/k permutés (fix_ministral_rope_layout.py)" -ForegroundColor DarkGray
}
if ((Test-Path "$outLora\adapter_model.safetensors") -and $MaxSteps -eq 0) {
    throw "$outLora existe déjà : renommez-le avant de relancer, il ne sera pas écrasé"
}

if (-not $SkipBuild) {
    Write-Host "Build mix v5C…" -ForegroundColor Cyan
    Invoke-Step "build v5c" { & $Python "$Root\datasets\build_instruct_v5c.py" --out $data }
}
Write-Host "Audit eval/gold…"
& $Python "$Root\datasets\gold_guard.py" $data

Write-Host "Train v5C…" -ForegroundColor Cyan
Invoke-Step "train v5c" {
    & $Python "$Root\training\train_qlora.py" --config $config --data $data --out $outLora --backend transformers
}
if ($SkipExport -or $MaxSteps -gt 0) { Write-Host "Export ignoré." ; return }

$merged = "$Root\artifacts\merged_v5c"
Write-Host "Merge (streaming, exact)…" -ForegroundColor Cyan
Invoke-Step "merge" { & $Python "$Root\serving\merge_lora_streaming.py" --base $base --adapter $outLora --out $merged }

$llama = if ($env:LLAMA_CPP_DIR) { $env:LLAMA_CPP_DIR } else { "C:\llama.cpp" }
$convert = @("$llama\convert_hf_to_gguf.py", "$llama\convert-hf-to-gguf.py") | Where-Object { Test-Path $_ } | Select-Object -First 1
$quant = @("$llama\bin-cuda\llama-quantize.exe", "$llama\bin\llama-quantize.exe", "$llama\llama-quantize.exe") |
    Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not ($convert -and $quant)) {
    Write-Host "llama.cpp introuvable dans $llama : merged conservé ($merged), GGUF à faire à la main." -ForegroundColor DarkYellow
    return
}
$name = "iadaf-ministral3-14b-v5c"
$f16 = "$Root\artifacts\gguf\$name-f16.gguf"
Invoke-Step "convert f16" { & $Python $convert $merged --outfile $f16 --outtype f16 }
Invoke-Step "quantize Q4_K_M" { & $quant $f16 "$Root\artifacts\gguf\$name-Q4_K_M.gguf" Q4_K_M }
if ($AlsoQ5) { Invoke-Step "quantize Q5_K_M" { & $quant $f16 "$Root\artifacts\gguf\$name-Q5_K_M.gguf" Q5_K_M } }
Remove-Item $f16 -Force
# merged_v5c is kept: it is the input of the NVFP4 export for TRT-LLM.
Write-Host "Done v5C → artifacts\gguf\$name-*.gguf ; merged : $merged (export NVFP4 ensuite)." -ForegroundColor Green
