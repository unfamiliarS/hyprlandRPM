"""Stage the Qt 5 platform theme and the RED OS application launchers."""

import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
from configparser import ConfigParser

from PySide2.QtCore import QSettings
from PySide2.QtGui import QFont


SOURCE = Path(__file__).resolve().parent
HOME = Path.home()
CONFIG = Path(os.environ["XDG_CONFIG_HOME"])
KDE_PROFILE = Path("/usr/share/kde-settings/kde-profile/default")
APPLICATIONS = {
    "redos-dispatcher": "ru.redsoft.dispatcher.desktop",
    "redos-security-manager-gui": "ru.redsoft.SecurityManager.desktop",
}


def prepare_desktop(conf):
    """Use RED OS defaults while preserving unrelated KDE settings."""
    settings = conf / "kdeglobals"
    current = CONFIG / "kdeglobals"
    scheme = Path("/usr/share/color-schemes/RedOSDark.colors")
    if current.is_file():
        # Replace only the color groups, keeping application and dialog settings.
        pattern = r"(?ms)^\[(?:Colors:.*?|ColorEffects:.*?|WM)\]\n.*?(?=^\[|\Z)"
        text = re.sub(pattern, "", current.read_text())
        settings.write_text(text.rstrip() + "\n\n" + "\n".join(re.findall(pattern, scheme.read_text())))
    else:
        shutil.copyfile(scheme, settings)
    defaults = ConfigParser(interpolation=None)
    defaults.optionxform = str
    defaults.read([KDE_PROFILE / "share/config/kdeglobals", KDE_PROFILE / "xdg/kdeglobals"])
    def write(group, key, value):
        subprocess.run(["kwriteconfig6", "--file", str(settings), "--group", group,
                        "--key", key, value], check=True)
    for key in ("font", "fixed", "menuFont", "smallestReadableFont", "toolBarFont", "desktopFont"):
        write("General", key, defaults["General"][key])
    write("WM", "activeFont", defaults["WM"]["activeFont"])
    write("KDE", "widgetStyle", "Breeze")
    write("KDE", "LookAndFeelPackage", "org.kde.redos-dark.desktop")
    write("KDE", "SingleClick", defaults["KDE"]["SingleClick"])
    write("General", "ColorScheme", "RedOSDark")
    write("Icons", "Theme", "Papirus-Dark")
    for group in ("MainToolbarIcons", "ToolbarIcons"):
        write(group, "Size", "16")
    for key in ("ToolButtonStyle", "ToolButtonStyleOtherToolbars"):
        write("Toolbar style", key, "NoText")
    for key in ("TerminalApplication", "XftHintStyle", "XftSubPixel", "LastUsedCustomAccentColor", "ColorSchemeHash"):
        subprocess.run(["kwriteconfig6", "--file", str(settings), "--group", "General",
                        "--key", key, "--delete"], check=True)
    return defaults["General"]


def prepare_qt5ct(conf, theme, fonts):
    settings = conf / "qt5ct/qt5ct.conf"
    settings.parent.mkdir(parents=True, exist_ok=True)
    colors = settings.parent / "colors"
    colors.mkdir(exist_ok=True)
    for name in ("RedOSDark", "RedOSLight"):
        shutil.copyfile(SOURCE / f"{name}.conf", colors / f"{name}.conf")
    current = CONFIG / "qt5ct/qt5ct.conf"
    text = current.read_text() if current.exists() else ""
    # Keep unrelated settings and serialize the distribution fonts as QFont.
    appearance = {
        "style": "Breeze",
        "icon_theme": "Papirus-Light" if theme == "RedOSLight" else "Papirus-Dark",
        "custom_palette": "true",
        "color_scheme_path": str(CONFIG / f"qt5ct/colors/{theme}.conf"),
    }
    if not re.search(r"(?m)^\[Appearance\]$", text):
        text = "[Appearance]\n" + text
    start = text.index("[Appearance]") + len("[Appearance]")
    end = text.find("\n[", start)
    if end == -1:
        end = len(text)
    section = text[start:end]
    for key, value in appearance.items():
        section = re.sub(rf"(?m)^{key}=.*\n?", "", section)
    lines = "".join(f"\n{k}={v}" for k, v in appearance.items())
    settings.write_text(text[:start] + lines + "\n" + section.strip("\n") + text[end:])
    qt = QSettings(str(settings), QSettings.IniFormat)
    for key, name in (("general", "font"), ("fixed", "fixed")):
        font = QFont()
        if not font.fromString(fonts[name]):
            raise ValueError(f"Invalid RED OS font: {fonts[name]}")
        qt.setValue(f"Fonts/{key}", font)
    qt.sync()


def prepare_launchers(stage, theme):
    profile = stage / ".config/redos-qt5"
    profile.mkdir(exist_ok=True)
    shutil.copyfile(f"/usr/share/color-schemes/{theme}.colors", profile / "kdeglobals")
    (profile / "qt5ct").symlink_to("../qt5ct")
    for name, desktop in APPLICATIONS.items():
        system_entry = Path("/usr/share/applications") / desktop
        if not system_entry.is_file() or not (Path("/usr/bin") / name).is_file():
            continue
        launcher = stage / ".local/bin" / name
        launcher.parent.mkdir(parents=True, exist_ok=True)
        launcher.write_text(
            "#!/bin/bash\n"
            f"export XDG_CONFIG_HOME={shlex.quote(str(CONFIG / 'redos-qt5'))}\n"
            "export QT_QPA_PLATFORMTHEME=qt5ct\n"
            f'exec /usr/bin/{name} "$@"\n'
        )
        launcher.chmod(0o755)
        entry = stage / ".local/share/applications" / desktop
        entry.parent.mkdir(parents=True, exist_ok=True)
        command = HOME / ".local/bin" / name
        entry.write_text(re.sub(r"(?m)^Exec=.*$", f'Exec="{command}"', system_entry.read_text()))


def main(stage):
    theme = os.environ.get("REDOS_QT5_THEME", "RedOSDark")
    if theme not in ("RedOSDark", "RedOSLight"):
        raise SystemExit("REDOS_QT5_THEME должен быть RedOSDark или RedOSLight")
    conf = stage / ".config"
    fonts = prepare_desktop(conf)
    prepare_qt5ct(conf, theme, fonts)
    prepare_launchers(stage, theme)
    build = stage / "qt5-build"
    build.mkdir()
    subprocess.run(["qmake-qt5", str(SOURCE / "qt5-theme.pro")], cwd=build, check=True)
    subprocess.run(["make"], cwd=build, check=True)
    plugins = Path(".local/lib/qt5-redos/plugins")
    shutil.copytree(build / "plugins", stage / plugins)
    env = conf / "hypr/custom/env.conf"
    text = re.sub(r"(?m)^env\s*=\s*(?:QT_QPA_PLATFORMTHEME|QT_PLUGIN_PATH|XDG_CONFIG_DIRS|XCURSOR_THEME|XCURSOR_SIZE)\s*,.*\n?", "", env.read_text())
    env.write_text(text.rstrip() + "\n\n"
                   "env = QT_QPA_PLATFORMTHEME,kde\n"
                   f"env = QT_PLUGIN_PATH,{HOME / plugins}\n"
                   f"env = XDG_CONFIG_DIRS,/etc/xdg:{KDE_PROFILE}/xdg\n"
                   "env = XCURSOR_THEME,RedOS-Cursors-Light\n"
                   "env = XCURSOR_SIZE,24\n")
    execs = conf / "hypr/hyprland/execs.conf"
    execs.write_text(execs.read_text().replace("Bibata-Modern-Classic", "RedOS-Cursors-Light"))


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
