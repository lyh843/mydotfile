#!/bin/sh
set -eu

sudo pacman -S --needed hyprland waybar nwg-dock-hyprland swayosd rofi dunst hyprpaper hyprlock hypridle \
  xdg-desktop-portal-hyprland xdg-desktop-portal-gtk \
  pipewire wireplumber pipewire-pulse pipewire-alsa pipewire-jack \
  grim slurp swappy wl-clipboard cliphist \
  wezterm firefox thunar pavucontrol brightnessctl playerctl \
  networkmanager network-manager-applet bluez blueman \
  fcitx5 fcitx5-rime fcitx5-configtool \
  noto-fonts noto-fonts-cjk noto-fonts-emoji ttf-jetbrains-mono-nerd papirus-icon-theme \
  ripgrep fd bat eza zsh python
