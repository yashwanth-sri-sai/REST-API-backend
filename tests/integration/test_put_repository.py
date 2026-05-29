import pytest

from app.services.repository_service import RepositoryService
from tests.fixtures.github_responses import MOCK_GITHUB_REFRESHED_PAYLOAD


async def test_put_repository_refresh_success(async_client, db_session, mock_github_client):
    # Pre-populate database
    url = "https://github.com/tiangolo/fastapi"
    repo = await RepositoryService.create_repository(db_session, url, mock_github_client)

    # Configure mock client to return refreshed details
    mock_github_client.mock_payload = MOCK_GITHUB_REFRESHED_PAYLOAD

    # Perform PUT query
    response = await async_client.put(f"/api/v1/repositories/{repo.id}")

    assert response.status_code == 200
    data = response.json()
    assert data["stars_count"] == 90000  # Star count updated
    assert data["description"] == "FastAPI framework, refreshed and updated!"


async def test_put_repository_missing(async_client):
    response = await async_client.put("/api/v1/repositories/99999")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"]


async def test_put_repository_upstream_not_found(async_client, db_session, mock_github_client):
    # Pre-populate database
    url = "https://github.com/tiangolo/fastapi"
    repo = await RepositoryService.create_repository(db_session, url, mock_github_client)

    # Setup upstream mock deletion (404)
    mock_github_client.should_fail_404 = True

    response = await async_client.put(f"/api/v1/repositories/{repo.id}")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"]


async def test_put_repository_upstream_timeout(async_client, db_session, mock_github_client):
    # Pre-populate database
    url = "https://github.com/tiangolo/fastapi"
    repo = await RepositoryService.create_repository(db_session, url, mock_github_client)

    # Setup connection timeout
    mock_github_client.should_timeout = True

    response = await async_client.put(f"/api/v1/repositories/{repo.id}")
    assert response.status_code == 503
    assert "timed out" in response.json()["detail"]


async def test_put_repository_upstream_failure(async_client, db_session, mock_github_client):
    # Pre-populate database
    url = "https://github.com/tiangolo/fastapi"
    repo = await RepositoryService.create_repository(db_session, url, mock_github_client)

    # Setup upstream 500 error
    mock_github_client.should_fail_500 = True

    response = await async_client.put(f"/api/v1/repositories/{repo.id}")
    assert response.status_code == 502
    assert "GitHub service error" in response.json()["detail"]
