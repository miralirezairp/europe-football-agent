import json
import os
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
SOURCE_CHANNEL = os.getenv("SOURCE_CHANNEL", "@Football_Europea")
DEST_CHANNEL = os.getenv("DEST_CHANNEL", "@footPulse_news")
STATE_PATH = Path("database/repost_state.json")
SIGNATURE = "@footPulse_news"

HASHTAG_RE = re.compile(r"(?<!\w)#[\w\u0600-\u06FF]+", re.UNICODE)

def api(method, data):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/{method}"
    body = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(url, data=body)
    with urllib.request.urlopen(req, timeout=35) as response:
        result = json.loads(response.read().decode("utf-8"))
    if not result.get("ok"):
        raise RuntimeError(result.get("description", "Telegram API error"))
    return result["result"]

def clean_text(value):
    value = HASHTAG_RE.sub("", value or "")
    value = re.sub(r"[ \t]{2,}", " ", value)
    value = re.sub(r" *\n *", "\n", value)
    value = re.sub(r"\n{3,}", "\n\n", value)
    value = value.strip()
    if value:
        value += "\n\n"
    return value + SIGNATURE

def load_state():
    if STATE_PATH.exists():
        return json.loads(STATE_PATH.read_text(encoding="utf-8"))
    return {"offset": 0, "pending": []}

def save_state(state):
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = STATE_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(STATE_PATH)

def main():
    state = load_state()
    offset = int(state.get("offset", 0))
    updates = api("getUpdates", {
        "offset": offset,
        "limit": 100,
        "timeout": 0,
        "allowed_updates": json.dumps(["channel_post"])
    })

    known = {(x["chat_id"], x["message_id"]) for x in state.get("pending", [])}
    for update in updates:
        state["offset"] = max(int(state.get("offset", 0)), int(update["update_id"]) + 1)
        message = update.get("channel_post")
        if not message:
            continue
        chat = message.get("chat", {})
        username = ("@" + chat.get("username", "")).lower()
        if username != SOURCE_CHANNEL.lower():
            continue
        key = (str(chat.get("id")), int(message["message_id"]))
        if key in known:
            continue
        state.setdefault("pending", []).append({
            "chat_id": str(chat.get("id")),
            "message_id": int(message["message_id"]),
            "text": message.get("text") or message.get("caption") or "",
            "has_media": any(k in message for k in (
                "photo", "video", "animation", "document", "audio",
                "voice", "video_note"
            ))
        })
        known.add(key)

    # Publish only one source post per scheduled run; retain the rest in order.
    if state.get("pending"):
        item = state["pending"][0]
        caption = clean_text(item.get("text", ""))
        try:
            if item.get("has_media"):
                api("copyMessage", {
                    "chat_id": DEST_CHANNEL,
                    "from_chat_id": item["chat_id"],
                    "message_id": item["message_id"],
                    "caption": caption[:1024]
                })
            else:
                api("sendMessage", {
                    "chat_id": DEST_CHANNEL,
                    "text": caption[:4096],
                    "disable_web_page_preview": "true"
                })
            state["pending"].pop(0)
            print(f"Published source message {item['message_id']}")
        except Exception as exc:
            print(f"Publish failed; item kept for retry: {exc}")
    else:
        print("No new source posts.")

    save_state(state)

if __name__ == "__main__":
    main()
