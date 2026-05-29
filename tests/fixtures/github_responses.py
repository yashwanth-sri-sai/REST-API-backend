from typing import Dict, Any, Optional
from app.clients.github_client import GitHubClient
from app.core.exceptions import (
    ExternalAPIError,
    ExternalAPINotFoundError,
    ExternalAPITimeoutError,
)
from app.schemas.repository import RepositoryCreate

MOCK_GITHUB_SUCCESS_PAYLOAD = {
    "id": 123456,
    "name": "fastapi",
    "full_name": "tiangolo/fastapi",
    "html_url": "https://github.com/tiangolo/fastapi",
    "description": "FastAPI framework, high performance, easy to learn, fast to code, ready for production",
    "language": "Python",
    "stargazers_count": 85000,
    "forks_count": 6500,
    "open_issues_count": 120,
    "watchers_count": 85000,
    "default_branch": "master",
    "owner": {
        "login": "tiangolo",
        "id": 12345,
    },
    "created_at": "2018-12-08T08:12:37Z",
    "updated_at": "2026-05-28T10:00:00Z",
}

MOCK_GITHUB_REFRESHED_PAYLOAD = {
    "id": 123456,
    "name": "fastapi",
    "full_name": "tiangolo/fastapi",
    "html_url": "https://github.com/tiangolo/fastapi",
    "description": "FastAPI framework, refreshed and updated!",
    "language": "Python",
    "stargazers_count": 90000,  # Increased stars
    "forks_count": 7000,
    "open_issues_count": 110,
    "watchers_count": 90000,
    "default_branch": "master",
    "owner": {
        "login": "tiangolo",
        "id": 12345,
    },
    "created_at": "2018-12-08T08:12:37Z",
    "updated_at": "2026-05-28T15:00:00Z",
}

MOCK_GITHUB_NOT_FOUND_PAYLOAD = {
    "message": "Not Found",
    "documentation_url": "https://docs.github.com/rest/repos/repos#get-a-repository"
}

MOCK_GITHUB_API_FAILURE_PAYLOAD = {
    "message": "Internal Server Error"
}

class MockGitHubClient(GitHubClient):
    """
    Mock implementation of GitHubClient for unit and integration testing.
    Intercepts calls to fetch_repository and returns mock data or simulates errors.
    """

    def __init__(
        self,
        mock_payload: Optional[Dict[str, Any]] = None,
        should_fail_404: bool = False,
        should_timeout: bool = False,
        should_fail_500: bool = False,
    ) -> None:
        super().__init__(client=None)
        self.mock_payload = mock_payload or MOCK_GITHUB_SUCCESS_PAYLOAD
        self.should_fail_404 = should_fail_404
        self.should_timeout = should_timeout
        self.should_fail_500 = should_fail_500
        self.calls_count = 0

    async def fetch_repository(self, owner: str, repo: str) -> RepositoryCreate:
        self.calls_count += 1

        if self.should_fail_404:
            raise ExternalAPINotFoundError(f"GitHub repository {owner}/{repo} not found")

        if self.should_timeout:
            raise ExternalAPITimeoutError("Upstream connection to GitHub API timed out")

        if self.should_fail_500:
            raise ExternalAPIError(status_code=500, message="Internal Server Error on GitHub side")

        # Return mapped Pydantic object
        return self._map_response_to_schema(self.mock_payload)
