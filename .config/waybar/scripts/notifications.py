#!/usr/bin/env python3
"""Dunst status and notification history for Waybar and Rofi."""

import html
from html.parser import HTMLParser
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys


def dunst(*args):
    return subprocess.run(
        ["dunstctl", *args], check=True, capture_output=True, text=True, timeout=5
    ).stdout.strip()


class NotificationText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)

    def handle_starttag(self, tag, attrs):
        if tag in ("br", "p", "div"):
            self.parts.append("\n")


def plain_text(value):
    if not isinstance(value, str):
        raise ValueError("通知文本格式无效")
    parser = NotificationText()
    parser.feed(value)
    parser.close()
    text = "".join(parser.parts)
    return "".join(c if c.isprintable() or c in "\n\t" else " " for c in text).strip()


def parse_history_items(raw):
    payload = json.loads(raw)
    if payload.get("type") != "aa{sv}" or len(payload["data"]) != 1:
        raise ValueError("不支持此 Dunst 历史记录格式")
    notifications = payload["data"][0]
    if not isinstance(notifications, list):
        raise ValueError("Dunst 历史记录无效")
    result = []
    occurrences = {}
    for item in notifications:
        text = tuple(plain_text(item.get(key, {}).get("data", "")) for key in
                     ("appname", "summary", "body"))
        notification_id = item.get("id", {}).get("data")
        if notification_id is None:
            digest = hashlib.sha256("\0".join(text).encode()).hexdigest()
            occurrences[digest] = occurrences.get(digest, 0) + 1
            key = f"content:{digest}:{occurrences[digest]}"
        else:
            key = f"id:{notification_id}"
        result.append((key, *text))
    return result


def parse_history(raw):
    return [item[1:] for item in parse_history_items(raw)]


def state_path():
    root = Path(os.environ.get(
        "XDG_STATE_HOME", Path.home() / ".local" / "state"
    ))
    return root / "waybar-notifications.json"


def load_state():
    try:
        payload = json.loads(state_path().read_text())
        known = {str(value) for value in payload.get("known", [])}
        unread = {str(value) for value in payload.get("unread", [])}
        return known, unread & known
    except (OSError, ValueError, TypeError, AttributeError):
        return set(), set()


def save_state(known, unread):
    target = state_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(f".{target.name}.{os.getpid()}.tmp")
    temporary.write_text(json.dumps({
        "known": sorted(known), "unread": sorted(unread),
    }))
    temporary.replace(target)


def sync_state(items, known, unread):
    current = {item[0] for item in items}
    unread = (unread & current) | (current - known)
    return current, unread


def status():
    paused = dunst("is-paused")
    if paused not in ("true", "false"):
        raise ValueError("Dunst 勿扰状态无效")
    waiting = int(dunst("count", "waiting"))
    if waiting < 0:
        raise ValueError("通知数量无效")
    known, unread = load_state()
    history = int(dunst("count", "history"))
    if history < 0:
        raise ValueError("通知数量无效")
    if paused == "false":
        items = parse_history_items(dunst("history"))
        known, unread = sync_state(items, known, unread)
        save_state(known, unread)
    icon = "\uf1f6" if paused == "true" else "\uf0f3"
    return {
        "text": f"{icon} {len(unread)}",
        "class": ["paused" if paused == "true" else "normal",
                  "has-unread" if unread else "all-read"],
        "tooltip": (
            f"勿扰模式：{'已开启' if paused == 'true' else '已关闭'}\n"
            f"未读通知：{len(unread)} 条\n历史通知：{history} 条\n待显示：{waiting} 条"
        ),
    }


def message(text):
    # Rofi's error dialog uses Pango markup; notification content is untrusted.
    subprocess.run([
        "rofi", "-e", html.escape(text), "-markup", "-theme-str",
        "error-message { text-color: #ffffffff; } "
        "textbox { text-color: #ffffffff; }",
    ], check=False)


def show_history():
    items = parse_history_items(dunst("history"))
    if not items:
        message("暂无历史通知")
        return
    known, unread = load_state()
    if dunst("is-paused") == "false":
        known, unread = sync_state(items, known, unread)
        save_state(known, unread)
    rows = [
        " ".join(f"{app or '未知应用'}：{summary or body or '（无内容）'}".split())
        + ("\0urgent\x1ftrue" if key in unread else "")
        for key, app, summary, body in items
    ]
    result = subprocess.run(
        ["rofi", "-dmenu", "-i", "-no-custom", "-no-markup-rows",
         "-format", "i", "-p", "通知历史"],
        input="\n".join(rows) + "\n", capture_output=True, text=True, check=False,
    )
    if result.returncode == 1:
        return
    result.check_returncode()
    index = int(result.stdout.strip())
    if not 0 <= index < len(items):
        raise ValueError("所选通知无效")
    key, app, summary, body = items[index]
    unread.discard(key)
    known.add(key)
    save_state(known, unread)
    # Read details without unpausing Dunst or replaying an old notification.
    message(f"{app}\n{summary}\n\n{body}".strip())


def main():
    action = sys.argv[1] if len(sys.argv) == 2 else ""
    if action not in ("status", "toggle", "history"):
        print("用法：notifications.py status|toggle|history", file=sys.stderr)
        return 2
    try:
        if action == "status":
            print(json.dumps(status()))
        elif action == "toggle":
            dunst("set-paused", "toggle")
        else:
            show_history()
    except (OSError, subprocess.SubprocessError, ValueError, KeyError,
            TypeError, AttributeError) as error:
        print(f"通知服务错误：{error}", file=sys.stderr)
        if action == "status":
            print(json.dumps({
                "text": "\uf071", "class": "error",
                "tooltip": "通知服务暂不可用",
            }))
            return 0
        try:
            message("通知服务暂不可用")
        except OSError:
            pass
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
