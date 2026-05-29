from datetime import datetime, timezone
from typing import Any, Dict, Optional, Tuple
import httpx

from app.core.config import settings
from app.core.exceptions import (
    ExternalAPIError,
    ExternalAPINotFoundError,
    ExternalAPITimeoutError,
)
from app.core.logging import logger
from app.schemas.repository import RepositoryCreate

def parse_github_url(url: str) -> Tuple[str, str]:
    """
    Parses a GitHub repository URL and extracts the owner and repository names.
    Assumes the URL has already been validated by Pydantic schemas.
    """
    parts = url.strip().rstrip("/").split("/")
    return parts[-2], parts[-1]


class GitHubClient:
    """
    Asynchronous client wrapper for integrating with the GitHub REST API.
    Handles connections, custom headers, timeout errors, and upstream status mappings.
    """

    def __init__(self, client: Optional[httpx.AsyncClient] = None) -> None:
        self._client = client
        self.base_url = settings.GITHUB_API_BASE_URL.rstrip("/")
        self.token = settings.GITHUB_TOKEN
        self.timeout = settings.REQUEST_TIMEOUT

    @property
    def headers(self) -> Dict[str, str]:
        """
        Prepares required HTTP headers for the GitHub REST API.
        Mounts authentication bearer token if provided in configurations.
        """
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "FastAPI-GitHub-Service",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    async def _send_request(self, method: str, endpoint: str) -> Dict[str, Any]:
        """
        Sends an async request using HTTPX and translates network anomalies into domain exceptions.
        """
        url = f"{self.base_url}{endpoint}"
        client = self._client or httpx.AsyncClient(follow_redirects=True)

        logger.info(f"GitHub client sending async request: {method} {url}")

        try:
            response = await client.request(
                method=method,
                url=url,
                headers=self.headers,
                timeout=self.timeout,
            )
            response.raise_for_status()
            return response.json()

        except httpx.HTTPStatusError as e:
            status_code = e.response.status_code
            logger.error(f"GitHub API returned HTTP {status_code} error: {e.response.text}")

            if status_code == 404:
                raise ExternalAPINotFoundError(f"GitHub repository not found at: {endpoint}")
            else:
                raise ExternalAPIError(
                    status_code=status_code,
                    message=f"Upstream GitHub API error occurred: {e.response.reason_phrase}",
                )

        except (httpx.ConnectTimeout, httpx.ReadTimeout, httpx.WriteTimeout) as e:
            logger.error(f"GitHub API request timed out: {e}")
            raise ExternalAPITimeoutError(f"Request to GitHub API timed out: {e}")

        except httpx.RequestError as e:
            logger.error(f"GitHub API connection failure: {e}")
            raise ExternalAPITimeoutError(f"Failed to establish connection to GitHub API: {e}")

        finally:
            # If the HTTPX client was instantiated inline, close it
            if self._client is None:
                await client.aclose()

    async def fetch_repository(self, owner: str, repo: str) -> RepositoryCreate:
        """
        Fetches repository metadata from the upstream API and parses it into a RepositoryCreate schema.
        """
        endpoint = f"/repos/{owner}/{repo}"
        data = await self._send_request("GET", endpoint)

        try:
            return self._map_response_to_schema(data)
        except Exception as e:
            logger.error(f"Upstream response mapping failure: {e}")
            raise ExternalAPIError(status_code=500, message=f"GitHub response mapping failed: {e}")

    def _map_response_to_schema(self, data: Dict[str, Any]) -> RepositoryCreate:
        """
        Safely translates GitHub's raw JSON structure into our strict RepositoryCreate validation model.
        """
        def parse_iso_datetime(iso_str: Optional[str]) -> datetime:
            if not iso_str:
                return datetime.now(timezone.utc)
            return datetime.fromisoformat(iso_str)

        return RepositoryCreate(
            github_id=data.get("id", 0),
            repository_name=data.get("name", ""),
            owner_name=data.get("owner", {}).get("login", ""),
            full_name=data.get("full_name", ""),
            html_url=data.get("html_url", ""),
            description=data.get("description"),
            language=data.get("language"),
            stars_count=data.get("stargazers_count", 0),
            forks_count=data.get("forks_count", 0),
            open_issues_count=data.get("open_issues_count", 0),
            watchers_count=data.get("watchers_count", 0),
            default_branch=data.get("default_branch", "main"),
            created_at=parse_iso_datetime(data.get("created_at")),
            updated_at=parse_iso_datetime(data.get("updated_at")),
        )
