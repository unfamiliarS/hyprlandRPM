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
