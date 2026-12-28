#!/usr/bin/env bash
set -euo pipefail

if (( EUID == 0 )); then
    echo 'Запускайте установщик от своего пользователя. Для DNF он вызовет sudo.' >&2
    exit 1
fi
source /etc/os-release
if [[ $ID != redos || ${VERSION_ID%%.*} != 8 ]]; then
    echo 'Этот вариант установщика рассчитан на РЕД ОС 8.' >&2
    exit 1
fi

tools=$(cd "$(dirname "$0")" && pwd)
version=2026.05.11
data=${XDG_DATA_HOME:-$HOME/.local/share}
target=$data/dots-hyprland-$version
mkdir -p "$data"
if [[ ! -d $target ]]; then
    tmp=$(mktemp -d "$data/.end4.XXXXXXXX")
    trap 'rm -rf -- "$tmp"' EXIT
    curl -fsSL --retry 2 -o "$tmp/release.tar.gz" \
        "https://codeload.github.com/end-4/dots-hyprland/tar.gz/refs/tags/$version"
    printf '%s  %s\n' 64e699bf9f0f8baffb80c61556a48207304a39be5f5c8783be25096e5a167e89 \
        "$tmp/release.tar.gz" | sha256sum -c -
    tar -xzf "$tmp/release.tar.gz" -C "$tmp"
    patch -d "$tmp/dots-hyprland-$version" -p1 < "$tools/end4/redos.patch"
    install -Dm644 "$tools/end4/install.sh" "$tmp/dots-hyprland-$version/sdata/dist-redos/install.sh"
    mv -T "$tmp/dots-hyprland-$version" "$target"
fi
if [[ ! -f $target/sdata/dist-redos/install.sh ]]; then
    echo "Каталог $target уже существует. Проверьте, что это адаптированная версия." >&2
    exit 1
fi
install -m 644 "$tools/end4/install.sh" "$target/sdata/dist-redos/install.sh"
install -m 644 "$tools/end4/prepare_qml.py" "$target/sdata/dist-redos/prepare_qml.py"
install -m 644 "$tools/end4/render_terminal.py" "$target/sdata/dist-redos/render_terminal.py"
install -m 755 "$tools/end4/applycolor.sh" "$target/sdata/dist-redos/applycolor.sh"
install -m 644 "$tools/end4/video_thumbnail.py" "$target/sdata/dist-redos/video_thumbnail.py"
install -m 644 "$tools/end4/video_wallpaper.py" "$target/sdata/dist-redos/video_wallpaper.py"
install -m 755 "$tools/end4/start-end4.sh" "$target/sdata/dist-redos/start-end4.sh"
install -m 755 "$tools/end4/workspace_action.sh" "$target/sdata/dist-redos/workspace_action.sh"
install -m 644 "$tools/end4/uninstall.py" "$target/sdata/dist-redos/uninstall.py"
python3 "$tools/end4/uninstall.py" --update-setup "$target/setup"
cd "$target"
./setup install "$@"
