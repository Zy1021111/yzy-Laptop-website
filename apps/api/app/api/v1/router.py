from fastapi import APIRouter

from app.api.v1.brands import router as brands_router
from app.api.v1.laptops import router as laptops_router

router = APIRouter()
router.include_router(laptops_router)
router.include_router(brands_router)
