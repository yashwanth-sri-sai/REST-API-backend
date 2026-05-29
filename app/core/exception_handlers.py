from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.exceptions import (
    DuplicateRepositoryError,
    ExternalAPIError,
    ExternalAPINotFoundError,
    ExternalAPITimeoutError,
    InvalidGitHubURLError,
    RepositoryNotFoundError,
)
from app.core.logging import logger


async def duplicate_repository_handler(request: Request, exc: DuplicateRepositoryError) -> JSONResponse:
    logger.warning(f"Conflict error: {exc.message} on path {request.url.path}")
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={"detail": exc.message},
    )


async def repository_not_found_handler(request: Request, exc: RepositoryNotFoundError) -> JSONResponse:
    logger.warning(f"Repository not found: {exc.message} on path {request.url.path}")
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={"detail": exc.message},
    )


async def external_api_not_found_handler(request: Request, exc: ExternalAPINotFoundError) -> JSONResponse:
    logger.warning(f"External resource not found: {exc.message} on path {request.url.path}")
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={"detail": exc.message},
    )


async def external_api_error_handler(request: Request, exc: ExternalAPIError) -> JSONResponse:
    logger.error(f"External API failure: {exc.message} on path {request.url.path}")
    return JSONResponse(
        status_code=status.HTTP_502_BAD_GATEWAY,
        content={"detail": f"Upstream GitHub service error: {exc.message}"},
    )


async def external_api_timeout_handler(request: Request, exc: ExternalAPITimeoutError) -> JSONResponse:
    logger.error(f"External API timeout: {exc.message} on path {request.url.path}")
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={"detail": "Upstream GitHub API connection timed out. Please try again later."},
    )


async def invalid_github_url_handler(request: Request, exc: InvalidGitHubURLError) -> JSONResponse:
    logger.warning(f"Invalid URL check failure: {exc.message} on path {request.url.path}")
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": exc.message},
    )


async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """
    Overrides the default validation failure handler to return a simplified
    structured detail payload instead of deep dictionaries.
    """
    errors = exc.errors()
    error_messages = []
    for err in errors:
        loc = " -> ".join(str(l) for l in err.get("loc", []))
        msg = err.get("msg", "Validation error")
        error_messages.append(f"{loc}: {msg}")

    friendly_msg = "; ".join(error_messages)
    logger.warning(f"Request validation failure: {friendly_msg} on path {request.url.path}")

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": f"Validation failure: {friendly_msg}"},
    )


async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """
    Catch-all exception handler to trap unexpected server crashes.
    Logs the full stack trace internally and outputs a sanitized message to clients.
    """
    logger.critical(f"Unhandled server error on path {request.url.path}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An internal server error occurred. Please contact the administrator."},
    )


def register_exception_handlers(app: FastAPI) -> None:
    """
    Exposes a unified registration interface to bind exceptions to handler routines.
    """
    app.add_exception_handler(DuplicateRepositoryError, duplicate_repository_handler)
    app.add_exception_handler(RepositoryNotFoundError, repository_not_found_handler)
    app.add_exception_handler(ExternalAPINotFoundError, external_api_not_found_handler)
    app.add_exception_handler(ExternalAPIError, external_api_error_handler)
    app.add_exception_handler(ExternalAPITimeoutError, external_api_timeout_handler)
    app.add_exception_handler(InvalidGitHubURLError, invalid_github_url_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(Exception, generic_exception_handler)
