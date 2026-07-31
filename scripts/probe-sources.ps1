$ErrorActionPreference = "Stop"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$python = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $python)) { $python = "python" }
$env:PYTHONPATH = $root
& $python -m crawler.cli probe --source all --max-products 10 --max-details 3 --output (Join-Path $root "artifacts\probe.jsonl")
