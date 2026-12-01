import os

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_CHANNEL_ID = os.getenv("TELEGRAM_CHANNEL_ID", "").strip()
XAI_API_KEY = os.getenv("XAI_API_KEY", "").strip()
GROK_MODEL = os.getenv("GROK_MODEL", "grok-3-mini").strip()

MIN_PUBLISH_SCORE = int(os.getenv("MIN_PUBLISH_SCORE", "78"))
RUMOR_MIN_SCORE = int(os.getenv("RUMOR_MIN_SCORE", "80"))
MAX_CANDIDATES_PER_RUN = int(os.getenv("MAX_CANDIDATES_PER_RUN", "10"))
MAX_POSTS_PER_RUN = int(os.getenv("MAX_POSTS_PER_RUN", "2"))
RSS_MAX_AGE_HOURS = int(os.getenv("RSS_MAX_AGE_HOURS", "36"))

RSS_FEEDS = [
    "https://feeds.bbci.co.uk/sport/football/rss.xml",
    "https://www.skysports.com/rss/11095",
    "https://www.theguardian.com/football/rss",
]
