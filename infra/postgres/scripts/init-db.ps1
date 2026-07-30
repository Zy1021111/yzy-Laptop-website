$ErrorActionPreference = 'Stop'
Push-Location (Join-Path $PSScriptRoot '..')
try {
    docker compose --env-file .env -f docker-compose.db.yml up -d
    alembic upgrade head
} finally { Pop-Location }
