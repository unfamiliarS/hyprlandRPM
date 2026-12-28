#!/usr/bin/env bash
state=${XDG_STATE_HOME:-$HOME/.local/state}/quickshell
mkdir -p "$state"
systemctl --user stop hyprpolkitagent.service

# Read the desktop's icon set without changing the Qt platform theme.
config=${XDG_CONFIG_HOME:-$HOME/.config}
icon_theme=${QS_ICON_THEME:-}
if [[ -z $icon_theme ]] && command -v kreadconfig6 >/dev/null; then
    icon_theme=$(XDG_CONFIG_DIRS="$config/kdedefaults:${XDG_CONFIG_DIRS:-/etc/xdg}" \
        kreadconfig6 --file kdeglobals --group Icons --key Theme)
fi
if [[ -z $icon_theme && -r $config/gtk-3.0/settings.ini ]]; then
    icon_theme=$(sed -n 's/^gtk-icon-theme-name=//p' "$config/gtk-3.0/settings.ini" | head -n 1)
fi
QS_ICON_THEME="$icon_theme" qs --no-color --log-times -c ii > "$state/ii.log" 2>&1

# Give the user a working panel and a terminal if the QML shell fails.
hyprctl monitors >/dev/null 2>&1 || exit 0
systemctl --user start hyprpolkitagent.service
command -v waybar >/dev/null && waybar &
command -v hyprpaper >/dev/null && hyprpaper &
exec kitty
