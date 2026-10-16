import copy
import importlib.util
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "display_menu", ROOT / ".config/rofi/scripts/display-menu.py"
)
menu = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(menu)


def output(name, **changes):
    return {
        "name": name, "width": 1920, "height": 1200, "refreshRate": 60.003,
        "scale": 1, "transform": 0, "x": 0, "y": 0, "disabled": False,
        "mirrorOf": "none", "availableModes": ["1920x1200@60.00Hz"], **changes,
    }


class DisplayPlanTests(unittest.TestCase):
    def setUp(self):
        self.outputs = [output("eDP-1"), output("HDMI-A-1", x=1920)]

    def test_extend_places_external_to_right_and_removes_mirroring(self):
        self.outputs[1]["mirrorOf"] = "eDP-1"
        enable, disable, names = menu.plan(self.outputs, "扩展屏幕")
        self.assertIn(",1920x0,1,transform,0", enable[1])
        self.assertTrue(all("mirror" not in rule for rule in enable))
        self.assertEqual(disable, [])
        self.assertEqual(names, {"eDP-1", "HDMI-A-1"})

    def test_four_positions_use_correct_screen_size(self):
        self.outputs[1].update(width=2560, height=1440)
        for direction, position in (
            ("right", "1920x0"), ("left", "-2560x0"),
            ("up", "0x-1440"), ("down", "0x1200"),
        ):
            with self.subTest(direction=direction):
                enable, disable, names = menu.plan(self.outputs, "扩展屏幕", direction)
                self.assertIn(",0x0,", enable[0])
                self.assertIn(f",{position},", enable[1])
                self.assertEqual(disable, [])
                self.assertEqual(names, {"eDP-1", "HDMI-A-1"})

    def test_multiple_externals_form_nonoverlapping_chains(self):
        self.outputs[1].update(width=2560, height=1440)
        self.outputs.append(output("DP-2", width=1280, height=720))
        for direction, positions in (
            ("right", ("1920x0", "4480x0")),
            ("left", ("-2560x0", "-3840x0")),
            ("up", ("0x-1440", "0x-2160")),
            ("down", ("0x1200", "0x2640")),
        ):
            with self.subTest(direction=direction):
                enable, _, _ = menu.plan(self.outputs, "扩展屏幕", direction)
                for rule, position in zip(enable[1:], positions):
                    self.assertIn(f",{position},", rule)

    def test_vertical_layout_accounts_for_scale_and_rotation(self):
        self.outputs[0].update(width=3840, height=2160, scale=2, transform=1)
        self.outputs[1].update(width=2560, height=1440, scale=2)
        above, _, _ = menu.plan(self.outputs, "扩展屏幕", "up")
        below, _, _ = menu.plan(self.outputs, "扩展屏幕", "down")
        self.assertIn(",0x-720,", above[1])
        self.assertIn(",0x1920,", below[1])

    def test_disabled_external_size_comes_from_preferred_mode(self):
        self.outputs[1].update(disabled=True, width=0, height=0,
                               availableModes=["2560x1440@60.00Hz"])
        enable, _, _ = menu.plan(self.outputs, "扩展屏幕", "up")
        self.assertIn(",preferred,0x-1440,1,", enable[1])

    def test_unknown_position_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "排列方向"):
            menu.plan(self.outputs, "扩展屏幕", "left; reboot")

    def test_mirror_uses_internal_as_source(self):
        enable, disable, _ = menu.plan(self.outputs, "镜像屏幕")
        self.assertNotIn("mirror", enable[0])
        self.assertTrue(enable[1].endswith(",mirror,eDP-1"))
        self.assertEqual(disable, [])

    def test_internal_only_never_disables_internal(self):
        enable, disable, names = menu.plan(self.outputs, "仅内置屏幕")
        self.assertEqual(names, {"eDP-1"})
        self.assertEqual(len(enable), 1)
        self.assertEqual(disable, ["HDMI-A-1,disable"])

    def test_external_only_enables_all_externals_before_disabling_internal(self):
        self.outputs.append(output("DP-2"))
        enable, disable, names = menu.plan(self.outputs, "仅外接屏幕")
        self.assertEqual(names, {"HDMI-A-1", "DP-2"})
        self.assertTrue(enable[0].startswith("HDMI-A-1,"))
        self.assertIn(",1920x0,", enable[1])
        self.assertEqual(disable, ["eDP-1,disable"])

    def test_no_external_is_rejected_without_issuing_commands(self):
        for mode in ("扩展屏幕", "镜像屏幕", "仅外接屏幕"):
            with self.subTest(mode=mode), patch.object(menu, "set_rule") as setter:
                with self.assertRaisesRegex(ValueError, "尚未连接"):
                    menu.switch([self.outputs[0]], mode)
                setter.assert_not_called()

    def test_desktop_without_internal_can_use_external_only(self):
        self.assertEqual(menu.plan([self.outputs[1]], "仅外接屏幕")[2], {"HDMI-A-1"})
        with self.assertRaisesRegex(ValueError, "内置"):
            menu.plan([self.outputs[1]], "镜像屏幕")

    def test_disabled_internal_is_reenabled_using_preferred_mode(self):
        self.outputs[0].update(disabled=True, width=0, height=0)
        enable, _, _ = menu.plan(self.outputs, "仅内置屏幕")
        self.assertEqual(enable, ["eDP-1,preferred,0x0,1,transform,0"])

    def test_scaled_rotated_width_is_used_for_layout(self):
        self.outputs[0].update(width=3840, height=2160, scale=2, transform=1)
        enable, _, _ = menu.plan(self.outputs, "扩展屏幕")
        self.assertIn(",1080x0,", enable[1])

    def test_plan_does_not_mutate_snapshot(self):
        before = copy.deepcopy(self.outputs)
        menu.plan(self.outputs, "镜像屏幕")
        self.assertEqual(before, self.outputs)


class DisplaySafetyTests(unittest.TestCase):
    def setUp(self):
        self.outputs = [output("eDP-1"), output("HDMI-A-1", x=1920)]

    def test_cancel_timeout_and_invalid_confirmation_restore_snapshot(self):
        for reply in (None, "恢复原设置", "保留此设置; reboot"):
            with self.subTest(reply=reply), \
                 patch.object(menu, "set_rule"), patch.object(menu, "wait_enabled"), \
                 patch.object(menu, "choose", return_value=reply) as choose, \
                 patch.object(menu, "restore") as restore, patch.object(menu, "notify"):
                menu.switch(self.outputs, "仅外接屏幕")
                restore.assert_called_once_with(self.outputs)
                self.assertEqual(choose.call_args.kwargs["timeout"], 15)

    def test_confirmation_keeps_settings_and_enable_precedes_disable(self):
        events = []
        with patch.object(menu, "set_rule", side_effect=lambda v: events.append(v)), \
             patch.object(menu, "wait_enabled", side_effect=lambda n: events.append(n)), \
             patch.object(menu, "choose", return_value="保留此设置"), \
             patch.object(menu, "restore") as restore, patch.object(menu, "notify"):
            menu.switch(self.outputs, "仅外接屏幕")
        self.assertTrue(events[0].startswith("HDMI-A-1,"))
        self.assertEqual(events[1], {"HDMI-A-1"})
        self.assertEqual(events[2], "eDP-1,disable")
        restore.assert_not_called()

    def test_failed_destination_check_never_disables_internal(self):
        with patch.object(menu, "set_rule") as setter, \
             patch.object(menu, "wait_enabled", side_effect=RuntimeError("not ready")), \
             patch.object(menu, "restore") as restore:
            with self.assertRaises(RuntimeError):
                menu.switch(self.outputs, "仅外接屏幕")
        self.assertTrue(all("disable" not in c.args[0] for c in setter.call_args_list))
        restore.assert_called_once_with(self.outputs)

    def test_unplug_at_confirmation_still_rolls_back(self):
        with patch.object(menu, "set_rule"), \
             patch.object(menu, "wait_enabled", side_effect=[None, None, RuntimeError("unplugged")]), \
             patch.object(menu, "choose", return_value="保留此设置"), \
             patch.object(menu, "restore") as restore:
            with self.assertRaises(RuntimeError):
                menu.switch(self.outputs, "仅外接屏幕")
        restore.assert_called_once_with(self.outputs)

    def test_keyboard_interrupt_and_backend_failure_restore(self):
        for error in (KeyboardInterrupt(), RuntimeError("backend failed")):
            with self.subTest(error=error), \
                 patch.object(menu, "set_rule", side_effect=error), \
                 patch.object(menu, "restore") as restore:
                with self.assertRaises(type(error)):
                    menu.switch(self.outputs, "镜像屏幕")
                restore.assert_called_once_with(self.outputs)

    def test_restore_preserves_mode_scale_transform_and_mirror(self):
        self.outputs[0].update(scale=1.25, transform=2, x=-1536)
        self.outputs[1]["mirrorOf"] = "eDP-1"
        with patch.object(menu, "monitors", return_value=self.outputs), \
             patch.object(menu, "set_rule") as setter:
            menu.restore(self.outputs)
        self.assertIn(",-1536x0,1.25,transform,2", setter.call_args_list[0].args[0])
        self.assertTrue(setter.call_args_list[1].args[0].endswith(",mirror,eDP-1"))

    def test_unplugged_original_external_falls_back_to_internal(self):
        self.outputs[0]["disabled"] = True
        with patch.object(menu, "monitors", return_value=[self.outputs[0]]), \
             patch.object(menu, "set_rule") as setter, patch.object(menu, "wait_enabled"):
            menu.restore(self.outputs)
        setter.assert_called_once_with("eDP-1,preferred,0x0,1")

    def test_hyprctl_text_errors_are_not_treated_as_success(self):
        with patch.object(menu, "hyprctl", return_value="invalid monitor rule"):
            with self.assertRaises(RuntimeError):
                menu.set_rule("eDP-1,preferred,0x0,1")

    def test_rofi_timeout_and_unknown_input_are_cancellation(self):
        with patch.object(menu.subprocess, "run", side_effect=subprocess.TimeoutExpired("rofi", 15)):
            self.assertIsNone(menu.choose("确认", ("恢复", "保留"), timeout=15))
        result = subprocess.CompletedProcess([], 0, stdout="unknown\n")
        with patch.object(menu.subprocess, "run", return_value=result) as run:
            self.assertIsNone(menu.choose("显示模式", menu.MODES))
        self.assertIn("-no-custom", run.call_args.args[0])
        self.assertTrue(run.call_args.kwargs["input"].startswith("取消\n"))

    def test_wait_enabled_rejects_disabled_destination(self):
        disabled = output("HDMI-A-1", disabled=True)
        with patch.object(menu, "monitors", return_value=[disabled]), \
             patch.object(menu.time, "monotonic", side_effect=[0, 4]):
            with self.assertRaises(RuntimeError):
                menu.wait_enabled({"HDMI-A-1"})

    def test_monitor_names_cannot_inject_rule_fields(self):
        with patch.object(menu, "hyprctl", return_value='[{"name":"DP-1,disable"}]'):
            with self.assertRaises(ValueError):
                menu.monitors()

    def test_super_p_binding_points_to_helper(self):
        config = (ROOT / ".config/hypr/hyprland.conf").read_text()
        self.assertIn("bind = $mod, P, exec, python3 ~/.config/rofi/scripts/display-menu.py", config)
        self.assertNotIn("bind = $mod, P, pseudo", config)

    def test_cross_monitor_bindings_do_not_replace_window_controls(self):
        config = (ROOT / ".config/hypr/hyprland.conf").read_text()
        for key, direction in (("Left", "l"), ("Right", "r"), ("Up", "u"), ("Down", "d")):
            self.assertEqual(config.count(f"bind = $mod, {key}, focusmonitor, {direction}"), 1)
            self.assertEqual(config.count(f"bind = $mod SHIFT, {key}, movewindow, mon:{direction}"), 1)
        for key, direction in (("H", "l"), ("J", "d"), ("K", "u"), ("L", "r")):
            self.assertIn(f"bind = $mod SHIFT, {key}, movewindow, {direction}", config)

    def test_cancel_in_position_menu_does_not_touch_displays(self):
        for reply in (None, "取消", "unknown"):
            with self.subTest(reply=reply), \
                 patch.object(menu, "choose", side_effect=["扩展屏幕", reply]), \
                 patch.object(menu, "monitors") as monitors, \
                 patch.object(menu, "switch") as switch:
                menu.show_menu()
                monitors.assert_not_called()
                switch.assert_not_called()

    def test_position_menu_dispatches_all_four_choices(self):
        for label, direction in menu.POSITIONS.items():
            with self.subTest(label=label), \
                 patch.object(menu, "choose", side_effect=["扩展屏幕", label]) as choose, \
                 patch.object(menu, "monitors", return_value=self.outputs), \
                 patch.object(menu, "switch") as switch:
                menu.show_menu()
                switch.assert_called_once_with(self.outputs, "扩展屏幕", direction)
                self.assertEqual(choose.call_args.args[1][0], "取消")

    def test_other_profiles_skip_position_menu(self):
        for mode in ("镜像屏幕", "仅内置屏幕", "仅外接屏幕"):
            with self.subTest(mode=mode), patch.object(menu, "choose", return_value=mode) as choose, \
                 patch.object(menu, "monitors", return_value=self.outputs), \
                 patch.object(menu, "switch") as switch:
                menu.show_menu()
                self.assertEqual(choose.call_count, 1)
                switch.assert_called_once_with(self.outputs, mode, "right")

    def test_cancel_at_first_menu_does_not_touch_displays(self):
        with patch.object(menu, "choose", return_value="取消"), \
             patch.object(menu, "monitors") as monitors, patch.object(menu, "switch") as switch:
            menu.show_menu()
            monitors.assert_not_called()
            switch.assert_not_called()

    def test_new_placement_keeps_timed_rollback(self):
        with patch.object(menu, "set_rule") as setter, patch.object(menu, "wait_enabled"), \
             patch.object(menu, "choose", return_value=None) as choose, \
             patch.object(menu, "restore") as restore, patch.object(menu, "notify"):
            menu.switch(self.outputs, "扩展屏幕", "up")
            self.assertIn(",0x-1200,", setter.call_args_list[1].args[0])
            restore.assert_called_once_with(self.outputs)
            self.assertEqual(choose.call_args.kwargs["timeout"], 15)


if __name__ == "__main__":
    unittest.main()
