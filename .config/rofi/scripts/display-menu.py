#!/usr/bin/env python3
"""Temporary Hyprland display profiles with a timed, fail-safe confirmation."""

import fcntl
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time


MODES = ("取消", "扩展屏幕", "镜像屏幕", "仅内置屏幕", "仅外接屏幕")
POSITIONS = {"外屏在右侧": "right", "外屏在左侧": "left",
             "外屏在上方": "up", "外屏在下方": "down"}
CONFIRM_SECONDS = 15


def hyprctl(*args):
    result = subprocess.run(
        ["hyprctl", *args], text=True, capture_output=True, check=True, timeout=5
    )
    return result.stdout.strip()


def monitors():
    outputs = json.loads(hyprctl("-j", "monitors", "all"))
    if not isinstance(outputs, list) or not outputs:
        raise ValueError("没有检测到显示器。")
    for output in outputs:
        # Output names become monitor-rule fields, never shell commands.
        if not re.fullmatch(r"[A-Za-z0-9_.:-]+", output.get("name", "")):
            raise ValueError("无法识别显示器名称。")
    return outputs


def internal(output):
    return output["name"].startswith(("eDP-", "LVDS-", "DSI-"))


def active(output):
    return not output.get("disabled", False)


def choose(prompt, choices, timeout=None):
    try:
        result = subprocess.run(
            ["rofi", "-dmenu", "-i", "-no-custom", "-no-sort", "-selected-row", "0",
             "-p", prompt, "-theme-str",
             "window { width: 460px; } listview { lines: 5; fixed-height: false; }"],
            input="\n".join(choices) + "\n", text=True, capture_output=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return None
    answer = result.stdout.strip()
    return answer if result.returncode == 0 and answer in choices else None


def notify(message):
    print(message, file=sys.stderr)
    try:
        subprocess.run(["notify-send", "显示模式", message], timeout=3, check=False)
    except (OSError, subprocess.SubprocessError):
        pass


def rule(output, position=None, mirror=None):
    enabled = active(output) and output.get("width", 0) > 0
    mode = (f'{output["width"]}x{output["height"]}@{output["refreshRate"]:.5f}'
            if enabled else "preferred")
    scale = output.get("scale", 1) if enabled else 1
    transform = output.get("transform", 0) if enabled else 0
    if position is None:
        position = f'{output.get("x", 0)}x{output.get("y", 0)}'
    value = f'{output["name"]},{mode},{position},{scale},transform,{transform}'
    if mirror:
        value += f",mirror,{mirror}"
    return value


def logical_size(output):
    if active(output) and output.get("width", 0) > 0:
        width, height = output["width"], output["height"]
        if output.get("transform", 0) % 2:
            width, height = height, width
        scale = output.get("scale", 1)
        return round(width / scale), round(height / scale)
    modes = output.get("availableModes", [])
    match = re.match(r"(\d+)x(\d+)", modes[0]) if modes else None
    if not match:
        raise ValueError("无法确定显示器尺寸，请先使用默认配置启用屏幕。")
    return int(match[1]), int(match[2])


def plan(outputs, mode, position="right"):
    builtins = [m for m in outputs if internal(m)]
    externals = [m for m in outputs if not internal(m)]
    if mode not in MODES[1:]:
        raise ValueError("未知显示模式。")
    if position not in POSITIONS.values():
        raise ValueError("未知屏幕排列方向。")
    if mode != "仅外接屏幕" and not builtins:
        raise ValueError("没有检测到内置屏幕，无法使用此模式。")
    if mode != "仅内置屏幕" and not externals:
        raise ValueError("尚未连接外接显示器，请连接后再试。")

    primary = builtins[0] if builtins else None
    if mode == "仅内置屏幕":
        targets = [primary]
    elif mode == "仅外接屏幕":
        targets = externals
    else:
        targets = [primary, *externals]

    enable = []
    x = y = 0
    # Only extended mode exposes placement; external-only remains horizontal.
    direction = position if mode == "扩展屏幕" else "right"
    for index, output in enumerate(targets):
        mirror = primary["name"] if mode == "镜像屏幕" and output is not primary else None
        if index and not mirror:
            if direction in ("right", "down"):
                width, height = logical_size(targets[index - 1])
                x += width if direction == "right" else 0
                y += height if direction == "down" else 0
            else:
                width, height = logical_size(output)
                x -= width if direction == "left" else 0
                y -= height if direction == "up" else 0
        enable.append(rule(output, "0x0" if mirror else f"{x}x{y}", mirror))
    names = {m["name"] for m in targets}
    disable = [f'{m["name"]},disable' for m in outputs if m["name"] not in names]
    return enable, disable, names


def set_rule(value):
    reply = hyprctl("keyword", "monitor", value)
    if reply.lower() != "ok":
        raise RuntimeError(f"显示器设置失败：{reply}")


def wait_enabled(names):
    deadline = time.monotonic() + 3
    while True:
        enabled = {m["name"] for m in monitors() if active(m)}
        if names <= enabled:
            return
        if time.monotonic() >= deadline:
            raise RuntimeError("目标屏幕未成功启用，已取消切换。")
        time.sleep(0.15)


def restore(snapshot):
    """Restore available outputs; never disable the last usable display."""
    connected = {m["name"] for m in monitors()}
    previous = [m for m in snapshot if m["name"] in connected and active(m)]
    errors = []
    for output in sorted(previous, key=lambda m: m.get("mirrorOf", "none") != "none"):
        mirror = output.get("mirrorOf", "none")
        if mirror not in {m["name"] for m in previous}:
            mirror = None
        try:
            set_rule(rule(output, mirror=mirror))
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
            errors.append(str(error))
    now = monitors()
    restored = {m["name"] for m in previous} & {m["name"] for m in now if active(m)}
    if not restored:
        # The original external display may have been unplugged during the dialog.
        fallback = next((m for m in now if internal(m)), now[0])
        set_rule(f'{fallback["name"]},preferred,0x0,1')
        wait_enabled({fallback["name"]})
    else:
        for output in snapshot:
            if output["name"] in connected and not active(output):
                set_rule(f'{output["name"]},disable')
    if errors:
        notify("部分原显示参数未能恢复；已保留可用屏幕。可按 Super + Shift + R 恢复配置。")


def switch(outputs, mode, position="right"):
    enable, disable, names = plan(outputs, mode, position)
    confirmed = False
    try:
        # Enable and verify destinations BEFORE turning off any existing screen.
        for value in enable:
            set_rule(value)
        wait_enabled(names)
        for value in disable:
            set_rule(value)
        wait_enabled(names)
        answer = choose(
            f"保留此设置？{CONFIRM_SECONDS} 秒内确认，否则恢复",
            ("恢复原设置", "保留此设置"), timeout=CONFIRM_SECONDS,
        )
        if answer == "保留此设置":
            wait_enabled(names)
            confirmed = True
    finally:
        if not confirmed:
            restore(outputs)
    label = mode
    if mode == "扩展屏幕":
        label += " · " + next(name for name, value in POSITIONS.items() if value == position)
    notify(f"已切换：{label}" if confirmed else "已恢复原显示设置。")


def show_menu():
    mode = choose("显示模式", MODES)
    if not mode or mode == "取消":
        return
    position = "right"
    if mode == "扩展屏幕":
        answer = choose("外屏位置（相对内屏）", ("取消", *POSITIONS))
        if answer not in POSITIONS:
            return
        position = POSITIONS[answer]
    # Query after both menus close, so hotplug while choosing is safe.
    switch(monitors(), mode, position)


def interrupted(_signum, _frame):
    raise KeyboardInterrupt


def main():
    # Prevent two menu instances from taking conflicting snapshots.
    directory = Path(os.environ.get("XDG_RUNTIME_DIR") or Path.home() / ".cache")
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / "hypr-display-menu.lock").open("w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return 0
        signal.signal(signal.SIGTERM, interrupted)
        signal.signal(signal.SIGINT, interrupted)
        try:
            show_menu()
        except KeyboardInterrupt:
            return 0
        except (OSError, ValueError, KeyError, RuntimeError, subprocess.SubprocessError) as error:
            notify(f"切换失败：{error}")
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
