# GPU render node driver (D-042, D-043). Renders episodes back to back on the local GPU; a separate process
# (edit_all.ps1, started here) builds each finished video as soon as its frames are done, so the GPU never waits.
# Everything stays inside the studio folder. Start it detached so it survives the calling shell:
#   Start-Process powershell -WindowStyle Hidden -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File',
#     'D:\Development\studio\animation-studio\scripts\gpu_node\render_all.ps1','ep2_taker','ep4_swapper'
# Options (environment): NODE_PROCS = parallel render processes (default 3), NODE_NO_EDIT = 1 to skip the edits.
# Progress: D:\Development\studio\node\logs\render_all.log  (one line per step, with times)
param([Parameter(ValueFromRemainingArguments = $true)][string[]]$episodes)
$ErrorActionPreference = "Continue"
. (Join-Path $PSScriptRoot "node_env.ps1")
if (-not $episodes) { $episodes = @("ep2_taker", "ep4_swapper", "ep5_listener", "ep3_looker", "ep1_shadows") }
$procs = if ($env:NODE_PROCS) { $env:NODE_PROCS } else { "3" }
if (Test-Path $log) { Move-Item $log (Join-Path $logs ("render_all_{0}.log" -f (Get-Date -Format "yyyyMMdd_HHmmss"))) }  # fresh log per run
Write-Step "START render $($episodes -join ' ') with $procs processes (pid $PID)"
foreach ($ep in $episodes) {   # voice tracks first, so every edit has them
    $wav = Join-Path $root "animation-studio\productions\monster-town\audio\$ep\read.wav"
    $flac = [IO.Path]::ChangeExtension($wav, ".flac")
    if (-not (Test-Path $wav) -and (Test-Path $flac)) { & ffmpeg -v error -y -i $flac $wav; Write-Step "$ep voice decoded from FLAC" }
}
if (-not $env:NODE_NO_EDIT) {
    Start-Process powershell -WindowStyle Hidden -ArgumentList (@('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', (Join-Path $PSScriptRoot "edit_all.ps1")) + $episodes)
}
Set-Location $tools
foreach ($ep in $episodes) {
    $t0 = Get-Date
    Write-Step "$ep render start"
    & $py rqueue.py $ep "--procs=$procs" *>> (Join-Path $logs "$ep.render.log")
    Write-Step ("$ep render end ({0:N1} min, exit {1})" -f ((Get-Date) - $t0).TotalMinutes, $LASTEXITCODE)
}
Write-Step "RENDER ALL DONE"
