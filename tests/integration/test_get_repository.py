import pytest

from app.services.repository_service import RepositoryService


async def test_get_repository_success(async_client, db_session, mock_github_client):
    # Pre-populate database
    url = "https://github.com/tiangolo/fastapi"
    repo = await RepositoryService.create_repository(db_session, url, mock_github_client)

    # Perform GET query
    response = await async_client.get(f"/api/v1/repositories/{repo.id}")

    assert response.status_code == 200
    data = response.json()
    assert data["repository_name"] == "fastapi"
    assert data["owner_name"] == "tiangolo"
    assert data["full_name"] == "tiangolo/fastapi"
    assert data["stars_count"] == 85000


async def test_get_repository_not_found(async_client):
    # Retrieve non-existent index ID
    response = await async_client.get("/api/v1/repositories/99999")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"]
