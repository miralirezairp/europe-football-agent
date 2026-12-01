import logging
from datetime import datetime, timezone

from config import (
    LOG_LEVEL, MAX_CANDIDATES_PER_RUN, MAX_POSTS_PER_RUN,
    MIN_PUBLISH_SCORE, TELEGRAM_CHANNEL_ID
)
from sources.news_sources import collect_news
from engine.news_filter import filter_new_items
from engine.ai_editor import evaluate_and_write
from publisher.telegram import TelegramPublisher
from database.state import StateStore

logging.basicConfig(
    level=getattr(logging, LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
log = logging.getLogger("europe-football-agent")


def main():
    if not TELEGRAM_CHANNEL_ID:
        raise RuntimeError("TELEGRAM_CHANNEL_ID is missing. Add it to environment/secrets.")

    store = StateStore()
    publisher = TelegramPublisher()
    items = collect_news()
    log.info("RSS items collected: %s", len(items))

    fresh = filter_new_items(items, store)
    fresh = fresh[:MAX_CANDIDATES_PER_RUN]
    log.info("New candidates after deduplication: %s", len(fresh))

    published_count = 0
    for item in fresh:
        try:
            decision = evaluate_and_write(item)
            score = int(decision.get("score", 0))
            confidence = float(decision.get("confidence", 0))
            should_publish = bool(decision.get("publish", False))

            # گزارش‌های تأییدنشده هم می‌توانند منتشر شوند، اما با حداقل کیفیت منبع.
            verification = decision.get("verification_status", "unverified")
            rumor_level = decision.get("rumor_level", "none")
            source_quality = decision.get("source_quality", "unknown")
            min_score = MIN_PUBLISH_SCORE
            if verification in {"rumor", "reported"}:
                min_score = max(MIN_PUBLISH_SCORE, 78)
            if (not should_publish or score < min_score or confidence < 0.75
                    or verification == "unverified"
                    or (verification in {"rumor", "reported"}
                        and (rumor_level == "weak" or source_quality in {"low", "unknown"}))):
                store.mark_seen(item["fingerprint"], status="rejected")
                log.info("Rejected: score=%s confidence=%.2f title=%s",
                         score, confidence, item["title"][:100])
                continue

            if published_count >= MAX_POSTS_PER_RUN:
                log.info("Per-run publishing limit reached.")
                break

            message = publisher.format_post(item, decision)
            publisher.send_message(message)
            store.mark_seen(item["fingerprint"], status="published")
            published_count += 1
            log.info("Published: score=%s title=%s", score, item["title"][:100])

        except Exception:
            log.exception("Failed processing item: %s", item.get("title", "unknown"))
            # Do not mark as seen on transient API/Telegram errors; it can retry next run.

    store.save()
    log.info("Run finished. Published=%s at %s",
             published_count, datetime.now(timezone.utc).isoformat())


if __name__ == "__main__":
    main()
