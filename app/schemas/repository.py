import re
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, field_validator, ConfigDict

# Regular expression pattern to validate clean GitHub repository URLs
# Captures: group 1 = owner, group 2 = repository name
GITHUB_URL_PATTERN = re.compile(
    r"^https://github\.com/([a-zA-Z0-9-._]+)/([a-zA-Z0-9-._]+)/?$"
)


class RepositoryBase(BaseModel):
    repository_name: str = Field(..., max_length=255, description="The name of the repository")
    owner_name: str = Field(..., max_length=255, description="The login name of the repository owner")
    full_name: str = Field(..., max_length=255, description="The full owner/repository name")
    html_url: str = Field(..., max_length=512, description="The GitHub repository HTML URL")
    description: Optional[str] = Field(None, description="The repository description")
    language: Optional[str] = Field(None, max_length=100, description="The primary programming language")
    stars_count: int = Field(0, ge=0, description="The number of stars")
    forks_count: int = Field(0, ge=0, description="The number of forks")
    open_issues_count: int = Field(0, ge=0, description="The number of open issues")
    watchers_count: int = Field(0, ge=0, description="The number of watchers")
    default_branch: str = Field("main", max_length=100, description="The default branch name")
    created_at: datetime = Field(..., description="Timestamp of when repository was created on GitHub")
    updated_at: datetime = Field(..., description="Timestamp of when repository was last updated on GitHub")

    @field_validator("html_url")
    @classmethod
    def validate_html_url(cls, v: str) -> str:
        """
        Validates that the provided URL is a valid, secure GitHub repository URL.
        Rejects GitLab, Bitbucket, non-HTTPS, or incomplete repository paths.
        """
        v = v.strip()
        if not v.startswith("https://"):
            raise ValueError("URL must use HTTPS protocol")
        if "gitlab.com" in v:
            raise ValueError("GitLab repository URLs are not supported")
        if "bitbucket.org" in v:
            raise ValueError("Bitbucket repository URLs are not supported")

        match = GITHUB_URL_PATTERN.match(v)
        if not match:
            raise ValueError(
                "Invalid GitHub repository URL. Must be in the format: https://github.com/owner/repository"
            )

        owner, repo = match.groups()
        if not owner or not repo:
            raise ValueError("GitHub repository URL must include both owner and repository name")

        return v


class RepositoryCreate(RepositoryBase):
    """
    Schema used for creating a repository entry in the database.
    Requires the GitHub-generated unique identifier.
    """
    github_id: int = Field(..., ge=1, description="The unique repository ID returned by GitHub")




class RepositoryUrlRequest(BaseModel):
    """
    Schema for validating repository fetch payload URLs.
    """
    url: str = Field(..., description="The GitHub repository HTML URL")

    @field_validator("url")
    @classmethod
    def validate_url(cls, v: str) -> str:
        v = v.strip()
        if not v.startswith("https://"):
            raise ValueError("URL must use HTTPS protocol")
        if "gitlab.com" in v:
            raise ValueError("GitLab repository URLs are not supported")
        if "bitbucket.org" in v:
            raise ValueError("Bitbucket repository URLs are not supported")

        match = GITHUB_URL_PATTERN.match(v)
        if not match:
            raise ValueError(
                "Invalid GitHub repository URL. Must be in the format: https://github.com/owner/repository"
            )

        owner, repo = match.groups()
        if not owner or not repo:
            raise ValueError("GitHub repository URL must include both owner and repository name")

        return v


class RepositoryResponse(RepositoryBase):
    """
    Schema representing a repository returned by the API.
    Includes database-specific tracking IDs and timestamps.
    """
    id: int
    github_id: int
    last_fetched_at: datetime

    model_config = ConfigDict(from_attributes=True)
