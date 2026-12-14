import asyncio
import io
import json
import os
import re
from pathlib import Path

from telethon import TelegramClient
from telethon.sessions import StringSession

API_ID = int(os.environ["TG_API_ID"])
API_HASH = os.environ["TG_API_HASH"]
SESSION = os.environ["TG_SESSION_STRING"]
SOURCE = os.getenv("SOURCE_CHANNEL", "Football_Europea")
DEST = os.getenv("DEST_CHANNEL", "footPulse_news")
SIGNATURE = "@footPulse_news"
STATE_FILE = Path("database/repost_state.json")
TAG = re.compile(r"(?<!\w)#[\w\u0600-\u06FF]+", re.UNICODE)

def clean(text):
    text = TAG.sub("", text or "")
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return (text + "\n\n" if text else "") + SIGNATURE

def load_state():
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {"last_seen_id": 0, "pending": []}

def save_state(state):
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = STATE_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(STATE_FILE)

async def main():
    state = load_state()
    client = TelegramClient(StringSession(SESSION), API_ID, API_HASH)
    await client.start()
    try:
        source = await client.get_entity(SOURCE)
        destination = await client.get_entity(DEST)

        newest = int(state.get("last_seen_id", 0))
        messages = await client.get_messages(source, limit=100, min_id=newest)
        messages = sorted(
            [m for m in messages if not m.action],
            key=lambda m: m.id
        )

        known = {int(x["id"]) for x in state.get("pending", [])}
        for msg in messages:
            if msg.id not in known:
                state.setdefault("pending", []).append({"id": msg.id})
                known.add(msg.id)
            newest = max(newest, msg.id)
        state["last_seen_id"] = newest

        if state.get("pending"):
            item = state["pending"][0]
            original = await client.get_messages(source, ids=int(item["id"]))
            if not original:
                print(f"Source message {item['id']} is unavailable; dropping it.")
                state["pending"].pop(0)
            else:
                caption = clean(original.message or "")
                if original.media:
                    buffer = io.BytesIO()
                    await client.download_media(original, file=buffer)
                    buffer.seek(0)
                    buffer.name = "telegram_media"
                    await client.send_file(
                        destination, buffer, caption=caption[:1024],
                        force_document=False
                    )
                else:
                    await client.send_message(destination, caption[:4096], link_preview=False)
                state["pending"].pop(0)
                print(f"Published source message {item['id']}")
        else:
            print("No new source messages.")
        save_state(state)
    finally:
        await client.disconnect()

if __name__ == "__main__":
    asyncio.run(main())
