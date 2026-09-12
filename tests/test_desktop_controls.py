import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
POWER = ROOT / ".config/rofi/scripts/power-menu.sh"
SPEC = importlib.util.spec_from_file_location(
    "notifications", ROOT / ".config/waybar/scripts/notifications.py"
)
notifications = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(notifications)


def history_payload(items):
    return json.dumps({
        "type": "aa{sv}",
        "data": [[{
            key: {"type": "s", "data": value}
            for key, value in zip(("appname", "summary", "body"), item)
        } for item in items]],
    })


class PowerMenuTests(unittest.TestCase):
    def run_menu(self, replies, command_status=0):
        # PATH contains only stubs: these tests cannot reach real power commands.
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            log = directory / "calls.jsonl"
            stub = f"#!{sys.executable}\n" + """
import json, os, pathlib, sys
log = pathlib.Path(os.environ["COMMAND_LOG"])
calls = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
name = pathlib.Path(sys.argv[0]).name
stdin = sys.stdin.read()
with log.open("a") as output:
    output.write(json.dumps({"command": name, "args": sys.argv[1:], "input": stdin}) + "\\n")
if name == "rofi":
    index = sum(call["command"] == "rofi" for call in calls)
    reply, code = json.loads(os.environ["MENU_REPLIES"])[index]
    print(reply)
    sys.exit(code)
sys.exit(int(os.environ["COMMAND_STATUS"]))
"""
            for command in ("rofi", "hyprlock", "hyprctl", "systemctl"):
                target = directory / command
                target.write_text(stub)
                target.chmod(0o755)
            result = subprocess.run(
                ["/bin/sh", str(POWER)], input="", text=True, capture_output=True,
                env={
                    **os.environ, "PATH": str(directory), "COMMAND_LOG": str(log),
                    "MENU_REPLIES": json.dumps(replies),
                    "COMMAND_STATUS": str(command_status),
                },
            )
            calls = [json.loads(line) for line in log.read_text().splitlines()]
            for call in calls:
                if call["command"] == "rofi":
                    self.assertEqual(call["input"].splitlines()[0], "Cancel")
                    self.assertIn("-no-custom", call["args"])
            return result, calls

    def test_cancel_unknown_and_command_like_input_are_inert(self):
        for reply, code in (("", 1), ("Cancel", 0), ("Unknown", 0),
                            ("Restart; systemctl poweroff", 0)):
            with self.subTest(reply=reply):
                result, calls = self.run_menu([(reply, code)])
                self.assertEqual(result.returncode, 0)
                self.assertEqual([c["command"] for c in calls], ["rofi"])

    def test_destructive_actions_require_exact_confirmation(self):
        for action in ("Log out", "Restart", "Shut down"):
            for confirmation, code in (("Cancel", 0), ("", 1), ("Confirm; reboot", 0)):
                with self.subTest(action=action, confirmation=confirmation):
                    result, calls = self.run_menu([(action, 0), (confirmation, code)])
                    self.assertEqual(result.returncode, 0)
                    self.assertTrue(all(c["command"] == "rofi" for c in calls))

    def test_confirmed_actions_dispatch_only_expected_commands(self):
        actions = {
            "Log out": ("hyprctl", ["dispatch", "exit"]),
            "Restart": ("systemctl", ["reboot"]),
            "Shut down": ("systemctl", ["poweroff"]),
        }
        for action, (command, args) in actions.items():
            with self.subTest(action=action):
                result, calls = self.run_menu([(action, 0), ("Confirm", 0)])
                self.assertEqual(result.returncode, 0)
                self.assertEqual(len(calls), 3)
                self.assertEqual((calls[-1]["command"], calls[-1]["args"]), (command, args))

    def test_lock_and_sleep_need_no_extra_confirmation(self):
        for action, command, args in (
            ("Lock", "hyprlock", []), ("Sleep", "systemctl", ["suspend"])
        ):
            with self.subTest(action=action):
                result, calls = self.run_menu([(action, 0)])
                self.assertEqual(result.returncode, 0)
                self.assertEqual(len(calls), 2)
                self.assertEqual((calls[-1]["command"], calls[-1]["args"]), (command, args))

    def test_backend_failure_is_not_reported_as_success(self):
        result, _ = self.run_menu([("Restart", 0), ("Confirm", 0)], command_status=9)
        self.assertEqual(result.returncode, 9)


class NotificationTests(unittest.TestCase):
    def test_status_and_paused_state(self):
        for paused, expected in (("false", "normal"), ("true", "paused")):
            with self.subTest(paused=paused):
                with patch.object(notifications, "dunst", side_effect=[paused, "20", "3"]):
                    state = notifications.status()
                self.assertEqual(state["class"], expected)
                self.assertIn("20", state["text"])
                self.assertIn("Waiting: 3", state["tooltip"])

    def test_invalid_status_is_rejected(self):
        for values in (["unknown"], ["false", "-1", "0"], ["true", "bad"]):
            with self.subTest(values=values):
                with patch.object(notifications, "dunst", side_effect=values):
                    with self.assertRaises(ValueError):
                        notifications.status()

    def test_history_sanitizes_markup_and_rofi_control_characters(self):
        raw = history_payload([("Mail\x00\x1f", "<b>Subject</b>", "A &amp; B<br>C")])
        parsed = notifications.parse_history(raw)
        self.assertEqual(parsed, [("Mail", "Subject", "A & B\nC")])
        self.assertEqual(notifications.parse_history(history_payload([])), [])

    def test_wrong_history_schema_is_rejected(self):
        for raw in ('{"type":"other","data":[[]]}', '{"type":"aa{sv}","data":[]}'):
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError):
                    notifications.parse_history(raw)

    def test_selection_uses_original_index_without_replaying_notifications(self):
        raw = history_payload([
            ("First", "Same subject", "One"), ("Second", "Same subject", "Two")
        ])
        result = subprocess.CompletedProcess(["rofi"], 0, stdout="1\n")
        with patch.object(notifications, "dunst", return_value=raw) as dunst:
            with patch.object(notifications.subprocess, "run", return_value=result) as run:
                with patch.object(notifications, "message") as message:
                    notifications.show_history()
        dunst.assert_called_once_with("history")
        message.assert_called_once_with("Second\nSame subject\n\nTwo")
        self.assertIn("-format", run.call_args.args[0])
        self.assertEqual(len(run.call_args.kwargs["input"].splitlines()), 2)

    def test_cancel_does_not_open_details(self):
        result = subprocess.CompletedProcess(["rofi"], 1, stdout="")
        with patch.object(notifications, "dunst", return_value=history_payload([("A", "B", "C")])):
            with patch.object(notifications.subprocess, "run", return_value=result):
                with patch.object(notifications, "message") as message:
                    notifications.show_history()
        message.assert_not_called()

    def test_invalid_selection_does_not_use_negative_indices(self):
        for selection in ("-1", "1", "not-an-index"):
            with self.subTest(selection=selection):
                result = subprocess.CompletedProcess(["rofi"], 0, stdout=selection)
                with patch.object(notifications, "dunst", return_value=history_payload([("A", "B", "C")])):
                    with patch.object(notifications.subprocess, "run", return_value=result):
                        with self.assertRaises(ValueError):
                            notifications.show_history()

    def test_empty_history_has_explicit_state(self):
        with patch.object(notifications, "dunst", return_value=history_payload([])):
            with patch.object(notifications, "message") as message:
                notifications.show_history()
        message.assert_called_once_with("No notification history")

    def test_detail_dialog_escapes_markup(self):
        with patch.object(notifications.subprocess, "run") as run:
            notifications.message("<b>Not markup</b> & text")
        args = run.call_args.args[0]
        self.assertEqual(args[2], "&lt;b&gt;Not markup&lt;/b&gt; &amp; text")
        self.assertIn("-markup", args)

    def test_status_error_still_emits_valid_waybar_json(self):
        output = io.StringIO()
        with patch.object(sys, "argv", ["notifications.py", "status"]):
            with patch.object(notifications, "dunst", side_effect=FileNotFoundError("dunstctl")):
                with contextlib.redirect_stdout(output), contextlib.redirect_stderr(io.StringIO()):
                    self.assertEqual(notifications.main(), 0)
        self.assertEqual(json.loads(output.getvalue())["class"], "error")

    def test_toggle_only_changes_pause_state(self):
        with patch.object(sys, "argv", ["notifications.py", "toggle"]):
            with patch.object(notifications, "dunst") as dunst:
                self.assertEqual(notifications.main(), 0)
        dunst.assert_called_once_with("set-paused", "toggle")


class IntegrationTests(unittest.TestCase):
    def test_keep_awake_defaults_and_manual_lock_flow(self):
        bar = json.loads((ROOT / ".config/waybar/config.jsonc").read_text())
        inhibitor = bar["idle_inhibitor"]
        self.assertEqual(inhibitor["timeout"], 30)
        self.assertIs(inhibitor["start-activated"], False)
        self.assertIn("idle_inhibitor", bar["modules-right"])
        idle = (ROOT / ".config/hypr/hypridle.conf").read_text()
        self.assertIn("ignore_wayland_inhibit = false", idle)
        self.assertIn("before_sleep_cmd = loginctl lock-session", idle)
        self.assertIn("lock_cmd = pidof hyprlock || hyprlock", idle)

    def test_osd_and_menu_wiring(self):
        config = (ROOT / ".config/hypr/hyprland.conf").read_text()
        self.assertIn("exec-once = swayosd-server", config)
        self.assertIn("match:namespace ^swayosd$", config)
        self.assertNotIn("bind = $mod SHIFT, E, exit", config)
        hardware = [
            line for line in config.splitlines()
            if line.startswith("bind") and any(key in line for key in
                ("XF86AudioRaise", "XF86AudioLower", "XF86AudioMute",
                 "XF86AudioMicMute", "XF86MonBrightness"))
        ]
        self.assertEqual(len(hardware), 6)
        self.assertTrue(all("swayosd-client" in line for line in hardware))
        with (ROOT / ".config/swayosd/config.toml").open("rb") as stream:
            settings = tomllib.load(stream)["server"]
        self.assertTrue(settings["show_percentage"])
        self.assertEqual(settings["max_volume"], 100)
        subprocess.run(["/bin/sh", "-n", str(POWER)], check=True)


if __name__ == "__main__":
    unittest.main()
