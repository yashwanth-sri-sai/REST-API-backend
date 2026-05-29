from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.clients.github_client import GitHubClient
from app.core.exceptions import RepositoryNotFoundError
from app.db.database import get_db_session
from app.schemas.repository import RepositoryResponse, RepositoryUrlRequest
from app.services.repository_service import RepositoryService

# Initialize the router with prefix and tags for Swagger aggregation
router = APIRouter(prefix="/repositories", tags=["Repositories"])


async def get_github_client(request: Request) -> GitHubClient:
    """
    Dependency provider that retrieves the shared GitHub API Client.
    Avoids session re-instantiation by using the HTTPX client stored in the app state.
    """
    client = request.app.state.http_client
    return GitHubClient(client=client)


@router.post(
    "",
    response_model=RepositoryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Track a new GitHub repository",
    description="Validates the GitHub URL, fetches metadata, and creates a local tracking record.",
)
async def track_repository(
    payload: RepositoryUrlRequest,
    db: AsyncSession = Depends(get_db_session),
    github_client: GitHubClient = Depends(get_github_client),
):
    """
    Enters a GitHub repository into the tracked index database.
    """
    return await RepositoryService.create_repository(db, payload.url, github_client)


@router.get(
    "/{repo_id}",
    response_model=RepositoryResponse,
    status_code=status.HTTP_200_OK,
    summary="Get stored repository metadata",
    description="Loads a cached repository record from the local database by its auto-increment primary key ID.",
)
async def get_repository(
    repo_id: int,
    db: AsyncSession = Depends(get_db_session),
):
    """
    Retrieves metadata cache for a given repository. Does not query the live GitHub API.
    """
    repo = await RepositoryService.get_repository_by_id(db, repo_id)
    if not repo:
        raise RepositoryNotFoundError(f"Repository with ID {repo_id} not found in the local database.")
    return repo


@router.put(
    "/{repo_id}",
    response_model=RepositoryResponse,
    status_code=status.HTTP_200_OK,
    summary="Refresh repository metadata cache",
    description="Queries the live GitHub REST API for fresh repository statistics and syncs the database cache.",
)
async def refresh_repository(
    repo_id: int,
    db: AsyncSession = Depends(get_db_session),
    github_client: GitHubClient = Depends(get_github_client),
):
    """
    Triggers an immediate update check against GitHub for tracking variables like star and fork counts.
    """
    return await RepositoryService.refresh_repository(db, repo_id, github_client)


@router.delete(
    "/{repo_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Stop tracking repository",
    description="Deletes a repository's cached metadata from the database, stopping tracking operations.",
)
async def delete_repository(
    repo_id: int,
    db: AsyncSession = Depends(get_db_session),
):
    """
    Removes the database record mapping to the primary key ID.
    """
    deleted = await RepositoryService.delete_repository(db, repo_id)
    if not deleted:
        raise RepositoryNotFoundError(f"Repository with ID {repo_id} not found in the database.")
    return
