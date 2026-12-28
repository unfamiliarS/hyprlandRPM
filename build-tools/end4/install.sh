# This file is sourced by the end-4 setup script on RED OS.
set -euo pipefail

packages=(
    quickshell cpptrace uv matugen microtex wf-recorder mpvpaper
    hyprland hypridle hyprlock hyprpicker hyprsunset hyprshot hyprland-qtutils
    xdg-desktop-portal-hyprland xdg-desktop-portal-gtk xdg-desktop-portal-kde
    python3.12 python3.12-devel gcc gcc-c++ pkgconf-pkg-config libffi-devel
    cairo-devel dbus-devel gobject-introspection-devel glib2-devel wayland-devel
    libadwaita-devel libsoup3-devel gtk4-devel libportal-gtk4
    bc curl git jq rsync ripgrep yq xdg-utils fontconfig
    bash starship kitty fuzzel wl-clipboard cliphist wlogout wtype ydotool
    grim slurp swappy tesseract tesseract-langpack-eng tesseract-langpack-rus
    ImageMagick ffmpeg mpv libqalculate qalculate translate-shell
    playerctl pavucontrol cava easyeffects wireplumber
    geoclue2 brightnessctl ddcutil upower gnome-keyring
    plasma-systemmonitor plasma-nm
)

if [[ $SUBCMD_NAME == install || $SUBCMD_NAME == install-deps ]]; then
    if [[ ${SKIP_ALLDEPS:-false} != true ]]; then
        extra_repos=()
        if ! rpm -q --quiet cliphist; then
            extra_repos+=(--enablerepo=stapel80,stapel80-updates)
        fi
        sudo dnf --refresh "${extra_repos[@]}" \
            --setopt=install_weak_deps=False install "${packages[@]}"
    fi
fi

venv="$XDG_STATE_HOME/quickshell/.venv"
new_venv=false
if [[ $SUBCMD_NAME == install || $SUBCMD_NAME == install-setups ]]; then
    if [[ ${SKIP_ALLSETUPS:-false} != true ]]; then
        mkdir -p "$(dirname "$venv")"
        if [[ ! -x $venv/bin/python ]]; then
            new_venv=true
            uv venv --python /usr/bin/python3.12 "$venv"
        fi
        # Keep the pinned Python dependencies, excluding the KDE theme generator.
        sed '/^kde-material-you-colors==/d' sdata/uv/requirements.txt |
            uv pip install --python "$venv/bin/python" -r -
        uv pip check --python "$venv/bin/python"
        "$venv/bin/python" -c 'import cv2, dbus, gi, cairo, pywayland, numpy'
    fi
fi

if [[ $SUBCMD_NAME == install-deps || $SUBCMD_NAME == install-setups ||
      ${SKIP_ALLFILES:-false} == true ]]; then
    return 0
fi

for cmd in qs matugen hypridle hyprlock hyprctl Hyprland rsync; do
    command -v "$cmd" >/dev/null || { echo "Не найдена команда $cmd" >&2; exit 1; }
done
[[ -x $venv/bin/python ]] || { echo "Не найдено окружение $venv" >&2; exit 1; }

mkdir -p "$XDG_STATE_HOME" "$XDG_CONFIG_HOME" "$XDG_DATA_HOME"
stage=$(mktemp -d "$XDG_STATE_HOME/end4-stage.XXXXXXXX")
trap 'rm -rf -- "$stage"' EXIT
conf="$stage/.config"
hypr="$conf/hypr"
mkdir -p "$conf"
cp -a dots/.config/{hypr,quickshell,kitty,starship.toml,matugen} "$conf/"
# Preserve user session, autostart and monitor settings across reinstalls.
hypr_overrides=(custom/env.conf custom/execs.conf monitors.conf)
for override in "${hypr_overrides[@]}"; do
    if [[ -f $XDG_CONFIG_HOME/hypr/$override ]]; then
        cp -p "$XDG_CONFIG_HOME/hypr/$override" "$hypr/$override"
    fi
done
sed -i '/^exec-once = .*dbus-update-activation-environment/d' "$hypr/hyprland/execs.conf"
sed -i '/^# Cursor$/d; /^exec-once = hyprctl setcursor /d' "$hypr/hyprland/execs.conf"
sed -i '/^# kde-material-you-colors /d; /match:class \^(plasma-changeicons)/d' "$hypr/hyprland/rules.conf"
sed -i 's/^# Use fish shell$/# Use Bash/; s|^shell fish$|shell /bin/bash|' "$conf/kitty/kitty.conf"
sed -i 's/^font_family .*$/font_family monospace/' "$conf/kitty/kitty.conf"
sed -i '/^background_opacity /d; /^dynamic_background_opacity /d; /^auto_reload_config /d; /^# Theming$/a background_opacity 0.78\ndynamic_background_opacity yes\nauto_reload_config 0.3' "$conf/kitty/kitty.conf"
sed -i 's/kitty -1 fish -c /kitty -1 bash -c /g' \
    "$hypr/hyprland/variables.conf" "$hypr/custom/keybinds.conf"
if ! grep -qs 'starship init bash' "$HOME/.bashrc"; then
    if [[ -f $HOME/.bashrc ]]; then
        cp -p "$HOME/.bashrc" "$stage/.bashrc"
    fi
    cat >> "$stage/.bashrc" <<'EOF'

if [[ $- == *i* ]] && command -v starship >/dev/null 2>&1; then
    eval "$(starship init bash)"
fi
EOF
    bash -n "$stage/.bashrc"
fi
XDG_CONFIG_HOME="$XDG_CONFIG_HOME" XDG_STATE_HOME="$XDG_STATE_HOME" \
    python3 sdata/dist-redos/prepare_qml.py "$conf/quickshell/ii" "$XDG_CONFIG_HOME/illogical-impulse/config.json" "$hypr"

# Quickshell uses this image on first launch. Keep Hyprpaper consistent
# if it is started manually in a later session.
wallpaper=quickshell/ii/assets/images/default_wallpaper.png
[[ -s $conf/$wallpaper ]]
cat > "$hypr/hyprpaper.conf" <<EOF
wallpaper {
    monitor = *
    path = $XDG_CONFIG_HOME/$wallpaper
    fit_mode = cover
}

ipc = true
splash = false
EOF

# Keep the local keyboard settings in the upstream override files.
cat >> "$hypr/custom/general.conf" <<'EOF'
input {
    kb_layout = us,ru
    kb_options = grp:alt_shift_toggle
}
EOF
cat >> "$hypr/custom/keybinds.conf" <<'EOF'
bind = CTRL ALT, code:46, exec, loginctl lock-session
EOF
cat >> "$hypr/custom/rules.conf" <<'EOF'

# Allow background blur for Kitty's transparent cells.
windowrule = match:class ^(kitty)$, no_blur off

# Tray menus already draw their own rounded background and shadow.
layerrule = match:namespace ^quickshell:bar$, blur_popups off
EOF
# Quickshell provides its own Polkit agent.
sed -i 's|^exec-once = qs -c .*|exec-once = ~/.config/hypr/custom/scripts/start-end4.sh|' \
    "$hypr/hyprland/execs.conf"
install -Dm755 sdata/dist-redos/start-end4.sh "$hypr/custom/scripts/start-end4.sh"
sed -i "s|^env = ILLOGICAL_IMPULSE_VIRTUAL_ENV,.*|env = ILLOGICAL_IMPULSE_VIRTUAL_ENV, $venv|" \
    "$hypr/hyprland/env.conf"

fonts="$conf/quickshell/ii/assets/fonts"
mkdir -p "$fonts"
icons_url=https://raw.githubusercontent.com/google/material-design-icons/10ecc14790612ca8fd164e3f4ffe9c16fc50d5b7
curl -fsSL --retry 2 -o "$fonts/MaterialSymbolsRounded.ttf" \
    "$icons_url/variablefont/MaterialSymbolsRounded%5BFILL,GRAD,opsz,wght%5D.ttf"
curl -fsSL --retry 2 -o "$fonts/MaterialSymbolsRounded.LICENSE" "$icons_url/LICENSE"
(
    cd "$fonts"
    sha256sum -c - <<'EOF'
7e74e36533ccee12c2b81e75bfcf3ccf123d3bb7e7e46d65d94445f23db0c97c  MaterialSymbolsRounded.ttf
58d1e17ffe5109a7ae296caafcadfdbe6a7d176f0bc4ab01e12a689b0499d8bd  MaterialSymbolsRounded.LICENSE
EOF
)

Hyprland --verify-config -c "$hypr/hyprland.conf"
backup=$(mktemp -d "$XDG_STATE_HOME/end4-backup.XXXXXXXX")
echo "Резервная копия: $backup"
python3 sdata/dist-redos/uninstall.py --record "$conf" "$backup" "$new_venv"
# Preserve the old session until the user signs out.
if [[ -n ${HYPRLAND_INSTANCE_SIGNATURE:-} ]]; then
    hyprctl keyword misc:disable_autoreload true
fi
rsync -a --backup --backup-dir="$backup/config" --exclude=/hypr/ "$conf/" "$XDG_CONFIG_HOME/"
# Back up obsolete helpers from earlier end-4 installations.
for helper in scripts/kvantum scripts/colors/code scripts/musicRecognition \
    services/SongRec.qml modules/common/models/quickToggles/MusicRecognitionToggle.qml \
    modules/ii/sidebarRight/quickToggles/androidStyle/AndroidMusicRecognition.qml; do
    path="quickshell/ii/$helper"
    if [[ -e $XDG_CONFIG_HOME/$path ]]; then
        mkdir -p "$backup/config/$(dirname "$path")"
        mv "$XDG_CONFIG_HOME/$path" "$backup/config/$path"
    fi
done
if [[ -f $stage/.bashrc ]]; then
    rsync -a --backup --backup-dir="$backup" "$stage/.bashrc" "$HOME/"
fi
for override in "${hypr_overrides[@]}"; do
    if [[ ! -e $XDG_CONFIG_HOME/hypr/$override && ! -L $XDG_CONFIG_HOME/hypr/$override ]]; then
        install -Dm644 "$hypr/$override" "$XDG_CONFIG_HOME/hypr/$override"
    fi
done
rsync -a --backup --backup-dir="$backup/config/hypr" --exclude=/custom/env.conf --exclude=/custom/execs.conf --exclude=/monitors.conf \
    "$hypr/" "$XDG_CONFIG_HOME/hypr/"
chmod u+x "$XDG_CONFIG_HOME/hypr/custom/scripts/start-end4.sh" \
    "$XDG_CONFIG_HOME/hypr/custom/scripts/__restore_video_wallpaper.sh"
mkdir -p "$DOTS_CORE_CONFDIR"
touch "$FIRSTRUN_FILE"
echo 'Оформление установлено. Завершите сеанс и выберите Hyprland на экране входа.'
