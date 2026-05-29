from contextlib import asynccontextmanager
import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.exception_handlers import register_exception_handlers
from app.core.logging import logger, setup_logging
from app.db.database import engine, init_db

# Initialize structured logging on application load
setup_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    FastAPI lifespan manager to handle startup and shutdown events.
    Validates configurations, initializes shared HTTPX client, creates database tables, 
    and disposes of resources on shutdown.
    """
    logger.info(f"Starting up {settings.APP_NAME} in {settings.ENVIRONMENT} mode...")

    # 1. Initialize shared HTTPX AsyncClient for connection pooling
    logger.info("Initializing shared HTTPX AsyncClient connection pool...")
    app.state.http_client = httpx.AsyncClient(
        timeout=settings.REQUEST_TIMEOUT,
        follow_redirects=True
    )

    # 2. Validate application configuration parameters
    try:
        if not settings.GITHUB_API_BASE_URL.startswith(("http://", "https://")):
            raise ValueError(
                f"Invalid GITHUB_API_BASE_URL '{settings.GITHUB_API_BASE_URL}'. "
                f"Must start with http:// or https://"
            )
        if settings.REQUEST_TIMEOUT <= 0:
            raise ValueError(f"REQUEST_TIMEOUT '{settings.REQUEST_TIMEOUT}' must be a positive number.")
        logger.info("Configuration parameters validated successfully.")
    except Exception as e:
        logger.critical(f"Startup blocked due to configuration error: {e}")
        # Close HTTP client if initialized
        await app.state.http_client.aclose()
        raise e

    # 3. Initialize database schema/tables
    try:
        logger.info("Initializing database tables...")
        await init_db()
        logger.info("Database tables initialized successfully.")
    except Exception as e:
        logger.critical(f"Startup blocked due to database initialization failure: {e}")
        await app.state.http_client.aclose()
        raise e

    yield

    # 4. Shutdown logic
    logger.info("Closing shared HTTPX AsyncClient session...")
    await app.state.http_client.aclose()
    logger.info("Shutting down database engine...")
    await engine.dispose()
    logger.info("Application shutdown complete.")


# Initialize FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    lifespan=lifespan,
)

# Register custom global exception handlers
register_exception_handlers(app)

# CORS middleware configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[str(origin) for origin in settings.BACKEND_CORS_ORIGINS],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register v1 router
app.include_router(api_router, prefix=settings.API_V1_STR)


@app.get("/", tags=["Root"])
async def root():
    """
    Landing endpoint describing the service links.
    """
    return {
        "message": f"Welcome to {settings.APP_NAME}",
        "docs_url": "/docs",
        "health_url": f"{settings.API_V1_STR}/health",
    }
