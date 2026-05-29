import pytest
from pydantic import ValidationError

from app.schemas.repository import RepositoryUrlRequest


def test_valid_github_url_accepted():
    payload = {"url": "https://github.com/tiangolo/fastapi"}
    validated = RepositoryUrlRequest(**payload)
    assert validated.url == "https://github.com/tiangolo/fastapi"


def test_gitlab_url_rejected():
    payload = {"url": "https://gitlab.com/example/repo"}
    with pytest.raises(ValidationError) as exc_info:
        RepositoryUrlRequest(**payload)
    assert "GitLab repository URLs are not supported" in str(exc_info.value)


def test_bitbucket_url_rejected():
    payload = {"url": "https://bitbucket.org/example/repo"}
    with pytest.raises(ValidationError) as exc_info:
        RepositoryUrlRequest(**payload)
    assert "Bitbucket repository URLs are not supported" in str(exc_info.value)


def test_malformed_url_rejected():
    payload = {"url": "https://github.com/malformed-only-one-segment"}
    with pytest.raises(ValidationError) as exc_info:
        RepositoryUrlRequest(**payload)
    assert "Invalid GitHub repository URL" in str(exc_info.value)


def test_missing_repo_path_rejected():
    payload = {"url": "https://github.com/"}
    with pytest.raises(ValidationError) as exc_info:
        RepositoryUrlRequest(**payload)
    assert "Invalid GitHub repository URL" in str(exc_info.value)


def test_non_https_url_rejected():
    payload = {"url": "http://github.com/tiangolo/fastapi"}
    with pytest.raises(ValidationError) as exc_info:
        RepositoryUrlRequest(**payload)
    assert "URL must use HTTPS protocol" in str(exc_info.value)
