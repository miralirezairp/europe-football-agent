from datetime import datetime, timezone, timedelta
from concurrent.futures import ThreadPoolExecutor
import logging

from config import (
    TELEGRAM_BOT_TOKEN, TELEGRAM_CHANNEL_ID, XAI_API_KEY, GROK_MODEL,
    MIN_PUBLISH_SCORE, RUMOR_MIN_SCORE, MAX_CANDIDATES_PER_RUN,
    MAX_POSTS_PER_RUN, RSS_MAX_AGE_HOURS
)
from sources.news_sources import fetch_all
from engine.news_filter import normalize_item, is_recent, fingerprint
from engine.ai_editor import evaluate_and_write
from publisher.telegram import TelegramPublisher
from database.state import State

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
log = logging.getLogger("football-agent")

def main():
    missing = [name for name, value in {
        "TELEGRAM_BOT_TOKEN": TELEGRAM_BOT_TOKEN,
        "TELEGRAM_CHANNEL_ID": TELEGRAM_CHANNEL_ID,
        "XAI_API_KEY": XAI_API_KEY,
    }.items() if not value]
    if missing:
        raise RuntimeError("Missing GitHub Secrets: " + ", ".join(missing))

    state = State()
    publisher = TelegramPublisher(TELEGRAM_BOT_TOKEN, TELEGRAM_CHANNEL_ID)
    raw_items = fetch_all()
    log.info("Fetched %s RSS entries", len(raw_items))

    candidates = []
    for raw in raw_items:
        item = normalize_item(raw)
        if not item["url"] or not item["title"]:
            continue
        if not is_recent(item.get("published"), RSS_MAX_AGE_HOURS):
            continue
        item["fingerprint"] = fingerprint(item)
        if state.seen(item["fingerprint"]):
            continue
        candidates.append(item)

    candidates.sort(key=lambda x: x.get("published") or "", reverse=True)
    candidates = candidates[:MAX_CANDIDATES_PER_RUN]
    log.info("%s new candidates after filtering", len(candidates))

    published_count = 0
    for item in candidates:
        try:
            result = evaluate_and_write(item, XAI_API_KEY, GROK_MODEL)
            if not result.get("publish"):
                state.mark(item["fingerprint"], "rejected")
                log.info("Rejected: %s | %s", item["title"], result.get("reason", ""))
                continue

            score = int(result.get("score", 0))
            status = result.get("verification_status", "reported")
            rumor_level = result.get("rumor_level", "none")
            threshold = RUMOR_MIN_SCORE if rumor_level in ("credible", "major") else MIN_PUBLISH_SCORE
            if score < threshold:
                state.mark(item["fingerprint"], "below_threshold")
                continue

            publisher.send_post(result, item)
            state.mark(item["fingerprint"], "published")
            published_count += 1
            log.info("Published: %s (score=%s, status=%s)", result.get("headline"), score, status)
            if published_count >= MAX_POSTS_PER_RUN:
                break
        except Exception:
            log.exception("Failed processing item: %s", item.get("title"))

    state.save()
    log.info("Finished. Published %s posts.", published_count)

if __name__ == "__main__":
    main()
