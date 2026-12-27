"""Prepare the end-4 2026.05.11 QML tree for the Qt version in RED OS 8."""

import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


SHAPES_REVISION = "e31ec4cb4ebf6a46b267f5c42eabf6874916fa16"
SHAPES_SHA256 = "eff13e8fb70e44111f357051bf25cbac53268509c145e37ac61e085cd6dbc08b"
SYNC_BLOCK = re.compile(
    r"(?m)^(?P<indent> *)Synchronizer on (?P<name>\w+) \{\n"
    r" +property alias (?:source|target): (?P<other>\w+\.\w+)\n +\}"
)


def load_shapes(tree):
    shapes = tree / "modules/common/widgets/shapes"
    if (shapes / "material-shapes.js").is_file():
        return
    with tempfile.TemporaryDirectory() as temp:
        archive = Path(temp) / "shapes.tar.gz"
        url = f"https://codeload.github.com/end-4/rounded-polygon-qmljs/tar.gz/{SHAPES_REVISION}"
        subprocess.run(["curl", "-fsSL", "--retry", "2", "-o", archive, url], check=True)
        if hashlib.sha256(archive.read_bytes()).hexdigest() != SHAPES_SHA256:
            raise SystemExit("Ошибка контрольной суммы rounded-polygon-qmljs")
        shapes.mkdir(parents=True, exist_ok=True)
        subprocess.run(["tar", "-xzf", archive, "--strip-components=1", "-C", shapes], check=True)


def sync_binding(match):
    indent, name, other = match.group("indent", "name", "other")
    signal = "on" + name[0].upper() + name[1:] + "Changed"
    return (
        f"{indent}{name}: {other}\n"
        f"{indent}{signal}: if ({other} !== {name}) {other} = {name}"
    )


def adapt_qt(tree):
    if Path("/usr/lib64/qt6/qml/Qt/labs/synchronizer/qmldir").is_file():
        return
    for path in (tree / "modules").rglob("*.qml"):
        source = path.read_text()
        if "import Qt.labs.synchronizer" not in source:
            continue
        adapted = SYNC_BLOCK.sub(sync_binding, source.replace("import Qt.labs.synchronizer\n", ""))
        if "Synchronizer on " in adapted:
            raise SystemExit(f"Неизвестный формат Synchronizer в {path}")
        path.write_text(adapted)


def guard_random_wallpapers(tree):
    # A failed API call can leave the URL empty and produce "random_wallpaper-1.".
    for path in (tree / "scripts/colors/random").glob("random_*_wall.sh"):
        source = path.read_text()
        if 'curl "$link" -o "$downloadPath"' not in source:
            continue
        source = source.replace('ext=$(echo "$link" | awk -F. \'{print $NF}\')', '''[[ $link == https://* ]] || exit 1
filename=${link%%[?#]*}
ext=${filename##*.}
[[ ${ext,,} =~ ^(png|jpe?g|webp|gif|avif)$ ]] || exit 1''')
        source = source.replace('curl "$link" -o "$downloadPath"', '''temp=$(mktemp "$PICTURES_DIR/Wallpapers/.end4.XXXXXXXX") || exit 1
trap 'rm -f -- "$temp"' EXIT
curl -fsSL "$link" -o "$temp" || exit 1
identify -ping "$temp" >/dev/null 2>&1 || exit 1
mv -f -- "$temp" "$downloadPath" || exit 1''')
        path.write_text(source)


def fix_search_bindings(tree):
    # Keep LauncherSearch.query as the single source of truth on Qt 6.9.
    overview = tree / "modules/ii/overview"
    path = overview / "Overview.qml"
    source = path.read_text()
    source = source.replace('property string searchingText: ""',
                            'readonly property string searchingText: LauncherSearch.query', 1)
    source = source.replace('                searchingText: panelWindow.searchingText\n'
                            '                onSearchingTextChanged: if (panelWindow.searchingText !== searchingText) panelWindow.searchingText = searchingText\n', '')
    path.write_text(source)
    path = overview / "SearchWidget.qml"
    source = path.read_text().replace('property string searchingText: LauncherSearch.query',
                                     'readonly property string searchingText: LauncherSearch.query', 1)
    source = source.replace('                onSearchingTextChanged: if (root.searchingText !== searchingText) root.searchingText = searchingText\n', '')
    source = source.replace('searchBar.searchInput.selectAll();', 'searchBar.searchInput.text = "";')
    path.write_text(source)


def fix_terminal_colors(tree):
    directory = tree / "scripts/colors"
    shutil.copyfile(Path(__file__).with_name("render_terminal.py"), directory / "render_terminal.py")
    shutil.copyfile(Path(__file__).with_name("applycolor.sh"), directory / "applycolor.sh")
    (directory / "applycolor.sh").chmod(0o755)
    path = directory / "switchwall.sh"
    source = path.read_text()
    old = '''    python3 "$SCRIPT_DIR/generate_colors_material.py" "${generate_colors_material_args[@]}" \\
        > "$STATE_DIR"/user/generated/material_colors.scss
    "$SCRIPT_DIR"/applycolor.sh'''
    new = '''    local colors_file="$STATE_DIR/user/generated/material_colors.scss"
    local temporary_colors
    temporary_colors=$(mktemp "$colors_file.XXXXXXXX") || return 1
    if ! python3 "$SCRIPT_DIR/generate_colors_material.py" "${generate_colors_material_args[@]}" > "$temporary_colors"; then
        rm -f -- "$temporary_colors"
        return 1
    fi
    mv -f -- "$temporary_colors" "$colors_file" || return 1
    "$SCRIPT_DIR"/applycolor.sh || return 1'''
    if old not in source and new not in source:
        raise SystemExit("Не удалось обновить генерацию цветов терминала")
    source = source.replace(old, new)
    path.write_text(source)


def enable_video_wallpapers(tree):
    service = tree / "services/Wallpapers.qml"
    source = service.read_text()
    source = source.replace('readonly property list<string> extensions: [ // TODO: add videos',
        '''readonly property list<string> videoExtensions: ["mp4", "webm", "mkv", "avi", "mov"]
    readonly property list<string> extensions: [''')
    source = source.replace('"avif", "bmp", "svg"\n    ]',
        '"avif", "bmp", "svg", ...root.videoExtensions\n    ]')
    service.write_text(source)
    item = tree / "modules/ii/wallpaperSelector/WallpaperDirectoryItem.qml"
    source = item.read_text()
    if "id: videoPreview" not in source:
        source = source.replace("import QtQuick\n", "import QtQuick\nimport Quickshell.Io\n")
        source = source.replace("property bool useThumbnail: Images.isValidImageByName(fileModelData.fileName)",
            '''readonly property bool isVideo: !isDirectory && Wallpapers.videoExtensions.includes(fileModelData.fileName.split(".").pop().toLowerCase())
    property bool useThumbnail: isVideo || Images.isValidImageByName(fileModelData.fileName)''')
        source = source.replace("                        generateThumbnail: false",
            '''                        generateThumbnail: false
                        Process {
                            id: videoPreview
                            running: root.isVideo
                            command: ["python3", Wallpapers.videoThumbnailScriptPath, thumbnailImage.sourcePath,
                                      FileUtils.trimFileProtocol(thumbnailImage.thumbnailPath),
                                      String(Images.thumbnailSizes[thumbnailImage.thumbnailSizeName])]
                            onExited: exitCode => {
                                if (exitCode !== 0) return;
                                thumbnailImage.source = "";
                                thumbnailImage.source = thumbnailImage.thumbnailPath;
                            }
                        }''')
    if "thumbnailSizeName: root.isVideo" not in source:
        source = source.replace("                        generateThumbnail: false",
            '''                        thumbnailSizeName: root.isVideo ? "x-large" : Images.thumbnailSizeNameForDimensions(sourceSize.width, sourceSize.height)
                        generateThumbnail: false''')
    item.write_text(source)
    source = service.read_text()
    if "videoThumbnailScriptPath" not in source:
        service.write_text(source.replace("    property string thumbgenScriptPath:",
            '''    readonly property string videoThumbnailScriptPath: FileUtils.trimFileProtocol(Directories.scriptPath) + "/thumbnails/video_thumbnail.py"
    property string thumbgenScriptPath:'''))
    shutil.copyfile(Path(__file__).with_name("video_thumbnail.py"), tree / "scripts/thumbnails/video_thumbnail.py")
    for path in (tree / "modules/common/Appearance.qml", tree / "modules/ii/background/Background.qml",
                 tree / "modules/ii/background/widgets/AbstractBackgroundWidget.qml"):
        source = path.read_text()
        source = re.sub(r'(property bool wallpaperIsVideo: )(\S+)\.endsWith\("\.mp4"\).*',
                        r'\1/\.(mp4|webm|mkv|avi|mov)$/i.test(\2)', source)
        path.write_text(source)
    switch = tree / "scripts/colors/switchwall.sh"
    source = switch.read_text()
    # Wallpaper changes must not rewrite the shared Plasma and GTK settings.
    source = re.sub(r"(?ms)^    # Set GNOME color-scheme.*?^    fi\n", "", source)
    if "extension=${extension,,}" not in source:
        source = source.replace('local extension="${1##*.}"', 'local extension="${1##*.}"\n    extension=${extension,,}')
    source = source.replace("pkill -f -9 mpvpaper", 'pkill -u "$(id -u)" -x mpvpaper')
    if "printf -v video_path %q" not in source:
        source = source.replace('    local video_path=$1\n', '    local video_path=$1\n    printf -v video_path %q "$video_path"\n')
    source = source.replace(' "\\$monitor" "$video_path" &', ' "\\$monitor" $video_path &')
    source = source.replace('    mv "$RESTORE_SCRIPT.tmp" "$RESTORE_SCRIPT"\n}', '    mv "$RESTORE_SCRIPT.tmp" "$RESTORE_SCRIPT"\n    chmod +x "$RESTORE_SCRIPT"\n}')
    switch.write_text(source)


def use_bash(tree):
    config = tree / "modules/common/Config.qml"
    source = config.read_text().replace("fish -i -c", "bash -i -c")
    config.write_text(source.replace("pkexec pacman -Syu", "pkexec dnf upgrade --refresh"))
    launcher = tree / "services/LauncherSearch.qml"
    source = launcher.read_text()
    source = source.replace(
        """Quickshell.execDetached(["bash", "-c", root.query.startsWith('sudo') ? `${Config.options.apps.terminal} fish -C '${cleanedCommand}'` : cleanedCommand]);""",
        """Quickshell.execDetached(root.query.startsWith('sudo')
                    ? [...Config.options.apps.terminal.split(" "), "bash", "-ic", cleanedCommand]
                    : ["bash", "-c", cleanedCommand]);""",
    )
    launcher.write_text(source)


def preserve_desktop_theme(tree):
    config = tree / "modules/common/Config.qml"
    config.write_text(config.read_text().replace("property bool enableQtApps: true",
                                                 "property bool enableQtApps: false"))
    matugen = tree.parents[1] / "matugen/config.toml"
    if matugen.exists():
        source = re.sub(r"(?ms)^\[templates\.gtk[34]\]\n.*?(?=^\[|\Z)", "", matugen.read_text())
        matugen.write_text(source)


def migrate_app_commands(source, target):
    if not source.is_file():
        return
    settings = json.loads(source.read_text())
    apps = settings.get("apps", {})
    theming = settings.setdefault("appearance", {}).setdefault("wallpaperTheming", {})
    changed = theming.get("enableQtApps") is not False
    theming["enableQtApps"] = False
    for key, command in (("changePassword", "passwd"), ("update", "pkexec pacman -Syu")):
        if apps.get(key) == f"kitty -1 --hold=yes fish -i -c '{command}'":
            if key == "update":
                command = "pkexec dnf upgrade --refresh"
            apps[key] = f"kitty -1 --hold=yes bash -i -c '{command}'"
            changed = True
    if changed:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(settings, ensure_ascii=False, indent=4) + "\n")
        shutil.copymode(source, target)


if __name__ == "__main__":
    config = Path(sys.argv[1])
    load_shapes(config)
    adapt_qt(config)
    fix_search_bindings(config)
    fix_terminal_colors(config)
    enable_video_wallpapers(config)
    preserve_desktop_theme(config)
    use_bash(config)
    if len(sys.argv) > 2:
        migrate_app_commands(Path(sys.argv[2]), config.parents[1] / "illogical-impulse/config.json")
    guard_random_wallpapers(config)
