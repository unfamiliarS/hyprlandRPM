"""Stage the Qt 5 platform theme and the RED OS application launchers."""

import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys


SOURCE = Path(__file__).resolve().parent
HOME = Path.home()
CONFIG = Path(os.environ["XDG_CONFIG_HOME"])
APPLICATIONS = {
    "redos-dispatcher": "ru.redsoft.dispatcher.desktop",
    "redos-security-manager-gui": "ru.redsoft.SecurityManager.desktop",
}


def prepare_qt5ct(conf, theme):
    settings = conf / "qt5ct/qt5ct.conf"
    settings.parent.mkdir(parents=True, exist_ok=True)
    colors = settings.parent / "colors"
    colors.mkdir(exist_ok=True)
    for name in ("RedOSDark", "RedOSLight"):
        shutil.copyfile(SOURCE / f"{name}.conf", colors / f"{name}.conf")
    current = CONFIG / "qt5ct/qt5ct.conf"
    text = current.read_text() if current.exists() else ""
    # Keep Qt's serialized fonts and all unrelated settings verbatim.
    appearance = {
        "style": "Breeze",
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
    prepare_qt5ct(conf, theme)
    prepare_launchers(stage, theme)
    build = stage / "qt5-build"
    build.mkdir()
    subprocess.run(["qmake-qt5", str(SOURCE / "qt5-theme.pro")], cwd=build, check=True)
    subprocess.run(["make"], cwd=build, check=True)
    plugins = Path(".local/lib/qt5-redos/plugins")
    shutil.copytree(build / "plugins", stage / plugins)
    env = conf / "hypr/custom/env.conf"
    text = re.sub(r"(?m)^env\s*=\s*QT_(?:QPA_PLATFORMTHEME|PLUGIN_PATH)\s*,.*\n?", "", env.read_text())
    env.write_text(text.rstrip() + "\n\n"
                   "env = QT_QPA_PLATFORMTHEME,kde\n"
                   f"env = QT_PLUGIN_PATH,{HOME / plugins}\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
