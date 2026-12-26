# GPU render node driver (D-042). Renders episodes on the local GPU, then builds each finished video.
# Everything stays inside the studio folder. Start it detached so it survives the calling shell:
#   Start-Process powershell -WindowStyle Hidden -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File',
#     'D:\Development\studio\animation-studio\scripts\gpu_node\render_all.ps1','ep2_taker','ep4_swapper'
# Progress: D:\Development\studio\node\logs\render_all.log  (one line per step, with times)
param([Parameter(ValueFromRemainingArguments = $true)][string[]]$episodes)
$ErrorActionPreference = "Continue"
$root = Split-Path (Split-Path (Split-Path $PSScriptRoot -Parent) -Parent) -Parent   # ...\studio
$node = Join-Path $root "node"
$tools = Join-Path $root "animation-studio\productions\monster-town\tools"
$logs = Join-Path $node "logs"
New-Item -ItemType Directory -Force (Join-Path $node "tmp"), $logs | Out-Null
$env:TEMP = Join-Path $node "tmp"; $env:TMP = $env:TEMP
$env:STUDIO_DEPS = Join-Path $node "deps"
$env:STUDIO_BLENDER = Join-Path $node "deps\blender-4.5.17-windows-x64\blender.exe"
$env:STUDIO_CYCLES_DEVICE = "OPTIX"
$env:PYTHONUTF8 = "1"
$ff = Get-ChildItem (Join-Path $node "deps") -Directory -Filter "ffmpeg*" | Select-Object -First 1
if ($ff) { $env:PATH = (Join-Path $ff.FullName "bin") + ";" + $env:PATH }
$py = Join-Path $node "venv\Scripts\python.exe"
$log = Join-Path $logs "render_all.log"
function Write-Step($msg) { $line = "{0} {1}" -f (Get-Date -Format "HH:mm:ss"), $msg; Add-Content -Path $log -Value $line -Encoding utf8 }

if (-not $episodes) { $episodes = @("ep2_taker", "ep4_swapper", "ep5_listener", "ep3_looker", "ep1_shadows") }
Write-Step "START $($episodes -join ' ') (pid $PID)"
Set-Location $tools
foreach ($ep in $episodes) {
    $wav = Join-Path $root "animation-studio\productions\monster-town\audio\$ep\read.wav"
    $flac = [IO.Path]::ChangeExtension($wav, ".flac")
    if (-not (Test-Path $wav) -and (Test-Path $flac)) { & ffmpeg -v error -y -i $flac $wav; Write-Step "$ep voice decoded from FLAC" }
    $t0 = Get-Date
    Write-Step "$ep render start"
    & $py rqueue.py $ep *>> (Join-Path $logs "$ep.render.log")
    Write-Step ("$ep render end ({0:N1} min, exit {1})" -f ((Get-Date) - $t0).TotalMinutes, $LASTEXITCODE)
    if (-not (Test-Path $wav)) { Write-Step "$ep edit SKIPPED: no voice track yet (audio\$ep\read.flac or read.wav)"; continue }
    $t1 = Get-Date
    & $py edit.py $ep *>> (Join-Path $logs "$ep.edit.log")
    $ok = $LASTEXITCODE -eq 0
    Write-Step ("$ep edit {0} ({1:N1} min) -> previews\$ep.mp4" -f $(if ($ok) { "READY" } else { "FAILED, see $ep.edit.log" }), ((Get-Date) - $t1).TotalMinutes)
}
Write-Step "ALL DONE"
