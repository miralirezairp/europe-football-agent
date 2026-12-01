import os


def _int_env(name: str, default: int) -> int:
    """Read an integer environment variable; use the default if it is missing, blank, or invalid."""
    value = os.getenv(name, "").strip()
    if not value:
        return default
    try:
        return int(value)
    except ValueError:
        return default


TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_CHANNEL_ID = os.getenv("TELEGRAM_CHANNEL_ID", "").strip()
XAI_API_KEY = os.getenv("XAI_API_KEY", "").strip()
GROK_MODEL = os.getenv("GROK_MODEL", "grok-3-mini").strip() or "grok-3-mini"

MIN_PUBLISH_SCORE = _int_env("MIN_PUBLISH_SCORE", 78)
RUMOR_MIN_SCORE = _int_env("RUMOR_MIN_SCORE", 80)
MAX_CANDIDATES_PER_RUN = _int_env("MAX_CANDIDATES_PER_RUN", 10)
MAX_POSTS_PER_RUN = _int_env("MAX_POSTS_PER_RUN", 2)
RSS_MAX_AGE_HOURS = _int_env("RSS_MAX_AGE_HOURS", 36)

RSS_FEEDS = [
    "https://feeds.bbci.co.uk/sport/football/rss.xml",
    "https://www.skysports.com/rss/11095",
    "https://www.theguardian.com/football/rss",
]
