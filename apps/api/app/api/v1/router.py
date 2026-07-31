from fastapi import APIRouter

from app.api.v1.brands import router as brands_router
from app.api.v1.compare import router as compare_router
from app.api.v1.crawl import internal_router
from app.api.v1.crawl import router as crawl_router
from app.api.v1.laptops import router as laptops_router

router = APIRouter()
router.include_router(laptops_router)
router.include_router(brands_router)
router.include_router(compare_router)
router.include_router(crawl_router)
router.include_router(internal_router)
