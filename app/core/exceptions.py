class RepositoryServiceError(Exception):
    """
    Base exception class for all errors in the repository service layer.
    """
    pass


class InvalidGitHubURLError(RepositoryServiceError):
    """
    Raised when the provided GitHub repository URL is malformed or invalid.
    """
    def __init__(self, message: str = "Invalid GitHub repository URL"):
        self.message = message
        super().__init__(self.message)


class DuplicateRepositoryError(RepositoryServiceError):
    """
    Raised when attempting to store a repository that already exists in the database.
    """
    def __init__(self, message: str = "Repository already exists in the database"):
        self.message = message
        super().__init__(self.message)


class RepositoryNotFoundError(RepositoryServiceError):
    """
    Raised when a repository is not found in the local database.
    """
    def __init__(self, message: str = "Repository not found"):
        self.message = message
        super().__init__(self.message)


class ExternalAPIError(RepositoryServiceError):
    """
    Base exception class for upstream third-party API errors (e.g., GitHub REST API).
    """
    def __init__(self, status_code: int, message: str = "External API error occurred"):
        self.status_code = status_code
        self.message = message
        super().__init__(f"[{status_code}] {self.message}")


class ExternalAPINotFoundError(ExternalAPIError):
    """
    Raised when the requested repository does not exist on GitHub (HTTP 404).
    """
    def __init__(self, message: str = "GitHub repository not found"):
        super().__init__(status_code=404, message=message)


class ExternalAPITimeoutError(ExternalAPIError):
    """
    Raised when the request to the upstream GitHub API times out or fails to connect.
    """
    def __init__(self, message: str = "GitHub API connection timed out"):
        super().__init__(status_code=504, message=message)
