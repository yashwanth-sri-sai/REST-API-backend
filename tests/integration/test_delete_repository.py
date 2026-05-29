import pytest

from app.services.repository_service import RepositoryService


async def test_delete_repository_success(async_client, db_session, mock_github_client):
    # Pre-populate database
    url = "https://github.com/tiangolo/fastapi"
    repo = await RepositoryService.create_repository(db_session, url, mock_github_client)

    # Perform DELETE query
    response = await async_client.delete(f"/api/v1/repositories/{repo.id}")

    assert response.status_code == 204
    assert response.text == ""  # Empty body

    # Verify deletion by executing GET lookup
    get_res = await async_client.get(f"/api/v1/repositories/{repo.id}")
    assert get_res.status_code == 404


async def test_delete_repository_not_found(async_client):
    response = await async_client.delete("/api/v1/repositories/99999")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"]
