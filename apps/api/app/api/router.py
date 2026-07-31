from fastapi import APIRouter, Depends

from app.api.v1.dependencies import get_settings
from app.core.config import Settings

router = APIRouter()


@router.get("/health", tags=["health"])
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready", tags=["health"])
async def ready(settings: Settings = Depends(get_settings)) -> dict[str, str]:
    if settings.database_url:
        import asyncpg

        conn = await asyncpg.connect(
            settings.database_url.replace("postgresql+asyncpg://", "postgresql://", 1)
        )
        await conn.close()
    if settings.redis_url:
        from redis.asyncio import from_url

        client = from_url(settings.redis_url)
        try:
            await client.ping()
        finally:
            await client.aclose()
    return {"status": "ready"}
