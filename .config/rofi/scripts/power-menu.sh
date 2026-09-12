#!/bin/sh
set -eu

choose() {
    rofi -dmenu -i -no-custom -no-sort -selected-row 0 -p "$1" \
        -theme-str 'window { width: 360px; } listview { lines: 6; fixed-height: false; }'
}

action=$(printf '%s\n' 'Cancel' 'Lock' 'Sleep' 'Log out' 'Restart' 'Shut down' |
    choose 'Power') || exit 0

case "$action" in
    Lock) exec hyprlock ;;
    Sleep) exec systemctl suspend ;;
    'Log out' | Restart | 'Shut down')
        # Cancellation is the default; never interpret menu output as a command.
        confirm=$(printf '%s\n' 'Cancel' 'Confirm' |
            choose "$action?") || exit 0
        [ "$confirm" = 'Confirm' ] || exit 0
        ;;
    *) exit 0 ;;
esac

case "$action" in
    'Log out') exec hyprctl dispatch exit ;;
    Restart) exec systemctl reboot ;;
    'Shut down') exec systemctl poweroff ;;
esac
