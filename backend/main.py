"""
FastAPI entrypoint for the EstateFinder Real Estate Listing Platform.

Security Notice:
This backend currently exposes property management routes without authentication
for local learning and portfolio development. Do not deploy to production without
adding user authentication and authorization controls.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pymongo.errors import PyMongoError

from config import get_settings
from database import DatabaseUnavailableError, db_manager
from models import HealthResponse
from routes.admin import router as admin_router
from routes.auth import router as auth_router
from routes.enquiries import router as enquiries_router
from routes.geocode import router as geocode_router
from routes.properties import router as properties_router
from routes.uploads import UPLOADS_DIR, router as uploads_router
from routes.wishlist import router as wishlist_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Verify MongoDB connectivity on startup and close client cleanly on shutdown."""
    is_connected, message = db_manager.verify_connection()
    if is_connected:
        logger.info("Startup check: %s", message)
    else:
        logger.warning("Startup check: %s", message)
    yield
    db_manager.close()


def create_app() -> FastAPI:
    """Construct and configure the FastAPI application."""
    settings = get_settings()

    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "REST API for EstateFinder Real Estate Listing Platform. "
            "Note: Authentication and authorization are required before production deployment."
        ),
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization"],
    )

    @application.exception_handler(DatabaseUnavailableError)
    async def database_unavailable_handler(_request: Request, exc: DatabaseUnavailableError):
        """Handle missing or unconfigured database connections cleanly."""
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"detail": str(exc)},
        )

    @application.exception_handler(PyMongoError)
    async def pymongo_error_handler(_request: Request, exc: PyMongoError):
        """Handle unexpected PyMongo runtime errors without leaking credentials."""
        logger.error("Unhandled MongoDB error: %s", type(exc).__name__)
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "detail": "Database service is currently unavailable. Please verify MongoDB connectivity."
            },
        )

    @application.get("/", tags=["Root"])
    def read_root():
        """API welcome endpoint."""
        return {
            "name": settings.app_name,
            "version": settings.app_version,
            "message": "Welcome to the EstateFinder Real Estate API. Visit /docs for Swagger UI.",
        }

    @application.get("/api/health", response_model=HealthResponse, tags=["Health"])
    def health_check():
        """Check backend availability and MongoDB connection health."""
        is_connected, message = db_manager.verify_connection()
        payload = HealthResponse(
            status="ok" if is_connected else "degraded",
            database="connected" if is_connected else "disconnected",
            message=message,
        )
        http_status = status.HTTP_200_OK if is_connected else status.HTTP_503_SERVICE_UNAVAILABLE
        return JSONResponse(status_code=http_status, content=payload.model_dump(mode="json"))

    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    application.mount("/uploads", StaticFiles(directory=str(UPLOADS_DIR)), name="uploads")

    application.include_router(auth_router)
    application.include_router(properties_router)
    application.include_router(wishlist_router)
    application.include_router(enquiries_router)
    application.include_router(uploads_router)
    application.include_router(admin_router)
    application.include_router(geocode_router)
    return application


app = create_app()
