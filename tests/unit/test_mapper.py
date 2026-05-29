import pytest
from pydantic import ValidationError

from app.clients.github_client import GitHubClient
from tests.fixtures.github_responses import MOCK_GITHUB_SUCCESS_PAYLOAD


def test_github_json_correctly_maps():
    client = GitHubClient()
    mapped = client._map_response_to_schema(MOCK_GITHUB_SUCCESS_PAYLOAD)

    assert mapped.github_id == 123456
    assert mapped.repository_name == "fastapi"
    assert mapped.owner_name == "tiangolo"
    assert mapped.full_name == "tiangolo/fastapi"
    assert mapped.html_url == "https://github.com/tiangolo/fastapi"
    assert mapped.description == MOCK_GITHUB_SUCCESS_PAYLOAD["description"]
    assert mapped.language == "Python"
    assert mapped.stars_count == 85000
    assert mapped.forks_count == 6500
    assert mapped.open_issues_count == 120
    assert mapped.watchers_count == 85000
    assert mapped.default_branch == "master"


def test_missing_optional_fields_handled_gracefully():
    client = GitHubClient()
    # Remove optional fields
    payload = MOCK_GITHUB_SUCCESS_PAYLOAD.copy()
    payload.pop("description", None)
    payload.pop("language", None)

    mapped = client._map_response_to_schema(payload)

    assert mapped.description is None
    assert mapped.language is None


def test_null_fields_handled_safely():
    client = GitHubClient()
    # Null out optional fields
    payload = MOCK_GITHUB_SUCCESS_PAYLOAD.copy()
    payload["description"] = None
    payload["language"] = None

    mapped = client._map_response_to_schema(payload)

    assert mapped.description is None
    assert mapped.language is None


def test_incorrect_response_structure_raises_error():
    client = GitHubClient()
    # An empty payload lacks required timestamps and triggers Pydantic Validation error
    with pytest.raises(ValidationError):
        client._map_response_to_schema({})
