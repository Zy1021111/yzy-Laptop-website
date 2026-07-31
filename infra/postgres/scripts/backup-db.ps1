param([string]$OutputDirectory = './backups')
$ErrorActionPreference = 'Stop'
New-Item -ItemType Directory -Force -Path $OutputDirectory | Out-Null
$timestamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$file = Join-Path $OutputDirectory "laptop-$timestamp.dump"
docker compose --env-file .env -f (Join-Path $PSScriptRoot '../docker-compose.db.yml') exec -T postgres pg_dump -Fc -U $env:POSTGRES_USER -d $env:POSTGRES_DB | Set-Content -Encoding Byte -Path $file
Write-Output $file
