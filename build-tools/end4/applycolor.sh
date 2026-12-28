#!/usr/bin/env bash
set -euo pipefail

script_dir=$(dirname "$(realpath "$0")")
generated="${XDG_STATE_HOME:-$HOME/.local/state}/quickshell/user/generated"
config="${XDG_CONFIG_HOME:-$HOME/.config}/illogical-impulse/config.json"
if [[ -f $config ]] && [[ $(jq -r '.appearance.wallpaperTheming.enableTerminal' "$config") == false ]]; then
    exit 0
fi

python3 "$script_dir/render_terminal.py" "$script_dir/terminal/kitty-theme.conf" \
    "$generated/material_colors.scss" "$generated/terminal/kitty-theme.conf"

# Kitty watches included files. A second reload via SIGUSR1 can race the watcher.

# Only refresh the MC skin for users who have opted in.
mc_skin="${XDG_DATA_HOME:-$HOME/.local/share}/mc/skins/end4-dark.ini"
if [[ -f $mc_skin && -f /usr/share/mc/skins/dark.ini ]]; then
    python3 "$script_dir/render_terminal.py" --mc "$generated/material_colors.scss" "$mc_skin"
fi
