param(
    [switch]$Force
)

$ErrorActionPreference = "Stop"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$venv = Join-Path $root ".venv"
$python = Join-Path $venv "Scripts\python.exe"

$hostPython = Get-Command python -ErrorAction Stop
$hostVersion = (& $hostPython.Source -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')").Trim()
if ($hostVersion -ne "3.14") {
    throw "Python 3.14 is required, found $hostVersion at $($hostPython.Source)"
}

if ($Force -and (Test-Path -LiteralPath $venv)) {
    throw "Refusing to delete an existing environment. Remove .venv manually, then rerun without -Force."
}
if (-not (Test-Path -LiteralPath $python)) {
    & $hostPython.Source -m venv $venv
}

$venvVersion = (& $python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')").Trim()
if ($venvVersion -ne "3.14") {
    throw "The existing .venv uses Python $venvVersion; recreate it with Python 3.14 before continuing."
}

& $python -m pip install -e "${root}[dev]"
& $python -m pip install -e "${root}\apps\api[dev]"
& $python --version
Write-Output "Python environment ready: $venv"
