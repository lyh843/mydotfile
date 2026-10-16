import json
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]


class WorkspaceSplitTests(unittest.TestCase):
    def setUp(self):
        self.config = (ROOT / ".config/hypr/hyprland.conf").read_text()
        self.bar = json.loads((ROOT / ".config/waybar/config.jsonc").read_text())

    def test_each_workspace_is_bound_once_to_correct_monitor(self):
        rules = re.findall(r"^workspace = (\d+), monitor:([^,\n]+)(.*)$", self.config, re.M)
        self.assertEqual(len(rules), 10)
        self.assertEqual({int(number) for number, _, _ in rules}, set(range(1, 11)))
        for number, monitor, _ in rules:
            self.assertEqual(monitor, "eDP-1" if int(number) <= 5 else "DP-1")

    def test_defaults_are_one_per_monitor(self):
        defaults = re.findall(r"^workspace = (\d+), monitor:([^,\n]+), default:true$", self.config, re.M)
        self.assertEqual(defaults, [("1", "eDP-1"), ("6", "DP-1")])

    def test_all_ten_workspaces_have_switch_and_move_bindings(self):
        for number in range(1, 11):
            key = str(number % 10)
            for modifier, dispatcher in (("$mod", "workspace"), ("$mod SHIFT", "movetoworkspace")):
                binding = f"bind = {modifier}, {key}, {dispatcher}, {number}"
                self.assertEqual(self.config.splitlines().count(binding), 1)

    def test_wheel_stays_on_current_monitor_including_empty_workspaces(self):
        self.assertIn("bind = $mod, mouse_down, workspace, r+1", self.config)
        self.assertIn("bind = $mod, mouse_up, workspace, r-1", self.config)
        self.assertNotIn("workspace, e+1", self.config)
        self.assertNotIn("workspace, e-1", self.config)

    def test_bar_shows_only_local_workspace_group_with_empty_slots(self):
        workspaces = self.bar["hyprland/workspaces"]
        self.assertIs(workspaces["all-outputs"], False)
        self.assertIs(workspaces["move-to-monitor"], False)
        self.assertEqual(workspaces["persistent-workspaces"], {
            "eDP-1": [1, 2, 3, 4, 5], "DP-1": [6, 7, 8, 9, 10],
        })


if __name__ == "__main__":
    unittest.main()
