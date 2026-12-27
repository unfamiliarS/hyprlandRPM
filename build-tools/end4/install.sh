# This file is sourced by the end-4 setup script on RED OS.
set -euo pipefail

packages=(
    quickshell cpptrace uv matugen microtex wf-recorder mpvpaper songrec
    end4-fonts redos-cursors redos-theme-red-dark redos-theme-red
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
    breeze-icon-theme kf6-breeze-icons papirus-icon-theme plasma-systemmonitor plasma-nm
    qt5ct qt5-qtbase-devel qt5-qtbase-private-devel plasma5-breeze redos-kde-theme make
    plasma-breeze-qt6 kde-settings kde-settings-plasma python3-pyside2
    google-noto-sans-fonts google-noto-sans-mono-fonts
)

if [[ $SUBCMD_NAME == install || $SUBCMD_NAME == install-deps ]]; then
    if [[ ${SKIP_ALLDEPS:-false} != true ]]; then
        sudo dnf --refresh --enablerepo=stapel80,stapel80-updates \
            --setopt=install_weak_deps=False install "${packages[@]}"
    fi
fi

venv="$XDG_STATE_HOME/quickshell/.venv"
if [[ $SUBCMD_NAME == install || $SUBCMD_NAME == install-setups ]]; then
    if [[ ${SKIP_ALLSETUPS:-false} != true ]]; then
        mkdir -p "$(dirname "$venv")"
        if [[ ! -x $venv/bin/python ]]; then
            uv venv --python /usr/bin/python3.12 "$venv"
        fi
        uv pip install --python "$venv/bin/python" -r sdata/uv/requirements.txt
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
cp -a dots/.config dots/.local "$stage/"
conf="$stage/.config"
hypr="$conf/hypr"
# Preserve the desktop settings shared with Plasma.
rm -rf -- "$conf"/{Kvantum,fontconfig,kde-material-you-colors}
rm -f -- "$conf"/{darklyrc,dolphinrc,konsolerc}
sed -i 's/^# Use fish shell$/# Use Bash/; s|^shell fish$|shell /bin/bash|' "$conf/kitty/kitty.conf"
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
python3 sdata/dist-redos/prepare_qml.py "$conf/quickshell/ii" "$XDG_CONFIG_HOME/illogical-impulse/config.json"
python3 sdata/dist-redos/qt5-theme/prepare.py "$stage"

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

# Keep the local display and keyboard settings in the upstream override files.
cat >> "$hypr/monitors.conf" <<'EOF'
monitor = DP-1, 2560x1440@165, auto, 1
EOF
cat >> "$hypr/custom/general.conf" <<'EOF'
input {
    kb_layout = us,ru
    kb_options = grp:alt_shift_toggle
}
EOF
cat >> "$hypr/custom/keybinds.conf" <<'EOF'
bind = CTRL ALT, code:46, exec, loginctl lock-session
unbind = Super, Return
bind = Super, Return, exec, kitty # Terminal
EOF
cat >> "$hypr/custom/rules.conf" <<'EOF'

# Allow background blur for Kitty's transparent cells.
windowrule = match:class ^(kitty)$, no_blur off
EOF
# Quickshell provides its own Polkit agent.
sed -i 's|^exec-once = qs -c .*|exec-once = ~/.config/hypr/custom/scripts/start-end4.sh|' \
    "$hypr/hyprland/execs.conf"
install -Dm755 sdata/dist-redos/start-end4.sh "$hypr/custom/scripts/start-end4.sh"
sed -i "s|^env = ILLOGICAL_IMPULSE_VIRTUAL_ENV,.*|env = ILLOGICAL_IMPULSE_VIRTUAL_ENV, $venv|" \
    "$hypr/hyprland/env.conf"

fonts="$stage/.local/share/fonts/illogical-impulse-google-sans-flex"
mkdir -p "$fonts"
font_url=https://raw.githubusercontent.com/google/fonts/d50d12f162efc7bde4ce60f64b03949c56c9f317/ofl/googlesansflex
curl -fsSL --retry 2 -o "$fonts/GoogleSansFlex.ttf" \
    "$font_url/GoogleSansFlex%5BROND,opsz,slnt,wdth,wght%5D.ttf"
curl -fsSL --retry 2 -o "$fonts/OFL.txt" "$font_url/OFL.txt"
(
    cd "$fonts"
    sha256sum -c - <<'EOF'
a9ac770798857d5e8ac593ced42b22e40a7c08cec98319f92b0eccc2783a77ba  GoogleSansFlex.ttf
fc13d69f63e36d284b6e383d4d1463d8ad404f0aa065e57cf961252d51063137  OFL.txt
EOF
)

Hyprland --verify-config -c "$hypr/hyprland.conf"
backup=$(mktemp -d "$XDG_STATE_HOME/end4-backup.XXXXXXXX")
echo "Резервная копия: $backup"
# Preserve the old session until the user signs out.
if [[ -n ${HYPRLAND_INSTANCE_SIGNATURE:-} ]]; then
    hyprctl keyword misc:disable_autoreload true
fi
rsync -a --backup --backup-dir="$backup/share" "$stage/.local/share/" "$XDG_DATA_HOME/"
rsync -a --backup --backup-dir="$backup/lib" "$stage/.local/lib/" "$HOME/.local/lib/"
if [[ -d $stage/.local/bin ]]; then
    rsync -a --backup --backup-dir="$backup/bin" "$stage/.local/bin/" "$HOME/.local/bin/"
fi
rsync -a --backup --backup-dir="$backup/config" --exclude=/hypr/ --exclude=/fish/ "$conf/" "$XDG_CONFIG_HOME/"
if [[ -f $stage/.bashrc ]]; then
    rsync -a --backup --backup-dir="$backup" "$stage/.bashrc" "$HOME/"
fi
rsync -a --backup --backup-dir="$backup/config/hypr" "$hypr/" "$XDG_CONFIG_HOME/hypr/"
chmod u+x "$XDG_CONFIG_HOME/hypr/custom/scripts/start-end4.sh" \
    "$XDG_CONFIG_HOME/hypr/custom/scripts/__restore_video_wallpaper.sh"
fc-cache -f "$XDG_DATA_HOME/fonts/illogical-impulse-google-sans-flex"
if command -v gsettings >/dev/null; then
    gsettings set org.gnome.desktop.interface gtk-theme RedOS-Red-Dark
    gsettings set org.gnome.desktop.interface icon-theme Papirus-Dark
    gsettings set org.gnome.desktop.interface cursor-theme RedOS-Cursors-Light
    gsettings set org.gnome.desktop.interface font-name 'Noto Sans 10'
    gsettings set org.gnome.desktop.interface monospace-font-name 'Noto Sans Mono 10'
fi
mkdir -p "$DOTS_CORE_CONFDIR"
touch "$FIRSTRUN_FILE"
echo 'Оформление установлено. Завершите сеанс и выберите Hyprland на экране входа.'
