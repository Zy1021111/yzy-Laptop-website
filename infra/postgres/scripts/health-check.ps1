$ErrorActionPreference = 'Stop'
$compose = Join-Path $PSScriptRoot '../docker-compose.db.yml'
docker compose --env-file (Join-Path $PSScriptRoot '../.env') -f $compose exec -T postgres pg_isready
if ($LASTEXITCODE -ne 0) { throw 'PostgreSQL is not ready' }
Write-Output 'PostgreSQL is healthy'
