$ErrorActionPreference = "Stop"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path

& (Join-Path $PSScriptRoot "test-web.ps1")
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& (Join-Path $PSScriptRoot "test-python.ps1")
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Write-Output "All validation layers passed."
