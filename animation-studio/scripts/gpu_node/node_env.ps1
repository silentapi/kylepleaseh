# Shared environment for the GPU node scripts (dot-sourced). Everything stays inside the studio folder.
$repo = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent        # repository root, e.g. D:\Development\cord-labs
# render-node folder (Blender, ffmpeg, venv, temp, logs): STUDIO_NODE, else <repo>\node, else the old layout's <repo>\..\node
$node = $env:STUDIO_NODE
if (-not $node) { $node = Join-Path $repo "node"; if (-not (Test-Path $node) -and (Test-Path (Join-Path (Split-Path $repo -Parent) "node\venv"))) { $node = Join-Path (Split-Path $repo -Parent) "node" } }
$root = $repo
$tools = Join-Path $repo "productions\monster-town\tools"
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
