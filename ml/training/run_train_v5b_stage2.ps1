# Kept for existing commands: stage-2 now runs through run_train_v5b_stage.ps1,
# which writes lora_v5b_stage2 instead of overwriting lora_v5b.
param(
    [switch]$SkipPrefetch,
    [switch]$SkipExport,
    [switch]$AlsoQ5,
    [int]$MaxSteps = 0
)
$ErrorActionPreference = "Stop"
if (-not $SkipPrefetch) {
    Write-Host "Prefetch: base Ministral attendue dans ml\artifacts\base_models (voir run_train_v5.ps1 -Variant B)." -ForegroundColor DarkYellow
}
& "$PSScriptRoot\run_train_v5b_stage.ps1" -Stage stage2 -SkipExport:$SkipExport -AlsoQ5:$AlsoQ5 -MaxSteps $MaxSteps
