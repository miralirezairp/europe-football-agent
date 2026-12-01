import os
from dotenv import load_dotenv

load_dotenv()

def _int(name, default):
    try:
        return int(os.getenv(name, str(default)))
    except (TypeError, ValueError):
        return default

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini").strip()
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_CHANNEL_ID = os.getenv("TELEGRAM_CHANNEL_ID", "").strip()

MIN_PUBLISH_SCORE = _int("MIN_PUBLISH_SCORE", 78)
MAX_CANDIDATES_PER_RUN = _int("MAX_CANDIDATES_PER_RUN", 8)
MAX_POSTS_PER_RUN = _int("MAX_POSTS_PER_RUN", 2)
RSS_MAX_AGE_HOURS = _int("RSS_MAX_AGE_HOURS", 36)
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

DEFAULT_RSS_FEEDS = [
    "https://feeds.bbci.co.uk/sport/football/rss.xml",
    "https://www.skysports.com/rss/11095",
    "https://www.theguardian.com/football/rss",
]
RSS_FEEDS = [
    value.strip()
    for value in os.getenv("RSS_FEEDS", ",".join(DEFAULT_RSS_FEEDS)).split(",")
    if value.strip()
]
