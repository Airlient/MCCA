$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$venvPython = Join-Path $projectRoot ".venv\Scripts\python.exe"

if (-not (Test-Path -LiteralPath $venvPython)) {
    python -m venv (Join-Path $projectRoot ".venv")
}

& $venvPython -m pip install --upgrade pip
& $venvPython -m pip install `
    -r (Join-Path $projectRoot "agent\requirements.txt") `
    -r (Join-Path $projectRoot "tools\requirements.txt")

Write-Output "MCCA development environment is ready: $venvPython"
