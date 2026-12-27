# GPU smoke test for the render node: renders one EP2 still on the RTX 3080 and reports the device and the time.
#   powershell -NoProfile -ExecutionPolicy Bypass -File D:\Development\cord-labs\scripts\gpu_node\gpu_test.ps1
# Pass: the output shows "[gpu_setup] OPTIX NVIDIA GeForce RTX 3080 use=True" and "ok 1/1 frames" in well under a minute.
# The still lands in productions\monster-town\previews\ep2_taker\gputest\s01\. Needs setup.ps1 to have run.
$ErrorActionPreference = "Continue"
. (Join-Path $PSScriptRoot "node_env.ps1")
Write-Step "GPU TEST start"
nvidia-smi --query-gpu=name,driver_version,memory.used,memory.total --format=csv,noheader
Set-Location $tools
$t = Get-Date
& $py kit.py ep2_taker still s01 --w=720 --spp=64 --at=0.5 --sub=gputest 2>&1 | Select-String -Pattern "gpu_setup|ok |error|Error" | Select-Object -First 8
$sec = ((Get-Date) - $t).TotalSeconds
Write-Step ("GPU TEST end ({0:N1} s, includes Blender start-up)" -f $sec)
"Total: {0:N1} s. On the old cloud CPU the same still took about 60 s." -f $sec
