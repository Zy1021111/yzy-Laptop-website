from app.mocks.repositories import MockCatalogRepository
from app.repositories.protocols import CatalogRepository


def get_catalog_repository() -> CatalogRepository:
    return MockCatalogRepository()
