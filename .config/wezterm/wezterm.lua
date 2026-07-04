local wezterm = require("wezterm")

return {
  font = wezterm.font_with_fallback({
    "JetBrainsMono Nerd Font",
    "Noto Sans CJK SC",
    "Noto Color Emoji",
  }),
  font_size = 11.5,
  color_scheme = "Catppuccin Mocha",
  window_background_opacity = 0.92,
  text_background_opacity = 1.0,
  hide_tab_bar_if_only_one_tab = true,
  use_fancy_tab_bar = false,
  window_padding = {
    left = 10,
    right = 10,
    top = 8,
    bottom = 8,
  },
  enable_wayland = true,
  default_cursor_style = "BlinkingBar",
  keys = {
    { key = "Enter", mods = "CTRL|SHIFT", action = wezterm.action.SplitVertical({ domain = "CurrentPaneDomain" }) },
    { key = "Enter", mods = "CTRL|ALT", action = wezterm.action.SplitHorizontal({ domain = "CurrentPaneDomain" }) },
    { key = "w", mods = "CTRL|SHIFT", action = wezterm.action.CloseCurrentPane({ confirm = true }) },
  },
}

