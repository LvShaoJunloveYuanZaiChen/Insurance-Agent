import logging


def setup_logging() -> None:
    """Configure basic logging for the MVP.

    TODO(stage-2): Replace with structured logging (json + request correlation ids).
    """

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
