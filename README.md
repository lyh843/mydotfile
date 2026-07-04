# Hyprland Dotfiles

This is a small, readable Hyprland desktop setup for a fresh Arch install.
It is meant to be copied piece by piece, not treated as a magic installer.

## Install Packages

Official repo packages:

```sh
sudo pacman -S hyprland waybar rofi-wayland dunst hyprpaper hyprlock hypridle \
  xdg-desktop-portal-hyprland xdg-desktop-portal-gtk \
  pipewire wireplumber pipewire-pulse pipewire-alsa pipewire-jack \
  grim slurp swappy wl-clipboard cliphist \
  wezterm firefox thunar pavucontrol brightnessctl playerctl network-manager-applet \
  fcitx5 fcitx5-rime fcitx5-configtool \
  noto-fonts noto-fonts-cjk noto-fonts-emoji ttf-jetbrains-mono-nerd papirus-icon-theme \
  ripgrep fd bat eza zsh
```

Optional AUR packages:

```sh
yay -S wlogout
```

Emacs later:

```sh
sudo pacman -S emacs ripgrep fd aspell hunspell
```

## Copy Configs

From this repository:

```sh
cp -r .config/* ~/.config/
```

If `~/.config/environment.d` does not exist yet, create it first:

```sh
mkdir -p ~/.config/environment.d
cp .config/environment.d/*.conf ~/.config/environment.d/
```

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
- `SUPER + T`: toggle split direction
- `SUPER + 1..9`: switch workspace
- `SUPER + Shift + 1..9`: move window to workspace
- `SUPER + Print`: screenshot region
- `SUPER + Shift + L`: lock screen
- `SUPER + Shift + R`: reload Hyprland config
- `SUPER + Shift + E`: exit Hyprland

## Customize First

Edit these first:

- `.config/hypr/hyprland.conf`: monitors, keybinds, window rules
- `.config/waybar/config.jsonc`: bar modules
- `.config/waybar/style.css`: bar look
- `.config/rofi/config.rasi`: launcher look
- `.config/hypr/hyprpaper.conf`: wallpaper path

The default wallpaper path is `~/Pictures/wallpapers/current.jpg`.
