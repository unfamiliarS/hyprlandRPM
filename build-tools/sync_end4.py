#!/usr/bin/env python3
"""Offline check and update of an existing RED OS 8 end-4 installation."""

import argparse
import difflib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile

sys.dont_write_bytecode = True
VERSION = "2026.05.11"
FILES = ("install.sh", "prepare_qml.py", "render_terminal.py", "applycolor.sh",
         "video_thumbnail.py", "video_wallpaper.py", "start-end4.sh", "uninstall.py", "workspace_action.sh")
HOME = Path.home()
CONFIG = Path(os.getenv("XDG_CONFIG_HOME") or HOME / ".config")
DATA = Path(os.getenv("XDG_DATA_HOME") or HOME / ".local/share")
STATE = Path(os.getenv("XDG_STATE_HOME") or HOME / ".local/state")
DOTS = DATA / f"dots-hyprland-{VERSION}"
BASE = DOTS / "dots/.config"
INSTALLER = DOTS / "sdata/dist-redos"
HYPR = CONFIG / "hypr"
SHELL = CONFIG / "quickshell/ii"
PACKAGES = ("hyprland", "aquamarine", "hypridle", "hyprsunset", "quickshell", "mpvpaper")


def packages():
    result = subprocess.run(["rpm", "-q", "--qf", "%{NAME} %{VERSION}-%{RELEASE} %{PAYLOADDIGEST}\\n",
                             *PACKAGES], stdout=subprocess.PIPE, text=True)
    installed = {}
    for line in result.stdout.splitlines():
        fields = line.split()
        if len(fields) == 3 and fields[0] in PACKAGES:
            name, version, digest = fields
            installed[name] = (version, digest)
    return installed


def check_packages():
    reference = {}
    if zipfile.is_zipfile(sys.argv[0]):
        with zipfile.ZipFile(sys.argv[0]) as bundle:
            reference = json.loads(bundle.read("rpm.json"))
    installed = packages()
    for name in PACKAGES:
        if name not in installed:
            print(f"Отсутствует RPM {name}")
            continue
        version, digest = installed[name]
        status = ""
        if name in reference and digest != "(none)" and reference[name][1] != "(none)":
            status = "совпадает" if digest == reference[name][1] else "другая сборка"
        print(f"RPM  {name} {version}  {status}")


def export(destination):
    with destination.open("xb") as file:
        file.write(b"#!/usr/bin/env python3\n")
        with zipfile.ZipFile(file, "w", zipfile.ZIP_DEFLATED) as bundle:
            bundle.write(__file__, "__main__.py")
            bundle.writestr("rpm.json", json.dumps(packages()))
            for name in FILES:
                bundle.write(Path(__file__).parent / "end4" / name, "end4/" + name)
    destination.chmod(0o755)
    print(f"Переносимый скрипт {destination}")


def sources(work):
    if not zipfile.is_zipfile(sys.argv[0]):
        return Path(__file__).parent / "end4"
    directory = work / "end4"
    directory.mkdir()
    with zipfile.ZipFile(sys.argv[0]) as bundle:
        for name in FILES:
            (directory / name).write_bytes(bundle.read("end4/" + name))
    return directory


def diff_lines(path, content):
    if content is None:
        return []
    text = content.decode("utf-8")
    if path == CONFIG / "AmneziaVPN.ORG/AmneziaVPN.conf":
        # Never include VPN profiles or credentials in the report.
        return re.findall(r"(?m)^[ \t]*startMinimized[ \t]*=.*$", text)
    if path.suffix == ".json":
        text = json.dumps(json.loads(text), ensure_ascii=False, indent=4, sort_keys=True)
    return text.splitlines()


class Plan:
    def __init__(self):
        self.changes = {}

    def add(self, path, content, mode=0o644):
        if path.is_symlink() or (path.exists() and not path.is_file()):
            raise ValueError(f"Проверьте тип файла {path}")
        original = path.read_bytes() if path.exists() else None
        if original == content and (content is None or not (mode & 0o111) or os.access(path, os.X_OK)):
            return
        if original is not None and not (mode & 0o111):
            mode = stat.S_IMODE(path.stat().st_mode)
        self.changes[path] = (original, content, mode)

    def report(self, summary):
        section = None
        for path, (original, content, mode) in self.changes.items():
            group = "Копия установщика для следующих установок" if path.is_relative_to(DOTS) else "Рабочая конфигурация"
            if group != section:
                print(f"\n{group}")
                section = group
            action = "Убрать" if content is None else "Добавить" if original is None else "Обновить"
            print(f"{action}  {path}")
            if summary:
                continue
            if original is not None and content is not None:
                old_mode = stat.S_IMODE(path.stat().st_mode)
                if old_mode != mode:
                    print(f"Права доступа: {old_mode:04o} → {mode:04o}")
            if original == content:
                continue
            before = diff_lines(path, original)
            after = diff_lines(path, content)
            if before == after:
                print("Изменится только форматирование файла.")
                continue
            context = 0 if path.suffix in (".ini", ".json", ".conf") else 3
            for line in difflib.unified_diff(before, after, "установлено", "после обновления",
                                             n=context, lineterm=""):
                print(line)
            print()

    def copy(self, source, target, mode=0o644):
        self.add(target, source.read_bytes(), mode)

    def apply(self):
        for path, names in ((CONFIG / "mc/ini", "mc|mcedit"),
                            (CONFIG / "AmneziaVPN.ORG/AmneziaVPN.conf", "AmneziaVPN")):
            if path in self.changes and subprocess.run(
                    ["pgrep", "-u", str(os.getuid()), "-x", names], stdout=subprocess.DEVNULL).returncode == 0:
                raise ValueError(f"Закройте {names.replace('|', ' и ')} перед изменением {path}")
        STATE.mkdir(parents=True, exist_ok=True)
        backup = Path(tempfile.mkdtemp(prefix="end4-sync.", dir=STATE))
        print(f"Резервная копия {backup}")
        for path, (original, content, _) in self.changes.items():
            if original is not None:
                saved = backup / path.relative_to("/")
                saved.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, saved)
            elif content is not None:
                with (backup / "created.txt").open("a") as created:
                    print(path, file=created)
        applied = []
        try:
            for path, (original, content, mode) in self.changes.items():
                current = path.read_bytes() if path.exists() else None
                if current != original or path.is_symlink():
                    raise ValueError(f"Файл изменился после проверки {path}")
                if content is None:
                    path.unlink()
                else:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
                        staged = Path(tmp) / path.name
                        staged.write_bytes(content)
                        staged.chmod(mode)
                        staged.replace(path)
                applied.append(path)
        except BaseException:
            for path in reversed(applied):
                saved = backup / path.relative_to("/")
                if saved.exists():
                    shutil.copy2(saved, path)
                else:
                    path.unlink()
            raise


def check_sources(directory):
    for name in FILES:
        path = directory / name
        if name.endswith(".py"):
            compile(path.read_bytes(), str(path), "exec")
        else:
            subprocess.run(["bash", "-n", path], check=True)
    print("Синтаксис скриптов проекта проверен")


def prepare_shell(plan, work, tools):
    sys.path.insert(0, str(tools))
    import prepare_qml
    os.environ.update(XDG_CONFIG_HOME=str(CONFIG), XDG_STATE_HOME=str(STATE))
    source = BASE / "quickshell/ii"
    tree = work / "quickshell/ii"
    shutil.copytree(source, tree)
    shutil.copytree(BASE / "matugen", work / "matugen")
    prepare_qml.prepare_config(tree)
    # Only files changed by the RED OS adapter belong to this update.
    for path in sorted(tree.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(tree)
        old = source / rel
        if not old.exists() or old.read_bytes() != path.read_bytes():
            if path.suffix == ".sh":
                subprocess.run(["bash", "-n", path], check=True)
            plan.copy(path, SHELL / rel, 0o755 if path.suffix == ".sh" else 0o644)
    for path in sorted(source.rglob("*")):
        rel = path.relative_to(source)
        if path.is_file() and not (tree / rel).exists():
            plan.add(SHELL / rel, None)
    settings = CONFIG / "illogical-impulse/config.json"
    migrated = work / "settings.json"
    prepare_qml.migrate_settings(settings, migrated)
    config = json.loads((migrated if migrated.exists() else settings).read_text())
    if not config.get("lock", {}).get("useHyprlock"):
        clock = config.setdefault("background", {}).setdefault("widgets", {}).setdefault("clock", {})
        if not clock.get("enable"):
            clock.update(enable=True, showOnlyWhenLocked=True)
        clock["styleLocked"] = "digital"
        clock.setdefault("digital", {})["showDate"] = True
    if config != json.loads(settings.read_text()):
        plan.add(settings, (json.dumps(config, ensure_ascii=False, indent=4) + "\n").encode())
    if config.get("appearance", {}).get("wallpaperTheming", {}).get("enableTerminal") is False:
        print("Внимание: динамическая палитра терминала отключена в настройках dot-4")


def update_ini(plan, path, section, key, value):
    text = path.read_text() if path.exists() else ""
    section_pattern = rf"(?m)^\[{re.escape(section)}\][ \t]*$"
    header = re.search(section_pattern, text)
    if not header:
        text = text.rstrip() + f"\n[{section}]\n{key}={value}\n"
    else:
        start = header.end()
        following = re.search(r"(?m)^\[", text[start:])
        end = start + following.start() if following else len(text)
        block = text[start:end]
        pattern = rf"(?m)^[ \t]*{re.escape(key)}[ \t]*=.*$"
        block, count = re.subn(pattern, f"{key}={value}", block)
        if count > 1:
            raise ValueError(f"Повтор настройки {key} в {path}")
        if not count:
            block = f"\n{key}={value}" + block
        text = text[:start] + block + text[end:]
    plan.add(path, text.lstrip("\n").encode(), 0o600)


def prepare_apps(plan, work, tools):
    custom = HYPR / "custom/execs.conf"
    commands = custom.read_text()
    vpn = Path("/usr/bin/AmneziaVPN")
    telegram = Path("/usr/bin/Telegram")
    if vpn.is_file():
        update_ini(plan, CONFIG / "AmneziaVPN.ORG/AmneziaVPN.conf", "Conf", "startMinimized", "true")
        desktop = CONFIG / "autostart/AmneziaVPN.desktop"
        entry = """[Desktop Entry]
Type=Application
Name=AmneziaVPN
Exec=/usr/bin/AmneziaVPN --autostart
Icon=/usr/share/pixmaps/AmneziaVPN.png
Terminal=false
NotShowIn=KDE;
"""
        if desktop.exists() and "AmneziaVPN" not in desktop.read_text():
            raise ValueError(f"Неизвестный ярлык {desktop}")
        plan.add(desktop, entry.encode())
    for binary, option in ((vpn, "--autostart"), (telegram, "-startintray")):
        if not binary.is_file():
            print(f"Пропуск, приложение отсутствует {binary}")
            continue
        line = f"exec-once = {binary} {option}"
        pattern = rf"(?im)^[ \t]*exec-once\s*=\s*(?:/usr/bin/)?{binary.name}\b.*$"
        commands, count = re.subn(pattern, line, commands)
        if count > 1:
            raise ValueError(f"Повтор автозапуска {binary.name} в {custom}")
        if not count:
            commands = commands.rstrip() + "\n" + line + "\n"
    plan.add(custom, commands.encode())

    if not shutil.which("mc"):
        print("Пропуск, Midnight Commander отсутствует")
        return
    palette = STATE / "quickshell/user/generated/material_colors.scss"
    if not palette.exists():
        print("Пропуск MC, сначала выберите обои в dot-4 для генерации палитры")
        return
    skin = work / "end4-dark.ini"
    subprocess.run([sys.executable, tools / "render_terminal.py", "--mc", palette, skin], check=True)
    plan.copy(skin, DATA / "mc/skins/end4-dark.ini")
    update_ini(plan, CONFIG / "mc/ini", "Midnight-Commander", "skin", "end4-dark")


def prepare_hypr(plan, work, tools):
    import prepare_qml
    for path in (HYPR / "hyprland/env.conf", HYPR / "custom/env.conf"):
        for line in path.read_text().splitlines():
            if re.match(r"^\s*env\s*=\s*(?:HYPRLAND_NO_SD_VARS\b|QT_QPA_PLATFORMTHEME\s*,\s*gtk3\b)", line):
                print(f"Проверьте локальную настройку в {path}  {line.strip()}")
    plan.copy(tools / "start-end4.sh", HYPR / "custom/scripts/start-end4.sh", 0o755)
    plan.add(HYPR / "custom/scripts/__restore_video_wallpaper.sh",
             prepare_qml.video_restore_script().encode(), 0o755)
    path = HYPR / "hyprland/execs.conf"
    text = path.read_text()
    text = re.sub(r"(?m)^exec-once\s*=.*(?:dbus-update-activation-environment|hyprctl setcursor).*\n?", "", text)
    text = re.sub(r"(?m)^exec-once\s*=\s*qs -c .*", "exec-once = ~/.config/hypr/custom/scripts/start-end4.sh", text)
    if "start-end4.sh" not in text:
        raise ValueError(f"Не найден запуск Quickshell в {path}")
    plan.add(path, text.encode())
    # Validate a copy with the user's own monitors, bindings and environment.
    staged = work / "hypr"
    shutil.copytree(HYPR, staged, symlinks=True)
    prepare_qml.configure_workspace_keys(staged)
    plan.copy(staged / "hyprland/keybinds.conf", HYPR / "hyprland/keybinds.conf")
    plan.copy(staged / "hyprland/scripts/workspace_action.sh",
              HYPR / "hyprland/scripts/workspace_action.sh", 0o755)
    for path, (_, content, _) in plan.changes.items():
        if path.is_relative_to(HYPR) and content is not None:
            target = staged / path.relative_to(HYPR)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
    result = subprocess.run(["Hyprland", "--verify-config", "-c", staged / "hyprland.conf"],
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if result.returncode or "config ok" not in result.stdout.lower():
        raise ValueError(result.stdout)
    print("Конфигурация Hyprland проверена")


def main():
    parser = argparse.ArgumentParser(description="Сравнить установленный dot-4 с адаптацией для РЕД ОС 8")
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--check", action="store_true", help="показать отличия без записи (по умолчанию)")
    actions.add_argument("--apply", action="store_true", help="применить изменения с резервной копией")
    actions.add_argument("--export", type=Path, help="создать переносимый скрипт из текущего проекта")
    parser.add_argument("--summary", action="store_true", help="показать только список файлов без построчного сравнения")
    parser.add_argument("--installer", action="store_true", help="также проверить или обновить копию установщика в sdata/dist-redos")
    args = parser.parse_args()
    if args.export:
        export(args.export)
        return
    if os.geteuid() == 0:
        raise ValueError("Запускайте от своего пользователя, без sudo")
    if not (BASE / "quickshell/ii").is_dir() or not (SHELL / "shell.qml").is_file():
        raise ValueError(f"Нужна установленная версия dot-4 {VERSION} и её исходники в {DOTS}")
    check_packages()
    with tempfile.TemporaryDirectory(prefix="end4-check.") as temp:
        work = Path(temp)
        tools = sources(work)
        check_sources(tools)
        plan = Plan()
        prepare_shell(plan, work, tools)
        prepare_apps(plan, work, tools)
        prepare_hypr(plan, work, tools)
        if args.installer:
            import uninstall
            for name in FILES:
                mode = 0o755 if name in ("applycolor.sh", "start-end4.sh", "workspace_action.sh") else 0o644
                plan.copy(tools / name, INSTALLER / name, mode)
            plan.add(DOTS / "setup", uninstall.setup_script(DOTS / "setup").encode(), 0o755)
        plan.report(args.summary)
        if not plan.changes:
            print("Все проверенные файлы совпадают.")
        elif args.apply:
            plan.apply()
            print(f"Обновлено файлов: {len(plan.changes)}.")
            if any(path.is_relative_to(CONFIG) for path in plan.changes):
                print("Перезапустите MC и войдите в Hyprland заново.")
        else:
            options = "--apply --installer" if args.installer else "--apply"
            print(f"Различий: {len(plan.changes)}. Для применения запустите с {options}.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        sys.exit(f"Ошибка: {error}")
