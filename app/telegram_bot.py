"""Optional Telegram channel using long polling (standard library only).

Enabled only when TELEGRAM_BOT_TOKEN is set. Each Telegram chat id becomes one agent session.
"""
from __future__ import annotations

import json
import sys
import threading
import time
import urllib.parse
import urllib.request


def _api(token: str, method: str, params: dict, timeout: float = 40.0):
    url = f"https://api.telegram.org/bot{token}/{method}"
    data = urllib.parse.urlencode(params).encode()
    with urllib.request.urlopen(urllib.request.Request(url, data=data), timeout=timeout) as resp:
        return json.loads(resp.read())


def poll_loop(agent, token: str) -> None:
    offset = None
    print("[telegram] long polling started", flush=True)
    while True:
        try:
            params = {"timeout": 30}
            if offset is not None:
                params["offset"] = offset
            updates = _api(token, "getUpdates", params, timeout=45).get("result", [])
        except Exception as e:
            sys.stderr.write(f"[telegram] getUpdates failed: {type(e).__name__}\n")
            time.sleep(5)
            continue
        for upd in updates:
            offset = upd["update_id"] + 1
            msg = upd.get("message") or {}
            chat = msg.get("chat") or {}
            text = msg.get("text")
            if not text or "id" not in chat:
                continue
            if text.startswith("/start"):
                text = "Hello"
            reply = agent.handle(f"tg-{chat['id']}", text, channel="telegram")
            try:
                _api(token, "sendMessage", {"chat_id": chat["id"], "text": reply.text})
            except Exception as e:
                sys.stderr.write(f"[telegram] sendMessage failed: {type(e).__name__}\n")


def start_in_background(agent, token: str) -> None:
    threading.Thread(target=poll_loop, args=(agent, token), daemon=True).start()
