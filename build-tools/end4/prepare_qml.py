"""Prepare the end-4 2026.05.11 QML tree for the Qt version in RED OS 8."""

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib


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
    if "extension=${extension,,}" not in source:
        source = source.replace('local extension="${1##*.}"', 'local extension="${1##*.}"\n    extension=${extension,,}')
    shutil.copyfile(Path(__file__).with_name("video_wallpaper.py"), switch.with_name("video_wallpaper.py"))
    source = re.sub(r"(?m)^VIDEO_OPTS=.*$", 'VIDEO_PLAYER="$SCRIPT_DIR/video_wallpaper.py"', source)
    source = source.replace('RESTORE_SCRIPT="$RESTORE_SCRIPT_DIR/__restore_video_wallpaper.sh"\n', "")
    start = source.index("kill_existing_mpvpaper()")
    end = source.index("set_wallpaper_path()", start)
    source = source[:start] + source[end:]
    source = source.replace("        kill_existing_mpvpaper", '        python3 "$VIDEO_PLAYER" --stop || return 1')
    start = source.index("            # Set video wallpaper")
    end = source.index("            # Extract first frame", start)
    source = source[:start] + source[end:]
    source = source.replace('                create_restore_script "$video_path"',
                            '                python3 "$VIDEO_PLAYER" "$imgpath" </dev/null >/dev/null 2>&1 &')
    source = re.sub(r"(?m)^ +remove_restore\n", "", source)
    switch.write_text(source)


def video_restore_script():
    return '''#!/usr/bin/env bash
exec python3 "${XDG_CONFIG_HOME:-$HOME/.config}/quickshell/ii/scripts/colors/video_wallpaper.py" --restore
'''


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


def remove_block(path, start, end):
    source = path.read_text()
    first = source.index(start)
    last = source.index(end, first)
    path.write_text(source[:first] + source[last:])


def fix_session_logout(tree):
    session = tree / "modules/common/functions/Session.qml"
    # Stop the session's portals before the compositor disconnects their display.
    # A user systemd instance can survive the switch to another desktop.
    remove_block(session, "    function logout() {", "    function launchTaskManager()")
    source = session.read_text().replace("    function launchTaskManager()", '''    function logout() {
        Quickshell.execDetached(["bash", "-c",
            "systemctl --user stop xdg-desktop-portal.service xdg-desktop-portal-hyprland.service xdg-desktop-portal-gtk.service; " +
            "exec hyprctl dispatch exit"
        ]);
    }

    function launchTaskManager()''')
    session.write_text(source)


def remove_window_title(tree):
    path = tree / "modules/ii/bar/ActiveWindow.qml"
    source = path.read_text()
    start = source.index("    implicitWidth: colLayout.implicitWidth")
    path.write_text(source[:start] + """    implicitWidth: appName.implicitWidth

    StyledText {
        id: appName
        anchors.verticalCenter: parent.verticalCenter
        anchors.left: parent.left
        anchors.right: parent.right
        font.pixelSize: Appearance.font.pixelSize.small
        color: Appearance.colors.colOnLayer0
        elide: Text.ElideRight
        text: root.focusingThisMonitor && root.activeWindow?.activated && root.biggestWindow
            ? root.activeWindow?.appId
            : root.biggestWindow?.class ?? Translation.tr("Desktop")
    }
}
""")


def refresh_lock_layout(tree):
    # A keyboard can reconnect during suspend without an activelayout event.
    service = tree / "services/HyprlandXkb.qml"
    source = service.read_text()
    if "function refreshLayout()" not in source:
        start = source.index("    // Find out available layouts")
        end = source.index("    Process {", start)
        source = source[:start] + """    function refreshLayout() {
        fetchLayoutsProc.running = true;
    }

""" + source[end:]
        source = source.replace(
            '                root.layoutCodes = hyprlandKeyboard["layout"].split(",");',
            '''                if (!hyprlandKeyboard) return;
                root.layoutCodes = hyprlandKeyboard["layout"].split(",");''')
        service.write_text(source)

    screen = tree / "modules/common/panels/lock/LockScreen.qml"
    source = screen.read_text()
    if "HyprlandXkb.refreshLayout();" not in source:
        source = source.replace(
            "                    lockContext.reset();",
            "                    HyprlandXkb.refreshLayout();\n                    lockContext.reset();")
        source = source.replace(
            "            lockContext.shouldReFocus();",
            "            HyprlandXkb.refreshLayout();\n            lockContext.shouldReFocus();")
        screen.write_text(source)


def configure_workspace_keys(hypr):
    keys = hypr / "hyprland/keybinds.conf"
    script = "~/.config/hypr/hyprland/scripts/workspace_action.sh"
    source = re.sub(r"(?m)^(bind\s*=\s*[^,]+,\s*[^,]+,\s*)(workspace|movetoworkspace),\s*r?([+-]\d+)\b",
                    rf"\1exec, {script} \2 \3", keys.read_text())
    keys.write_text(source)
    dest = hypr / "hyprland/scripts/workspace_action.sh"
    shutil.copyfile(Path(__file__).with_name("workspace_action.sh"), dest)
    dest.chmod(0o755)


def local_workspace_numbers(tree):
    data = tree / "services/HyprlandData.qml"
    source = data.read_text().replace("ws.id <= 100", "ws.id < 2147483647 - 1024")
    source = source.replace("        updateAll();\n    }", "        getWorkspaceRules.running = true;\n        updateAll();\n    }", 1)
    source = source.replace("            updateAll()\n", """            if (event.name === "configreloaded") getWorkspaceRules.running = true;
            updateAll()
""", 1)
    source = source.replace("    // Convenient stuff", """    property var workspaceDefaults: []

    Process {
        id: getWorkspaceRules
        command: ["hyprctl", "-j", "workspacerules"]
        stdout: StdioCollector {
            onStreamFinished: {
                const rules = JSON.parse(text).filter(rule => rule.default && rule.monitor && /^\\d+$/.test(rule.workspaceString))
                    .sort((a, b) => Number(a.workspaceString) - Number(b.workspaceString));
                root.workspaceDefaults = rules.length > 1 && rules.every((rule, i) => Number(rule.workspaceString) === i * 10 + 1)
                    ? rules.map(rule => rule.monitor) : [];
            }
        }
    }

    function localWorkspaceNumber(id, monitorName) {
        if (!workspaceDefaults.includes(monitorName)) return id;
        const page = Math.floor((id - 1) / (10 * workspaceDefaults.length));
        return page * 10 + (id - 1) % 10 + 1;
    }

    function stepWorkspace(monitorName, amount) {
        const config = Quickshell.env("XDG_CONFIG_HOME") || (Quickshell.env("HOME") + "/.config");
        Quickshell.execDetached([config + "/hypr/hyprland/scripts/workspace_action.sh",
            "workspace", amount, monitorName]);
    }

    // Convenient stuff""")
    data.write_text(source)

    bar = tree / "modules/ii/bar/Workspaces.qml"
    source = bar.read_text().replace(
        "numberMap[button.workspaceValue - 1] || button.workspaceValue",
        "numberMap[button.localNumber - 1] || button.localNumber")
    source = source.replace("                property int workspaceValue:", """                readonly property int localNumber: HyprlandData.localWorkspaceNumber(workspaceValue, root.monitor?.name)
                property int workspaceValue:""")
    for step in ("+1", "-1"):
        source = source.replace(f"Hyprland.dispatch(`workspace r{step}`)",
                                f'HyprlandData.stepWorkspace(root.monitor?.name, "{step}")')
    bar.write_text(source)

    panel = tree / "modules/ii/overview/Overview.qml"
    source = panel.read_text()
    for step in ("+1", "-1"):
        source = source.replace(f'Hyprland.dispatch("workspace r{step}")',
                                f'HyprlandData.stepWorkspace(panelWindow.monitor?.name, "{step}")')
    panel.write_text(source)

    overview = tree / "modules/ii/overview/OverviewWidget.qml"
    source = overview.read_text().replace("Math.min(100, monitor?.activeWorkspace?.id ?? 1)",
                                          "monitor?.activeWorkspace?.id ?? 1")
    source = source.replace("text: workspace.workspaceValue",
                            "text: HyprlandData.localWorkspaceNumber(workspace.workspaceValue, root.monitor?.name)")
    overview.write_text(source)


def guard_keyboard_release(tree):
    # The inactive keyboard loader also fires onActiveChanged on startup.
    # Only release keys after the keyboard has actually pressed one.
    path = tree / "services/Ydotool.qml"
    source = path.read_text()
    source = source.replace("    function releaseAllKeys() {", """    property bool hasPressedKey: false

    function releaseAllKeys() {
        if (!root.hasPressedKey) return;
        root.hasPressedKey = false;""")
    source = source.replace("    function press(keycode) {", """    function press(keycode) {
        root.hasPressedKey = true;""")
    path.write_text(source)


def restrict_wallpaper_colors(tree):
    colors = tree / "scripts/colors"
    switch = colors / "switchwall.sh"
    remove_block(switch, "handle_kde_material_you_colors()", "pre_process()")
    remove_block(switch, "    local mode_flag=", '    if [ ! -d "$CACHE_DIR"')
    remove_block(switch, "post_process()", "check_and_prompt_upscale()")
    remove_block(switch, "    # Pass screen width", "\n}")
    source = switch.read_text()
    source = source.replace('MATUGEN_DIR="$XDG_CONFIG_HOME/matugen"\n', "")
    source = source.replace('matugen "${matugen_args[@]}"',
                            'matugen --config "$SCRIPT_DIR/matugen.toml" "${matugen_args[@]}" || return 1')
    source = source.replace("App and shell theming", "Shell and terminal theming")
    source = source.replace("# Check if app and shell theming", "# Check if shell and terminal theming")
    switch.write_text(source)
    shutil.rmtree(colors / "code")
    shutil.rmtree(tree / "scripts/kvantum")

    # Use a private config even when the user has their own Matugen templates.
    matugen = tree.parents[1] / "matugen"
    templates = colors / "templates"
    templates.mkdir()
    source = tomllib.loads((matugen / "config.toml").read_text())
    installed = Path(os.environ["XDG_CONFIG_HOME"]) / "quickshell/ii/scripts/colors/templates"
    config = ["[config]", "version_check = false"]
    for name in ("m3colors", "hyprland", "hyprlock", "wallpaper"):
        template = source["templates"][name]
        relative = Path(template["input_path"]).relative_to("~/.config/matugen/templates")
        output = template["output_path"].replace("~/.config/", os.environ["XDG_CONFIG_HOME"] + "/")
        output = output.replace("~/.local/state/", os.environ["XDG_STATE_HOME"] + "/")
        config.extend(("", f"[templates.{name}]", f"input_path = {json.dumps(str(installed / relative))}",
                       f"output_path = {json.dumps(output)}"))
        (templates / relative).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(matugen / "templates" / relative, templates / relative)
    (colors / "matugen.toml").write_text("\n".join(config) + "\n")
    shutil.rmtree(matugen)

    modules = tree / "modules"
    appearance = modules / "common/Appearance.qml"
    source = appearance.read_text().replace("    id: root\n", '''    id: root
    FontLoader {
        source: "../../assets/fonts/MaterialSymbolsRounded.ttf"
    }
''', 1)
    appearance.write_text(source)
    config = modules / "common/Config.qml"
    source = config.read_text().replace("                    property bool enableQtApps: true\n", "")
    source = source.replace('property string monospace: "JetBrains Mono NF"',
                            'property string monospace: "monospace"')
    config.write_text(source)
    popup = tree / "ReloadPopup.qml"
    popup.write_text(popup.read_text().replace('font.family: "JetBrains Mono NF"', 'font.family: "monospace"'))
    advanced = modules / "settings/AdvancedConfig.qml"
    remove_block(advanced, '        ConfigSwitch {\n            buttonIcon: "tv_options_input_settings"',
                 '        ConfigSwitch {\n            buttonIcon: "terminal"')
    advanced.write_text(advanced.read_text().replace("Shell & utilities", "Shell & terminal"))


def remove_music_recognition(tree):
    modules = tree / "modules"
    android = modules / "ii/sidebarRight/quickToggles"
    (tree / "services/SongRec.qml").unlink()
    shutil.rmtree(tree / "scripts/musicRecognition")
    (modules / "common/models/quickToggles/MusicRecognitionToggle.qml").unlink()
    (android / "androidStyle/AndroidMusicRecognition.qml").unlink()
    remove_block(modules / "ii/overview/SearchBar.qml",
                 "    IconToolbarButton {\n        id: songRecButton", "\n}")
    remove_block(modules / "settings/ServicesConfig.qml",
                 '    ContentSection {\n        icon: "music_cast"',
                 '    ContentSection {\n        icon: "cell_tower"')
    remove_block(modules / "common/Config.qml", "            property JsonObject musicRecognition:",
                 "            property JsonObject search:")
    remove_block(android / "androidStyle/AndroidToggleDelegateChooser.qml",
                 '    DelegateChoice { roleValue: "musicRecognition"',
                 '    DelegateChoice { roleValue: "network"')
    remove_block(modules / "waffle/actionCenter/toggles/ActionCenterTogglesDelegateChooser.qml",
                 '    DelegateChoice {\n        roleValue: "musicRecognition"',
                 '    DelegateChoice {\n        roleValue: "network"')
    for path in (modules / "common/Config.qml", android / "AndroidQuickPanel.qml"):
        path.write_text(re.sub(r',\s*"musicRecognition"', "", path.read_text()))


def migrate_settings(source, target):
    if not source.is_file():
        return
    settings = json.loads(source.read_text())
    apps = settings.get("apps", {})
    theming = settings.get("appearance", {}).get("wallpaperTheming", {})
    changed = "enableQtApps" in theming
    theming.pop("enableQtApps", None)
    if "musicRecognition" in settings:
        del settings["musicRecognition"]
        changed = True
    for panel in (settings.get("sidebar", {}).get("quickToggles", {}).get("android", {}),
                  settings.get("waffles", {}).get("actionCenter", {})):
        toggles = panel.get("toggles", [])
        kept = [item for item in toggles if item != "musicRecognition"
                and not (isinstance(item, dict) and item.get("type") == "musicRecognition")]
        if kept != toggles:
            panel["toggles"] = kept
            changed = True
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


def prepare_config(config):
    adapt_qt(config)
    fix_search_bindings(config)
    fix_terminal_colors(config)
    enable_video_wallpapers(config)
    fix_session_logout(config)
    remove_window_title(config)
    local_workspace_numbers(config)
    refresh_lock_layout(config)
    guard_keyboard_release(config)
    restrict_wallpaper_colors(config)
    remove_music_recognition(config)
    use_bash(config)
    guard_random_wallpapers(config)


if __name__ == "__main__":
    config = Path(sys.argv[1])
    load_shapes(config)
    prepare_config(config)
    if len(sys.argv) > 2:
        migrate_settings(Path(sys.argv[2]), config.parents[1] / "illogical-impulse/config.json")
    if len(sys.argv) > 3:
        hypr = Path(sys.argv[3])
        configure_workspace_keys(hypr)
        (hypr / "custom/scripts/__restore_video_wallpaper.sh").write_text(video_restore_script())
