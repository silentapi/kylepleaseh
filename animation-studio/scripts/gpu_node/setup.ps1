# One-time setup of a Windows GPU render node (D-042). Idempotent: re-running skips what is already there.
# Everything goes under <studio>\node (deps, venv, tmp, logs). Needs: Python 3.11+, git, an NVIDIA GPU with a current driver.
$ErrorActionPreference = "Stop"
$repo = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent        # repository root
$node = $env:STUDIO_NODE; if (-not $node) { $node = Join-Path $repo "node" }; $deps = Join-Path $node "deps"
New-Item -ItemType Directory -Force $deps, (Join-Path $node "tmp"), (Join-Path $node "pipcache"), (Join-Path $node "logs") | Out-Null
$env:TEMP = Join-Path $node "tmp"; $env:TMP = $env:TEMP; $env:PIP_CACHE_DIR = Join-Path $node "pipcache"
$tar = "$env:SystemRoot\System32\tar.exe"   # Windows tar unpacks .zip; Git-for-Windows tar does not

nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv

$bl = Join-Path $deps "blender-4.5.17-windows-x64\blender.exe"
if (-not (Test-Path $bl)) {
    "== Blender 4.5.17 (free, blender.org)"
    $zip = Join-Path $deps "blender-4.5.17-windows-x64.zip"
    curl.exe -sSL -o $zip https://download.blender.org/release/Blender4.5/blender-4.5.17-windows-x64.zip
    Push-Location $deps; & $tar -xf $zip; Pop-Location
}
& $bl --factory-startup -b --version | Select-Object -First 1

if (-not (Get-ChildItem $deps -Directory -Filter "ffmpeg*" -ErrorAction SilentlyContinue)) {
    "== ffmpeg (free, BtbN GPL build: includes libass for captions)"
    $zip = Join-Path $deps "ffmpeg-win64-gpl.zip"
    curl.exe -sSL -o $zip https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip
    Push-Location $deps; & $tar -xf $zip; Pop-Location
}
$ff = Get-ChildItem $deps -Directory -Filter "ffmpeg*" | Select-Object -First 1
& (Join-Path $ff.FullName "bin\ffmpeg.exe") -version | Select-Object -First 1

$py = Join-Path $node "venv\Scripts\python.exe"
if (-not (Test-Path $py)) { "== Python environment"; python -m venv (Join-Path $node "venv") }
& $py -m pip install -q --disable-pip-version-check -e $repo
& $py -c "import studio.rendering.worker, studio.lock; print('studio imports ok')"
"== setup done. Test: scripts\gpu_node\render_all.ps1 (see docs\GPU_NODE.md)"
