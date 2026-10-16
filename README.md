# Hyprland Dotfiles

This is a small, readable Hyprland desktop setup for a fresh Arch install.
It is meant to be copied piece by piece, not treated as a magic installer.

中文文档：[桌面功能与使用指南](docs/usage-guide.zh-CN.md)

## Install Packages

Run from the repository root on Arch Linux with `sudo` and `pacman` available.
The script is the single source of truth for official repository packages:

```sh
sh scripts/install-arch-hyprland-packages.sh
```

Waybar uses `nm-connection-editor` (installed with `network-manager-applet`)
and `blueman-manager` (from `blueman`) for its network and Bluetooth buttons.
The bottom dock uses `nwg-dock-hyprland`, with Rofi as its application launcher.
SwayOSD provides volume and brightness feedback. The notification helper uses
Python's standard library; no pip packages are needed.

Optional AUR packages:

```sh
yay -S wlogout
```

Emacs later:

```sh
sudo pacman -S emacs ripgrep fd aspell hunspell
```

## Prepare the Session

The default locale is `zh_CN.UTF-8`. Uncomment `zh_CN.UTF-8 UTF-8` in
`/etc/locale.gen`, then generate it:

```sh
sudoedit /etc/locale.gen
sudo locale-gen
```

To use a different locale, update both `.config/environment.d/20-locale.conf`
and the locale variables in `.config/hypr/hyprland.conf`.

本仓库可配置的菜单、提示、状态文字和锁屏信息使用简体中文。
`LANGUAGE=zh_CN:zh` 用于支持 gettext 的应用，`LC_TIME=zh_CN.UTF-8` 用于日期。
更新语言配置后需注销并重新登录，且须先生成 `zh_CN.UTF-8` locale。
应用名、设备名、通知原文和第三方程序自身的内置文案不由本仓库翻译；
第三方程序是否显示中文，仍取决于其中文支持。

On a fresh install, enable NetworkManager. If another network service already
manages your connections, plan that migration before enabling a second one:

```sh
sudo systemctl enable --now NetworkManager.service
```

For Bluetooth hardware, also enable its service:

```sh
sudo systemctl enable --now bluetooth.service
```

Place a wallpaper at `~/Pictures/wallpapers/current.jpg` before logging in.
Both Hyprpaper and Hyprlock use this file. If you change its location, update
both `.config/hypr/hyprpaper.conf` and `.config/hypr/hyprlock.conf`.

## Copy Configs

Review the compatibility notes below and customize the files before copying.
From the repository root, use numbered backups for files that already exist:

```sh
mkdir -p "$HOME/.config"
cp -rv --backup=numbered .config/. "$HOME/.config/"
```

This includes `environment.d`; no separate copy step is needed. Replaced files
are kept beside the new ones as `filename.~1~`, `filename.~2~`, and so on. To
restore an old file, copy its numbered backup over the active file.

These instructions assume the default config location, `~/.config`.
Then log out and log back in.

## Login

If you use a display manager, select `Hyprland` on the login screen.

If you launch from TTY, add this to `~/.zprofile` or `~/.bash_profile`:

```sh
if [ -z "$DISPLAY" ] && [ -z "$WAYLAND_DISPLAY" ] && [ "$XDG_VTNR" = 1 ]; then
  exec Hyprland
fi
```

## Main Keybinds

- `SUPER + Return`: terminal
- `SUPER + Space`: app launcher
- `SUPER + Q`: close focused window
- `SUPER + E`: file manager
- `SUPER + B`: browser
- `SUPER + F`: fullscreen
- `SUPER + V`: toggle floating
- `SUPER + P`: display mode menu (extend, mirror, internal only, external only)
- `SUPER + T`: toggle split direction
- `SUPER + H/J/K/L`: focus left/down/up/right
- `SUPER + Shift + H/J/K/L`: move window left/down/up/right
- `SUPER + Arrow keys`: focus the monitor in that direction
- `SUPER + Shift + Arrow keys`: move the focused window to the monitor in that direction
- `SUPER + Ctrl + H/J/K/L`: resize window
- `SUPER + 1..5`: switch to an internal-display workspace
- `SUPER + 6..9 / 0`: switch to an external-display workspace (0 selects 10)
- `SUPER + Shift + 1..9 / 0`: move window to the corresponding workspace
- `SUPER + Print`: screenshot region
- `Ctrl + Alt + L`: lock screen
- `SUPER + N`: notification history
- `SUPER + Shift + N`: toggle do not disturb
- `SUPER + Shift + R`: reload Hyprland config
- `SUPER + Shift + E`: power menu (logout, restart, and shutdown require confirmation)
- Volume, microphone mute, and brightness keys: change the setting and show its OSD

## Customize First

Edit these first:

- `.config/hypr/hyprland.conf`: monitors, keybinds, window rules
- `.config/waybar/config.jsonc`: bar modules
- `.config/waybar/style.css`: bar look
- `.config/nwg-dock-hyprland/style.css`: dock glass, spacing, and hover states
- `.config/swayosd/config.toml` and `.config/swayosd/style.css`: OSD position and look
- `.config/rofi/config.rasi`: launcher look
- `.config/hypr/hyprpaper.conf` and `.config/hypr/hyprlock.conf`: wallpaper path

The default wallpaper path is `~/Pictures/wallpapers/current.jpg`.

## Desktop Controls

### Display modes

This laptop uses a fixed workspace split: `eDP-1` owns 1-5 and `DP-1` owns
6-10, with defaults 1 and 6 respectively. Each Waybar shows only its monitor's
workspaces, including empty placeholders. `SUPER + mouse wheel` cycles assigned
workspaces on the current monitor instead of jumping between displays. Numeric
bindings intentionally focus the display owning the selected workspace.
Move a window to the other display with `SUPER + Shift + 6` (external workspace
6) or `SUPER + Shift + 1` (internal workspace 1), without dragging.

The split is tied to these output names, not their relative positions. If using
another port or computer, update the ten `workspace` rules in `hyprland.conf`
and the `persistent-workspaces` map in Waybar's `config.jsonc` together.

Press `SUPER + P` to open the Chinese Rofi display menu. Extend opens a second menu
to place external displays to the right, left, above, or below the internal display;
multiple externals form a chain in the selected direction. Mirror copies the internal display
to every external display. Internal-only disables external displays; external-only
enables external displays side by side and disables the internal display.
The old pseudo-tiling binding on `SUPER + P` has been replaced.

Use `SUPER + Arrow keys` to focus a monitor and `SUPER + Shift + Arrow keys` to
send the focused window to that monitor (focus follows the window). Directions
follow the selected display arrangement; for example, an external display above
the laptop is reached with Up. The existing H/J/K/L window controls are unchanged.
These actions move between displays of this computer, not independent computers,
and are intended for extended mode rather than mirrored displays.

The helper uses Python's standard library, Rofi, and `hyprctl`. It detects connected
outputs, including disabled ones, and refuses external modes when no external
display is connected. New destinations are enabled before other screens turn off.
After switching, select `保留此设置` within 15 seconds; Escape, cancellation, or
timeout restores the previous display parameters. Restoring display parameters
does not necessarily restore window/workspace placement after disabling an output.

These are temporary runtime settings, not saved monitor profiles. Reloading with
`SUPER + Shift + R` restores the monitor rules in `hyprland.conf`. In external-only
mode, switch back before unplugging the external display; if the internal screen
stays dark after unplugging, use that reload shortcut. This does not change lid,
audio routing, idle locking, or media playback behavior. External-display behavior
still needs a hardware check on the target machine.

### Volume and brightness

`swayosd-server` starts with Hyprland. Hardware keys call `swayosd-client`
instead of also running `wpctl` or `brightnessctl`, so each press changes the
setting only once. Volume is capped at 100%, percentages are shown, and the
glass OSD sits below the center of the screen, away from the dock.

Volume and brightness keys repeat when held and remain available on the lock
screen. Mute keys do not repeat. The optional SwayOSD libinput service is not
needed for these explicit Hyprland bindings.

SwayOSD uses the existing PipeWire PulseAudio compatibility service for audio.
Brightness requires a supported backlight device and permission to change it;
external monitors may need a separate DDC/CI setup. If it fails, run
`swayosd-client --brightness raise` in a terminal and include the server's error
output in feedback. Do not run the desktop OSD server as root.

### Power menu

Click the power icon or press `SUPER + Shift + E`. Lock and sleep execute
directly; logout, restart, and shutdown each open a second confirmation menu.
Both menus select `取消` initially; destructive actions require `确认`.
Escape cancels without an action.
The former direct-logout binding has been replaced.

Sleep uses the existing Hypridle sleep-lock flow. Keep `hypridle` running:
its `before_sleep_cmd` requests a lock before suspend. Test this sequence on
the target machine with unsaved work closed.

### Notifications

Click the bell or press `SUPER + N` to browse Dunst history. Selecting an item
shows its text without replaying the notification or disabling do not disturb.
Right-click the bell or press `SUPER + Shift + N` to toggle do not disturb.

The bell shows the history count, turns amber while paused, and reports waiting
notifications in its tooltip. Status refreshes every five seconds and after
click events; allow up to five seconds for a toggle to appear. Dunst still
retains at most 20 history entries, as configured in
`.config/dunst/dunstrc`; this is not a persistent notification archive.

### Keep awake

Click the coffee icon to pause idle locking and screen blanking for 30 minutes.
Its amber `30分` state is a duration limit, not a live countdown. Click again to
restore idle handling early; otherwise Waybar releases the inhibitor when the
timer expires. The control starts off after a Waybar restart.

Hypridle continues running and honors the Wayland idle inhibitor. Manual
locking and the sleep-lock path are unchanged. While keep-awake is active,
automatic locking is paused: lock manually before leaving the computer.
Other applications can hold their own inhibitors after this timer expires.

### Deploy and check

Run the updated package script and copy `.config` with the numbered-backup
command above. The helper scripts are inside `.config`, so no separate script
installation or executable-bit changes are required.

Log out and back in to load all new processes and bar modules. A Hyprland reload
alone does not start `swayosd-server` or recreate Waybar. These controls have not
been visually tested on the target computer.

Check volume and mute feedback, brightness on your hardware, both cancel paths
in the power menu, history while do not disturb is enabled, and the coffee
icon's timeout. To test the timeout faster, temporarily change Waybar's
`idle_inhibitor.timeout` to `0.1` (six seconds), restart Waybar, then restore
`30`. Also verify that manual lock still works with keep-awake enabled.

Local checks use fake power commands and never suspend, reboot, or shut down:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

## Bottom Dock

The dock is centered at the bottom with 48px icons, an 8px inset, and a
translucent glass background. Hyprland supplies the background blur.
Tiled-window gaps are unchanged.

The autostart command intentionally omits `-x`: the dock overlays windows
without reserving screen space. Both the dock (`-l top`) and its invisible
hotspot (`-hl top`) use the top layer rather than overlay, with the intent
of staying below fullscreen applications. Verify that behavior on your machine.

Move the pointer to the bottom edge near the center to reveal it. `-hd 0`
disables the pointer-speed filter; it is not a hover-delay setting. The dock
normally hides about a second after the pointer leaves. To reduce accidental
activation, try `-hd 20` in its autostart command.

Launch WezTerm, Firefox, and Thunar, then right-click their dock icons and choose
`Pin` for a starter set. Pins remain managed by the dock, not overwritten by
this repository. Back up `${XDG_CACHE_HOME:-$HOME/.cache}/nwg-dock-pinned` when
migrating machines; copying `.config` alone does not preserve pins.

Without `-o`, the dock can be summoned from each connected display. To restrict
it to one, obtain its name with `hyprctl monitors` and add `-o OUTPUT_NAME` to
the dock command.

### Layer-rule compatibility

The Dock and SwayOSD layer rules in `hyprland.conf` use Hyprland 0.53/0.54 syntax.
Check `hyprctl version` on the target machine before deploying. For an older
Hyprland release using the old rule syntax, replace those three lines with:

```ini
layerrule = blur, ^nwg-dock$
layerrule = ignorealpha 0.01, ^nwg-dock$
layerrule = noanim, ^hotspot$
layerrule = blur, ^swayosd$
layerrule = ignorealpha 0.01, ^swayosd$
```

Do not enable both variants. Lua-based configurations require a separate port;
the legacy fallback above is not a Lua migration.

### Try it on the desktop

After installing packages and copying configs, log out and back in. To test
inside an existing Hyprland session, first stop any running dock with
`pkill -f '^nwg-dock-hyprland([[:space:]]|$)'`, then run:

```sh
mkdir -p "${XDG_CACHE_HOME:-$HOME/.cache}"
hyprctl reload
hyprctl configerrors
nwg-dock-hyprland -d -p bottom -i 48 -l top -hl top -hd 0 -c "rofi -show drun"
```

Keep that terminal open for logs. Stop the foreground process with `Ctrl+C`.
After changing CSS or startup arguments, restart the dock; `hyprctl reload`
alone does not rerun `exec-once`.

Check that tiled windows do not resize when the dock appears, that the glass
blurs content behind it, and that fullscreen video does not trigger the dock.
Also check launch/switch/pin actions, bottom-edge clicks, and each monitor's
scaling. This setup has not been visually tested on the target device.

For feedback, include a screenshot and the output of `hyprctl version`,
`hyprctl configerrors`, `hyprctl layers`, and `nwg-dock-hyprland -v`.

## Compatibility

No runtime-tested package versions have been recorded yet. These files use
the `hyprland.conf` format, not the newer Lua configuration format. Check that
your installed Hyprland release supports it before copying; a Lua-only release
requires a separate configuration migration.

After validating the desktop on Arch, record the working versions here using:

```sh
pacman -Q hyprland hyprpaper hyprlock hypridle waybar rofi nwg-dock-hyprland swayosd dunst python
```
