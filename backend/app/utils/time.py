from datetime import datetime, timezone


def utc_now_iso() -> str:
    """Return UTC timestamp string for lightweight utility usage."""

    return datetime.now(timezone.utc).isoformat()
