from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import router as root_router
from app.api.v1.router import router as v1_router
from app.core.config import Settings
from app.core.error_handlers import register_error_handlers
from app.core.middleware import request_id_middleware


def create_app(settings: Settings | None = None) -> FastAPI:
    resolved_settings = settings or Settings()
    docs_url = "/docs" if resolved_settings.openapi_enabled else None
    redoc_url = "/redoc" if resolved_settings.openapi_enabled else None
    openapi_url = (
        f"{resolved_settings.api_v1_prefix}/openapi.json"
        if resolved_settings.openapi_enabled
        else None
    )
    application = FastAPI(
        title="Laptop Platform API",
        version="0.1.0",
        docs_url=docs_url,
        redoc_url=redoc_url,
        openapi_url=openapi_url,
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=resolved_settings.web_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.middleware("http")(request_id_middleware)
    register_error_handlers(application)
    application.include_router(root_router)
    application.include_router(v1_router, prefix=resolved_settings.api_v1_prefix)
    return application


app = create_app()
