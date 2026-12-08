# Continual SFT v5b, one stage at a time, each into its own adapter and GGUF:
#
#   lora_v5b  --stage2-->  lora_v5b_stage2  --stage3-->  lora_v5b_stage3  --stage3b-->  lora_v5b_stage3b
#
#   .\ml\training\run_train_v5b_stage.ps1 -Stage stage2
#   .\ml\training\run_train_v5b_stage.ps1 -Stage stage3
#   .\ml\training\run_train_v5b_stage.ps1 -Stage stage3b -AlsoQ5
#
# A stage never overwrites its input: every evaluated GGUF can be traced back
# to one adapter and one dataset (meta.json next to the dataset).
# llama.cpp: $env:LLAMA_CPP_DIR (default C:\llama.cpp).
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet("stage2", "stage3", "stage3b")]
    [string]$Stage,
    [switch]$SkipExport,
    [switch]$AlsoQ5,
    [int]$MaxSteps = 0
)

$ErrorActionPreference = "Stop"
# Native exit codes are checked by Invoke-Step, not turned into exceptions.
$PSNativeCommandUseErrorActionPreference = $false
$Root = Split-Path -Parent $PSScriptRoot          # ml/
Set-Location (Split-Path -Parent $Root)           # repo root: config paths are "ml/..."
$Python = if (Test-Path "$Root\.venv\Scripts\python.exe") {
    "$Root\.venv\Scripts\python.exe"
} else { "python" }

$env:KMP_DUPLICATE_LIB_OK = "TRUE"
$env:OMP_NUM_THREADS = "1"
$env:PYTHONUTF8 = "1"
$env:PYTHONIOENCODING = "utf-8"
if ($MaxSteps -gt 0) { $env:IADAF_MAX_STEPS = "$MaxSteps" }

function Invoke-Step([string]$What, [scriptblock]$Command) {
    & $Command
    if ($LASTEXITCODE -ne 0) { throw "$What a échoué (code $LASTEXITCODE)" }
}

$stages = @{
    stage2  = @{ Input = "lora_v5b"; Build = @("$Root\datasets\build_instruct_stage2_v5b.py") }
    stage3  = @{ Input = "lora_v5b_stage2"; Build = @(
            "$Root\datasets\build_instruct_stage3_v5b.py",
            "--curated", "quality_stage3_v5b.jsonl", "--version", "v5b_stage3",
            "--out", "$Root\datasets\processed\instruct_train_v5b_stage3.jsonl") }
    stage3b = @{ Input = "lora_v5b_stage3"; Build = @(
            "$Root\datasets\build_instruct_stage3_v5b.py",
            "--curated", "quality_stage3b_v5b.jsonl", "--version", "v5b_stage3b",
            "--out", "$Root\datasets\processed\instruct_train_v5b_stage3b.jsonl") }
}
$s = $stages[$Stage]
$config = "$Root\configs\model_v5b_$Stage.yaml"
$data = "$Root\datasets\processed\instruct_train_v5b_$Stage.jsonl"
$inLora = "$Root\artifacts\$($s.Input)"
$outLora = "$Root\artifacts\lora_v5b_$Stage"

Write-Host "== v5b $Stage : $($s.Input) -> lora_v5b_$Stage ==" -ForegroundColor Cyan
if (-not (Test-Path "$inLora\adapter_model.safetensors")) {
    throw "Adapter d'entrée absent : $inLora (lancer l'étape précédente d'abord)"
}
if ((Test-Path "$outLora\adapter_model.safetensors")) {
    throw "$outLora existe déjà : renommez-le avant de relancer, il ne sera pas écrasé"
}

Write-Host "Build mix $Stage…"
Invoke-Step "build $Stage" { & $Python @($s.Build) }

Write-Host "Audit eval/gold…"
# Informative: train_qlora.py drops any leaking example anyway.
& $Python "$Root\datasets\gold_guard.py" $data

Write-Host "Train $Stage…"
Invoke-Step "train $Stage" {
    & $Python "$Root\training\train_qlora.py" --config $config --data $data --out $outLora --backend transformers
}

if ($SkipExport) { Write-Host "Export ignoré (-SkipExport)." ; return }

$merged = "$Root\artifacts\merged_v5b_$Stage"
Write-Host "Merge…"
Invoke-Step "export_gguf (merge)" {
    & $Python "$Root\training\export_gguf.py" --config $config --adapter $outLora --merged $merged --gguf-dir "$Root\artifacts\gguf"
}

$llama = if ($env:LLAMA_CPP_DIR) { $env:LLAMA_CPP_DIR } else { "C:\llama.cpp" }
$convert = @("$llama\convert_hf_to_gguf.py", "$llama\convert-hf-to-gguf.py") |
    Where-Object { Test-Path $_ } | Select-Object -First 1
$quant = @("$llama\bin-cuda\llama-quantize.exe", "$llama\bin\llama-quantize.exe", "$llama\llama-quantize.exe") |
    Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not ($convert -and $quant -and (Test-Path $merged))) {
    Write-Host "llama.cpp introuvable dans $llama : merged conservé ($merged), conversion GGUF à faire à la main." -ForegroundColor DarkYellow
    return
}

$name = "iadaf-ministral3-14b-v5b-$Stage"
$f16 = "$Root\artifacts\gguf\$name-f16.gguf"
Invoke-Step "convert f16" { & $Python $convert $merged --outfile $f16 --outtype f16 }
Invoke-Step "quantize Q4_K_M" { & $quant $f16 "$Root\artifacts\gguf\$name-Q4_K_M.gguf" Q4_K_M }
if ($AlsoQ5) {
    Invoke-Step "quantize Q5_K_M" { & $quant $f16 "$Root\artifacts\gguf\$name-Q5_K_M.gguf" Q5_K_M }
}
# Intermediates removed only once every conversion succeeded.
Remove-Item $f16 -Force
Remove-Item $merged -Recurse -Force
Write-Host "Done $Stage → artifacts\gguf\$name-*.gguf. Eval sur un jeu tenu à l'écart du train." -ForegroundColor Green
