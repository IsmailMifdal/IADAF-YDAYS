# Benchmarks the TRT-LLM serving knobs of _wsl_serve_iadaf_nvfp4.sh, one
# server restart per configuration.
#   .\ml\eval\run_trt_tuning_matrix.ps1 [-Configs baseline,fp8kv,...] [-Model /path/in/wsl]
# Results: ml\artifacts\results\current\tuning_<config>_{short,docs}.json
param(
    [string[]]$Configs = @("baseline", "fp8kv", "fp8kv_chunked", "fp8kv_chunked_sa"),
    [string]$Model = "",
    [string]$Distro = "Ubuntu-26.04"
)
$ErrorActionPreference = "Continue"
$Ml = Split-Path -Parent $PSScriptRoot
$Py = Join-Path $Ml ".venv-eval\Scripts\python.exe"
$Out = Join-Path $Ml "artifacts\results\current"
# Windows path -> WSL path (D:\Code\X -> /mnt/d/Code/X), wherever the repo lives.
function ConvertTo-WslPath([string]$p) {
    $drive = $p.Substring(0, 1).ToLower()
    return "/mnt/$drive" + ($p.Substring(2) -replace "\\", "/")
}
$MlWsl = ConvertTo-WslPath $Ml
$Serve = "$MlWsl/serving/_wsl_serve_iadaf_nvfp4.sh"
if (-not $Model) { $Model = "$MlWsl/artifacts/iadaf_ministral3_14b_v5b_nvfp4_awq" }

$matrix = @{
    "baseline"         = "TRTLLM_KV_DTYPE=auto TRTLLM_CHUNKED_PREFILL=0 TRTLLM_SPEC=none"
    "fp8kv"            = "TRTLLM_KV_DTYPE=fp8 TRTLLM_CHUNKED_PREFILL=0 TRTLLM_SPEC=none"
    "fp8kv_chunked"    = "TRTLLM_KV_DTYPE=fp8 TRTLLM_CHUNKED_PREFILL=1 TRTLLM_SPEC=none"
    "fp8kv_chunked_sa" = "TRTLLM_KV_DTYPE=fp8 TRTLLM_CHUNKED_PREFILL=1 TRTLLM_SPEC=sa"
    "fp8kv_chunked8k"  = "TRTLLM_KV_DTYPE=fp8 TRTLLM_CHUNKED_PREFILL=1 TRTLLM_SPEC=none TRTLLM_MAX_NUM_TOKENS=8192"
    "prod"             = "TRTLLM_KV_DTYPE=fp8 TRTLLM_CHUNKED_PREFILL=1 TRTLLM_SPEC=none TRTLLM_MAX_NUM_TOKENS=8192 TRTLLM_KV_FRACTION=0.80"
    "fp8kv_sa"         = "TRTLLM_KV_DTYPE=fp8 TRTLLM_CHUNKED_PREFILL=0 TRTLLM_SPEC=sa"
    # Smaller activation reserve and fewer CUDA graphs: more memory for KV.
    "fp8kv_lean"       = "TRTLLM_KV_DTYPE=fp8 TRTLLM_CHUNKED_PREFILL=0 TRTLLM_SPEC=none TRTLLM_MAX_NUM_TOKENS=8192 TRTLLM_MAX_BATCH=64"
}

foreach ($c in $Configs) {
    if (-not $matrix.ContainsKey($c)) { Write-Host "unknown config $c"; continue }
    Write-Host "=== $c : $($matrix[$c])"
    $envs = "TRTLLM_MAX_BATCH=256 TRTLLM_MODEL=$Model $($matrix[$c])"
    $log = wsl -d $Distro -- bash -c "$envs bash $Serve 2>&1 | tail -3"
    $log | ForEach-Object { Write-Host "  $_" }
    if (-not ($log -match "IADAF_NVFP4_READY")) { Write-Host "  server failed, skipping $c"; continue }

    & $Py (Join-Path $PSScriptRoot "bench_throughput.py") --base-url http://127.0.0.1:8000/v1 `
        --engine "trtllm-$c" --profile short --levels "1,4,16,64,128" `
        --out (Join-Path $Out "tuning_${c}_short.json")
    & $Py (Join-Path $PSScriptRoot "bench_throughput.py") --base-url http://127.0.0.1:8000/v1 `
        --engine "trtllm-$c" --profile docs --unique --levels "1,2,4,8,16,32" `
        --out (Join-Path $Out "tuning_${c}_docs.json")
    wsl -d $Distro -- bash -c "grep -iE 'max tokens in KV|Estimated max memory|kv size per tok' /tmp/trtllm-serve-iadaf-nvfp4.log | tail -2 | cut -c1-200"
}
