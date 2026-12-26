# Builds each episode's finished video once render_all.ps1 has logged "<ep> render end" (D-043). One edit at a time.
param([Parameter(ValueFromRemainingArguments = $true)][string[]]$episodes)
$ErrorActionPreference = "Continue"
. (Join-Path $PSScriptRoot "node_env.ps1")
Write-Step "START edits $($episodes -join ' ') (pid $PID)"
Set-Location $tools
foreach ($ep in $episodes) {
    while (-not (Select-String -Path $log -Pattern "$ep render end" -SimpleMatch -Quiet)) { Start-Sleep -Seconds 20 }
    $wav = Join-Path $root "animation-studio\productions\monster-town\audio\$ep\read.wav"
    if (-not (Test-Path $wav)) { Write-Step "$ep edit SKIPPED: no voice track (audio\$ep\read.flac or read.wav)"; continue }
    $t1 = Get-Date
    Write-Step "$ep edit start"
    & $py edit.py $ep *>> (Join-Path $logs "$ep.edit.log")
    $ok = $LASTEXITCODE -eq 0
    Write-Step ("$ep edit {0} ({1:N1} min) -> previews\$ep.mp4" -f $(if ($ok) { "READY" } else { "FAILED, see $ep.edit.log" }), ((Get-Date) - $t1).TotalMinutes)
}
Write-Step "EDITS ALL DONE"
