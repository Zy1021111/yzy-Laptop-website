param([Parameter(Mandatory=$true)][string]$DumpFile)
$ErrorActionPreference = 'Stop'
if (-not (Test-Path -LiteralPath $DumpFile -PathType Leaf)) { throw "Dump file not found: $DumpFile" }
Get-Content -Encoding Byte -LiteralPath $DumpFile | docker compose --env-file .env -f (Join-Path $PSScriptRoot '../docker-compose.db.yml') exec -T postgres pg_restore -U $env:POSTGRES_USER -d $env:POSTGRES_DB --clean --if-exists
