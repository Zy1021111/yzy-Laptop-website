from functools import lru_cache

from app.core.config import Settings
from app.mocks.repositories import MockCatalogRepository
from app.repositories.postgres import PostgresCatalogRepository
from app.repositories.protocols import CatalogRepository


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


def get_catalog_repository() -> CatalogRepository:
    settings = get_settings()
    if settings.database_url:
        return PostgresCatalogRepository(settings.database_url)
    return MockCatalogRepository()
