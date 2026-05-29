import pytest

from tests.fixtures.repository_payloads import (
    VALID_POST_PAYLOAD,
    INVALID_POST_PAYLOAD_GITLAB,
    INVALID_POST_PAYLOAD_MALFORMED,
    INVALID_POST_PAYLOAD_NON_HTTPS,
)


async def test_post_repository_success(async_client, mock_github_client):
    response = await async_client.post("/api/v1/repositories", json=VALID_POST_PAYLOAD)

    assert response.status_code == 201
    data = response.json()
    assert data["repository_name"] == "fastapi"
    assert data["owner_name"] == "tiangolo"
    assert data["full_name"] == "tiangolo/fastapi"
    assert data["github_id"] == 123456


async def test_post_repository_duplicate(async_client, mock_github_client):
    # First creation succeeds
    res1 = await async_client.post("/api/v1/repositories", json=VALID_POST_PAYLOAD)
    assert res1.status_code == 201

    # Second creation with the same payload results in conflict
    res2 = await async_client.post("/api/v1/repositories", json=VALID_POST_PAYLOAD)
    assert res2.status_code == 409
    assert "already tracked" in res2.json()["detail"]


async def test_post_repository_invalid_input_gitlab(async_client):
    response = await async_client.post("/api/v1/repositories", json=INVALID_POST_PAYLOAD_GITLAB)
    assert response.status_code == 422
    assert "GitLab" in response.json()["detail"]


async def test_post_repository_invalid_input_malformed(async_client):
    response = await async_client.post("/api/v1/repositories", json=INVALID_POST_PAYLOAD_MALFORMED)
    assert response.status_code == 422
    assert "Invalid GitHub" in response.json()["detail"]


async def test_post_repository_invalid_input_non_https(async_client):
    response = await async_client.post("/api/v1/repositories", json=INVALID_POST_PAYLOAD_NON_HTTPS)
    assert response.status_code == 422
    assert "HTTPS" in response.json()["detail"]


async def test_post_repository_not_found(async_client, mock_github_client):
    mock_github_client.should_fail_404 = True
    response = await async_client.post("/api/v1/repositories", json=VALID_POST_PAYLOAD)
    assert response.status_code == 404
    assert "not found" in response.json()["detail"]


async def test_post_repository_upstream_failure(async_client, mock_github_client):
    mock_github_client.should_fail_500 = True
    response = await async_client.post("/api/v1/repositories", json=VALID_POST_PAYLOAD)
    assert response.status_code == 502
    assert "GitHub service error" in response.json()["detail"]


async def test_post_repository_timeout(async_client, mock_github_client):
    mock_github_client.should_timeout = True
    response = await async_client.post("/api/v1/repositories", json=VALID_POST_PAYLOAD)
    assert response.status_code == 503
    assert "timed out" in response.json()["detail"]
