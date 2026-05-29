from datetime import datetime, timezone
from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.clients.github_client import GitHubClient, parse_github_url
from app.core.exceptions import DuplicateRepositoryError, RepositoryNotFoundError
from app.core.logging import logger
from app.models.repository import Repository


class RepositoryService:
    """
    Orchestration layer separating HTTP route controllers from database queries.
    Implements business rules for caching and managing GitHub metadata.
    """

    @staticmethod
    async def create_repository(db: AsyncSession, url: str, github_client: GitHubClient) -> Repository:
        """
        Extracts owner/repo from URL, queries GitHub, detects conflicts, and saves details.
        Handles insertion conflicts safely using database transactional rollbacks.
        """
        owner, repo = parse_github_url(url)
        full_name = f"{owner}/{repo}"

        logger.info(f"Service starting creation workflow for repository: {full_name}")

        # Pre-check database for conflicts based on full_name path
        query = select(Repository).where(Repository.full_name.ilike(full_name))
        result = await db.execute(query)
        if result.scalar_one_or_none():
            raise DuplicateRepositoryError(f"Repository '{full_name}' is already tracked in the database")

        # Fetch metadata from GitHub REST API
        repo_data = await github_client.fetch_repository(owner, repo)

        # Pre-check database for duplicate by unique github_id
        query_id = select(Repository).where(Repository.github_id == repo_data.github_id)
        result_id = await db.execute(query_id)
        if result_id.scalar_one_or_none():
            raise DuplicateRepositoryError(
                f"Repository with GitHub ID {repo_data.github_id} is already tracked in the database"
            )

        try:
            db_repo = Repository(
                github_id=repo_data.github_id,
                repository_name=repo_data.repository_name,
                owner_name=repo_data.owner_name,
                full_name=repo_data.full_name,
                html_url=repo_data.html_url,
                description=repo_data.description,
                language=repo_data.language,
                stars_count=repo_data.stars_count,
                forks_count=repo_data.forks_count,
                open_issues_count=repo_data.open_issues_count,
                watchers_count=repo_data.watchers_count,
                default_branch=repo_data.default_branch,
                created_at=repo_data.created_at,
                updated_at=repo_data.updated_at,
            )
            db.add(db_repo)
            await db.commit()
            await db.refresh(db_repo)

            logger.info(f"Successfully created repository record: {db_repo.full_name} (ID: {db_repo.id})")
            return db_repo

        except IntegrityError as e:
            await db.rollback()
            logger.error(f"Database IntegrityError on concurrent insert of repository {full_name}: {e}")
            raise DuplicateRepositoryError(
                f"Repository '{full_name}' or GitHub ID {repo_data.github_id} already exists"
            )

    @staticmethod
    async def get_repository_by_id(db: AsyncSession, repo_id: int) -> Optional[Repository]:
        """
        Retrieves a tracked repository from the database using its database auto-increment ID.
        """
        logger.info(f"Database lookup for repository ID: {repo_id}")
        query = select(Repository).where(Repository.id == repo_id)
        result = await db.execute(query)
        return result.scalar_one_or_none()

    @staticmethod
    async def refresh_repository(db: AsyncSession, repo_id: int, github_client: GitHubClient) -> Repository:
        """
        Fetches updated repository details from the GitHub API and updates the local cache.
        """
        db_repo = await RepositoryService.get_repository_by_id(db, repo_id)
        if not db_repo:
            raise RepositoryNotFoundError(f"Repository with ID {repo_id} not found in the database")

        owner = db_repo.owner_name
        repo = db_repo.repository_name
        full_name = db_repo.full_name

        logger.info(f"Service request to refresh metadata for: {full_name}")

        # Fetch fresh data from GitHub REST API
        repo_data = await github_client.fetch_repository(owner, repo)

        try:
            # Sync metadata fields
            db_repo.repository_name = repo_data.repository_name
            db_repo.owner_name = repo_data.owner_name
            db_repo.full_name = repo_data.full_name
            db_repo.html_url = repo_data.html_url
            db_repo.description = repo_data.description
            db_repo.language = repo_data.language
            db_repo.stars_count = repo_data.stars_count
            db_repo.forks_count = repo_data.forks_count
            db_repo.open_issues_count = repo_data.open_issues_count
            db_repo.watchers_count = repo_data.watchers_count
            db_repo.default_branch = repo_data.default_branch
            db_repo.updated_at = repo_data.updated_at  # From GitHub
            db_repo.last_fetched_at = datetime.now(timezone.utc)  # Local fetch timestamp

            await db.commit()
            await db.refresh(db_repo)

            logger.info(f"Successfully refreshed database metadata for: {full_name}")
            return db_repo

        except Exception as e:
            await db.rollback()
            logger.error(f"Failed to commit database updates during refresh for {full_name}: {e}")
            raise e

    @staticmethod
    async def delete_repository(db: AsyncSession, repo_id: int) -> bool:
        """
        Deletes a tracked repository from the database using its internal auto-increment ID.
        """
        db_repo = await RepositoryService.get_repository_by_id(db, repo_id)
        if not db_repo:
            logger.warning(f"Attempted to delete non-existent repository ID: {repo_id}")
            return False

        logger.info(f"Deleting repository record: {db_repo.full_name} (ID: {repo_id})")
        try:
            await db.delete(db_repo)
            await db.commit()
            return True
        except Exception as e:
            await db.rollback()
            logger.error(f"Failed to delete repository ID {repo_id}: {e}")
            raise e
