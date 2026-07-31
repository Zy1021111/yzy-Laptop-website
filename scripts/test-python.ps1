$ErrorActionPreference = "Stop"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$python = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $python)) {
    & (Join-Path $PSScriptRoot "setup-python.ps1")
}

Push-Location $root
try {
    & $python -m ruff check crawler tests
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & $python -m mypy crawler
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & $python -m pytest tests/unit tests/adapter_contract -q --basetemp (Join-Path $root ".pytest-tmp") -p no:cacheprovider
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & $python -m pytest apps/api/tests -q --basetemp (Join-Path $root ".pytest-tmp-api") -p no:cacheprovider
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
finally {
    Pop-Location
}
