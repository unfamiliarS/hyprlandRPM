#!/usr/bin/env bash
state=${XDG_STATE_HOME:-$HOME/.local/state}/quickshell
mkdir -p "$state"
systemctl --user stop hyprpolkitagent.service
qs --no-color --log-times -c ii > "$state/ii.log" 2>&1

# Give the user a working panel and a terminal if the QML shell fails.
hyprctl monitors >/dev/null 2>&1 || exit 0
systemctl --user start hyprpolkitagent.service
command -v waybar >/dev/null && waybar &
command -v hyprpaper >/dev/null && hyprpaper &
exec alacritty
