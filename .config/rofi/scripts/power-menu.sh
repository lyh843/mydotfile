#!/bin/sh
set -eu

choose() {
    rofi -dmenu -i -no-custom -no-sort -selected-row 0 -p "$1" \
        -theme-str 'window { width: 360px; } listview { lines: 6; fixed-height: false; }'
}

action=$(printf '%s\n' '取消' '锁屏' '睡眠' '注销' '重启' '关机' |
    choose '电源') || exit 0

case "$action" in
    锁屏) exec hyprlock ;;
    睡眠) exec systemctl suspend ;;
    注销 | 重启 | 关机)
        # Cancellation is the default; never interpret menu output as a command.
        confirm=$(printf '%s\n' '取消' '确认' |
            choose "确认${action}？") || exit 0
        [ "$confirm" = '确认' ] || exit 0
        ;;
    *) exit 0 ;;
esac

case "$action" in
    注销) exec hyprctl dispatch exit ;;
    重启) exec systemctl reboot ;;
    关机) exec systemctl poweroff ;;
esac
