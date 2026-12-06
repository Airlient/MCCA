$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$venvPython = Join-Path $projectRoot ".venv\Scripts\python.exe"

if (-not (Test-Path -LiteralPath $venvPython)) {
    throw "MCCA development environment is missing. Run tools\setup_dev.ps1 first."
}

Push-Location $projectRoot
try {
    & $venvPython tools/validate_schema.py `
        --schema-dir deps/tools `
        --resource-dirs assets/resource `
        --interface-files assets/interface.json
    & $venvPython tools/validate_pipeline_graph.py
    & $venvPython tools/run_offline_tests.py
}
finally {
    Pop-Location
}
