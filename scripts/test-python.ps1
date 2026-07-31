$ErrorActionPreference = "Stop"
$root = Resolve-Path (Join-Path $PSScriptRoot "..")
$python = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $python)) {
    python -m venv (Join-Path $root ".venv")
    & $python -m pip install -e "${root}[dev]"
    & $python -m pip install -e "${root}\apps\api[dev]"
}
& $python -m pytest -q --basetemp (Join-Path $root ".pytest-tmp") -p no:cacheprovider
