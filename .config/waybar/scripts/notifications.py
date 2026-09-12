#!/usr/bin/env python3
"""Dunst status and notification history for Waybar and Rofi."""

import html
from html.parser import HTMLParser
import json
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
        raise ValueError("Invalid notification text")
    parser = NotificationText()
    parser.feed(value)
    parser.close()
    text = "".join(parser.parts)
    return "".join(c if c.isprintable() or c in "\n\t" else " " for c in text).strip()


def parse_history(raw):
    payload = json.loads(raw)
    if payload.get("type") != "aa{sv}" or len(payload["data"]) != 1:
        raise ValueError("Unsupported Dunst history format")
    notifications = payload["data"][0]
    if not isinstance(notifications, list):
        raise ValueError("Invalid Dunst history")
    return [
        tuple(plain_text(item.get(key, {}).get("data", "")) for key in
              ("appname", "summary", "body"))
        for item in notifications
    ]


def status():
    paused = dunst("is-paused")
    if paused not in ("true", "false"):
        raise ValueError("Invalid Dunst pause state")
    history = int(dunst("count", "history"))
    waiting = int(dunst("count", "waiting"))
    if min(history, waiting) < 0:
        raise ValueError("Invalid notification count")
    icon = "\uf1f6" if paused == "true" else "\uf0f3"
    return {
        "text": f"{icon} {history}",
        "class": "paused" if paused == "true" else "normal",
        "tooltip": (
            f"Do not disturb: {'on' if paused == 'true' else 'off'}\n"
            f"History: {history}\nWaiting: {waiting}"
        ),
    }


def message(text):
    # Rofi's error dialog uses Pango markup; notification content is untrusted.
    subprocess.run(["rofi", "-e", html.escape(text), "-markup"], check=False)


def show_history():
    notifications = parse_history(dunst("history"))
    if not notifications:
        message("No notification history")
        return
    rows = [
        " ".join(f"{app or 'Application'}: {summary or body or '(empty)'}".split())
        for app, summary, body in notifications
    ]
    result = subprocess.run(
        ["rofi", "-dmenu", "-i", "-no-custom", "-no-markup-rows",
         "-format", "i", "-p", "Notifications"],
        input="\n".join(rows) + "\n", capture_output=True, text=True, check=False,
    )
    if result.returncode == 1:
        return
    result.check_returncode()
    index = int(result.stdout.strip())
    if not 0 <= index < len(notifications):
        raise ValueError("Invalid notification selection")
    app, summary, body = notifications[index]
    # Read details without unpausing Dunst or replaying an old notification.
    message(f"{app}\n{summary}\n\n{body}".strip())


def main():
    action = sys.argv[1] if len(sys.argv) == 2 else ""
    if action not in ("status", "toggle", "history"):
        print("Usage: notifications.py status|toggle|history", file=sys.stderr)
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
        print(f"Notifications: {error}", file=sys.stderr)
        if action == "status":
            print(json.dumps({
                "text": "\uf071", "class": "error",
                "tooltip": "Notifications unavailable",
            }))
            return 0
        try:
            message("Notifications unavailable")
        except OSError:
            pass
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
