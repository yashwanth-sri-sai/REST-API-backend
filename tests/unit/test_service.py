import pytest

from app.core.exceptions import (
    DuplicateRepositoryError,
    ExternalAPINotFoundError,
    ExternalAPITimeoutError,
)
from app.services.repository_service import RepositoryService
from tests.fixtures.github_responses import (
    MockGitHubClient,
    MOCK_GITHUB_SUCCESS_PAYLOAD,
    MOCK_GITHUB_NOT_FOUND_PAYLOAD,
    MOCK_GITHUB_REFRESHED_PAYLOAD,
)



async def test_create_repository_success(db_session, mock_github_client):
    url = "https://github.com/tiangolo/fastapi"
    repo = await RepositoryService.create_repository(db_session, url, mock_github_client)

    assert repo.id is not None
    assert repo.github_id == 123456
    assert repo.full_name == "tiangolo/fastapi"
    assert repo.stars_count == 85000


async def test_create_repository_duplicate_raises_error(db_session, mock_github_client):
    url = "https://github.com/tiangolo/fastapi"
    # First creation
    await RepositoryService.create_repository(db_session, url, mock_github_client)

    # Second creation with same URL
    with pytest.raises(DuplicateRepositoryError):
        await RepositoryService.create_repository(db_session, url, mock_github_client)


async def test_get_repository_by_id(db_session, mock_github_client):
    url = "https://github.com/tiangolo/fastapi"
    created = await RepositoryService.create_repository(db_session, url, mock_github_client)

    fetched = await RepositoryService.get_repository_by_id(db_session, created.id)
    assert fetched is not None
    assert fetched.id == created.id
    assert fetched.full_name == "tiangolo/fastapi"


async def test_delete_repository(db_session, mock_github_client):
    url = "https://github.com/tiangolo/fastapi"
    repo = await RepositoryService.create_repository(db_session, url, mock_github_client)

    deleted = await RepositoryService.delete_repository(db_session, repo.id)
    assert deleted is True

    fetched = await RepositoryService.get_repository_by_id(db_session, repo.id)
    assert fetched is None


async def test_refresh_repository(db_session, mock_github_client):
    url = "https://github.com/tiangolo/fastapi"
    repo = await RepositoryService.create_repository(db_session, url, mock_github_client)

    # Store initial timestamp before refresh to prevent identity map reference matches
    initial_fetched_at = repo.last_fetched_at

    # Setup refreshed mock client with simulated new values
    refreshed_client = MockGitHubClient(mock_payload=MOCK_GITHUB_REFRESHED_PAYLOAD)

    refreshed = await RepositoryService.refresh_repository(db_session, repo.id, refreshed_client)

    assert refreshed.id == repo.id
    assert refreshed.stars_count == 90000  # Increased stars
    assert refreshed.description == "FastAPI framework, refreshed and updated!"
    assert refreshed.last_fetched_at > initial_fetched_at


async def test_upstream_not_found_propagated(db_session):
    url = "https://github.com/tiangolo/fastapi"
    broken_client = MockGitHubClient(should_fail_404=True)

    with pytest.raises(ExternalAPINotFoundError):
        await RepositoryService.create_repository(db_session, url, broken_client)


async def test_upstream_timeout_propagated(db_session):
    url = "https://github.com/tiangolo/fastapi"
    timeout_client = MockGitHubClient(should_timeout=True)

    with pytest.raises(ExternalAPITimeoutError):
        await RepositoryService.create_repository(db_session, url, timeout_client)
