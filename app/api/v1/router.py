from fastapi import APIRouter

from app.api.repository_routes import router as repository_router

# Base v1 router which aggregates all endpoints for the API version 1.0
api_router = APIRouter()


@api_router.get("/health", tags=["Health"])
async def health_check():
    """
    Checks the status and health of the backend API.
    Can be expanded to verify database connectivity.
    """
    return {
        "status": "healthy",
        "service": "GitHub Metadata API",
        "version": "1.0.0"
    }


# Include the repositories routes sub-router under the versioned v1 namespace
api_router.include_router(repository_router)
