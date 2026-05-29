import logging
import sys

# Format pattern: [Timestamp] LEVEL in module (filename:lineno): Message
LOG_FORMAT = (
    "[%(asctime)s] %(levelname)s in %(module)s (%(filename)s:%(lineno)d): "
    "%(message)s"
)


def setup_logging() -> None:
    """
    Configure the default logging handlers and formatters.
    Routes log records to standard output.
    """
    logging.basicConfig(
        level=logging.INFO,
        format=LOG_FORMAT,
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )


# Export application-wide logger instance
logger = logging.getLogger("github_service")
