#!/usr/bin/env python3
"""Remove the RED OS adaptation of end-4 without using upstream group or module changes."""

import argparse
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile

HOME = Path.home()
CONFIG = Path(os.getenv("XDG_CONFIG_HOME") or HOME / ".config")
DATA = Path(os.getenv("XDG_DATA_HOME") or HOME / ".local/share")
STATE = Path(os.getenv("XDG_STATE_HOME") or HOME / ".local/state")
CACHE = Path(os.getenv("XDG_CACHE_HOME") or HOME / ".cache")
DOTS = DATA / "dots-hyprland-2026.05.11"
SOURCE = DOTS / "dots/.config"
DIST = Path(__file__).resolve().parent
MARKER = CONFIG / "illogical-impulse/installed_true"
MANIFEST = STATE / "end4-install.json"
OVERRIDES = ("hypr/custom/env.conf", "hypr/custom/execs.conf", "hypr/monitors.conf")
STARSHIP = """
if [[ $- == *i* ]] && command -v starship >/dev/null 2>&1; then
    eval "$(starship init bash)"
fi
"""


def setup_script(path):
    """Upgrade cached setup scripts from before the RED OS uninstall hook."""
    text = path.read_text()
    hook = '''if [[ "$OS_GROUP_ID" == redos && "$SUBCMD_NAME" == uninstall ]]; then
  exec python3 ./sdata/dist-redos/uninstall.py "$@"
fi
'''
    if hook in text:
        return text
    anchor = 'if [[ -f "${SUBCMD_DIR}/options.sh" ]];'
    if text.count(anchor) != 1:
        raise ValueError(f"Неизвестный формат {path}")
    return text.replace(anchor, hook + anchor)


def record(stage, backup, new_venv):
    """Record the first owner of each installed file before rsync overwrites it."""
    if MANIFEST.exists():
        manifest = json.loads(MANIFEST.read_text())
    elif MARKER.exists():
        # An older installation already has its own, earlier backup.
        return
    else:
        manifest = {"files": {}, "backup": backup.name, "venv": new_venv,
                    "new_dirs": [name for name in ("quickshell/ii", "illogical-impulse")
                                 if not (CONFIG / name).exists()]}
    files = manifest["files"]
    for path in stage.rglob("*"):
        if not path.is_file():
            continue
        rel = str(path.relative_to(stage))
        target = CONFIG / rel
        if rel in OVERRIDES and target.exists():
            continue
        files.setdefault(rel, backup.name if target.exists() else None)
    temp = backup / "manifest.json"
    temp.write_text(json.dumps(manifest, indent=2) + "\n")
    temp.chmod(0o600)
    temp.replace(MANIFEST)


def run_dnf(*args):
    with tempfile.TemporaryDirectory(prefix="end4-dnf.") as tmp:
        env = dict(os.environ, LC_ALL="C", XDG_STATE_HOME=tmp)
        return subprocess.run(["dnf5", "-C", *args], env=env, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT)


def package_plan(transaction):
    # The installer passes this exact package list to DNF. Only Install actions
    # belong to end-4, including dependencies DNF pulled in for that transaction.
    install = (DIST / "install.sh").read_text()
    requested = set(re.search(r"(?ms)^packages=\(\n(.*?)^\)", install)[1].split())
    args = [str(transaction)] if transaction else ["--contains-pkgs=quickshell,matugen,mpvpaper", "1..last"]
    history = run_dnf("history", "info", *args)
    if history.returncode:
        raise ValueError("Не удалось прочитать историю DNF")
    matches = []
    for block in re.split(r"(?m)(?=^Transaction ID\s*:)", history.stdout):
        match = re.search(r"(?m)^Description\s*:\s*(.*)$", block)
        if not match or not re.search(r"(?m)^Status\s*:\s*Ok\s*$", block):
            continue
        command = shlex.split(match[1])
        if "install" not in command or "--setopt=install_weak_deps=False" not in command:
            continue
        if set(command[command.index("install") + 1:]) != requested:
            continue
        number = re.search(r"(?m)^Transaction ID\s*:\s*(\d+)", block)[1]
        names = set(re.findall(r"(?m)^\s*Install\s+(\S+?)-\d+:", block))
        matches.append((number, names))
    if not matches:
        raise ValueError("В истории DNF нет подтверждённой установки dot-4. Проверьте dnf5 history info.")
    if len(matches) > 1:
        raise ValueError("Найдено несколько установок. Выберите --transaction ID из " +
                         ", ".join(number for number, _ in matches))
    number, names = matches[0]
    installed = subprocess.check_output(["rpm", "-qa", "--qf", "%{NAME}\n"], text=True).splitlines()
    packages = sorted(names.intersection(installed))
    print(f"Транзакция DNF {number}. Установлено из неё {len(packages)} пакетов.")
    if not packages:
        return []
    preview = run_dnf("--assumeno", "remove", "--no-autoremove", *packages)
    targets = set(re.findall(r"(?m)^\s+(\S+)\s+(?:x86_64|noarch|i686|aarch64)\s+", preview.stdout))
    count = re.search(r"(?m)^\s*Removing:\s+(\d+)\s+packages?\s*$", preview.stdout)
    if targets != set(packages) or not count or int(count[1]) != len(packages):
        raise ValueError("DNF предложил другой набор пакетов. Удаление остановлено.\n" + preview.stdout)
    print(" ".join(packages))
    return packages


def legacy_files(backup):
    """Recover the managed paths for installations made before the manifest."""
    files = {}
    for folder in ("hypr", "kitty", "quickshell/ii", "starship.toml"):
        tree = SOURCE / folder
        paths = [tree] if tree.is_file() else tree.rglob("*")
        for path in paths:
            if path.is_file():
                files[str(path.relative_to(SOURCE))] = None
    for name in ("hypr/hyprpaper.conf", "hypr/custom/scripts/start-end4.sh",
                 "hypr/hyprlock/colors.conf", "quickshell/ii/scripts/colors/render_terminal.py",
                 "quickshell/ii/scripts/colors/matugen.toml", "quickshell/ii/scripts/thumbnails/video_thumbnail.py",
                 "quickshell/ii/assets/fonts/MaterialSymbolsRounded.ttf",
                 "quickshell/ii/assets/fonts/MaterialSymbolsRounded.LICENSE"):
        files[name] = None
    for rel in OVERRIDES:
        path = CONFIG / rel
        if not path.exists():
            continue
        # The old installer copied these only when absent. Check creation time
        # against the first backup, or the original template before a tray edit.
        birth = int(subprocess.check_output(["stat", "-c", "%W", path]))
        original = path
        if rel.endswith("execs.conf"):
            copies = sorted(STATE.glob("hypr-tray-backup.*/execs.conf"))
            if copies:
                original = copies[0]
        if (backup and birth and abs(birth - backup.stat().st_mtime) < 10) or (
                original.read_bytes() == (SOURCE / rel).read_bytes()):
            continue
        files.pop(rel, None)
        print(f"Сохранить пользовательский файл {path}")
    if backup:
        for path in (backup / "config").rglob("*"):
            if path.is_file():
                files[str(path.relative_to(backup / "config"))] = backup.name
    return files


def plan_files():
    changes = {}
    if not MARKER.exists() and not MANIFEST.exists():
        if DOTS.exists() and (DOTS / "sdata/dist-redos/install.sh").exists():
            changes[DOTS] = None
        return changes
    if not SOURCE.is_dir():
        raise ValueError(f"Отсутствуют исходники {SOURCE}")
    backups = sorted((p for p in STATE.glob("end4-backup.*") if (p / "config").is_dir()),
                     key=lambda p: p.stat().st_mtime)
    if MANIFEST.exists():
        manifest = json.loads(MANIFEST.read_text())
        backup = STATE / manifest["backup"]
        files = manifest["files"]
        new_dirs = manifest["new_dirs"]
        new_venv = manifest["venv"]
        changes[MANIFEST] = None
    else:
        backup = backups[0] if backups else None
        files = legacy_files(backup)
        new_dirs = ["quickshell/ii", "illogical-impulse"]
        new_venv = True
        print("Установка без реестра. Используются исходные шаблоны и первая резервная копия.")
    for name in new_dirs:
        if name not in ("quickshell/ii", "illogical-impulse"):
            raise ValueError("Неизвестный каталог в реестре установки")
        changes[CONFIG / name] = None
    for rel, origin in files.items():
        relative = Path(rel)
        if relative.is_absolute() or ".." in relative.parts or relative.parts[0] not in (
                "quickshell", "illogical-impulse", "hypr", "kitty", "starship.toml"):
            raise ValueError(f"Недопустимый путь {rel}")
        target = CONFIG / relative
        if any(parent in changes for parent in target.parents):
            continue
        previous = STATE / origin / "config" / relative if origin else None
        if previous and not previous.is_file():
            raise ValueError(f"Отсутствует исходный файл {previous}")
        changes[target] = previous
    if "illogical-impulse" not in new_dirs:
        changes[MARKER] = None
    changes[CONFIG / "hypr/custom/scripts/mpvpaper_thumbnails"] = None
    changes[STATE / "quickshell/ii.log"] = None
    changes[STATE / "quickshell/video-wallpaper.log"] = None
    changes[STATE / "quickshell/user"] = None
    changes[STATE / "quickshell/states.json"] = None
    if new_venv:
        changes[STATE / "quickshell/.venv"] = None
    for name in ("user", "media", "notifications"):
        changes[CACHE / "quickshell" / name] = None
    for path in (CACHE / "quickshell").glob("*"):
        if path.name.startswith(("_qt_QGfxShaderBuilder_", "qtpipelinecache-")):
            changes[path] = None
    if not (CONFIG / "quickshell").exists() or set((CONFIG / "quickshell").iterdir()) <= {CONFIG / "quickshell/ii"}:
        for path in (Path("/tmp/quickshell"), Path("/tmp/thumbgen.log")):
            if path.exists() and path.lstat().st_uid == os.getuid():
                changes[path] = None
    changes[DOTS] = None
    bash = HOME / ".bashrc"
    if bash.is_file() and STARSHIP in bash.read_text():
        text = bash.read_text()
        old = backup / ".bashrc" if backup else None
        if old and old.is_file() and text == old.read_text() + "\n" + STARSHIP:
            changes[bash] = old
        else:
            changes[bash] = text.replace("\n" + STARSHIP, "", 1).replace(STARSHIP, "", 1).encode()
    skin = DATA / "mc/skins/end4-dark.ini"
    mc = CONFIG / "mc/ini"
    if skin.is_file() and "description = end-4 Dark" in skin.read_text():
        changes[skin] = None
        if mc.is_file() and re.search(r"(?m)^skin=end4-dark$", mc.read_text()):
            previous = "dark"
            for old in sorted(STATE.glob("mc-theme-backup.*/ini"), key=lambda p: p.stat().st_mtime):
                match = re.search(r"(?m)^skin=(.*)$", old.read_text())
                if match and match[1] != "end4-dark":
                    previous = match[1]
                    break
            changes[mc] = re.sub(r"(?m)^skin=end4-dark$", lambda _: "skin=" + previous, mc.read_text()).encode()
    return {path: value for path, value in changes.items() if path.exists() or value is not None}


def move(path, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(path), str(destination))


def apply(changes, packages, purge):
    if os.getenv("HYPRLAND_INSTANCE_SIGNATURE") or subprocess.run(
            ["pgrep", "-u", str(os.getuid()), "-x", "Hyprland|qs|quickshell|mc|mcedit"],
            stdout=subprocess.DEVNULL).returncode == 0:
        raise ValueError("Выйдите из Hyprland и закройте Quickshell и MC. Запустите из Plasma или TTY.")
    if not changes and not packages:
        return
    STATE.mkdir(parents=True, exist_ok=True)
    archive = Path(tempfile.mkdtemp(prefix="end4-removed.", dir=STATE))
    print(f"Архив удаляемых файлов {archive}", flush=True)
    moved = []
    created = []
    try:
        for path, previous in changes.items():
            if path.is_symlink() or path.resolve() != path or (path.exists() and path.stat().st_uid != os.getuid()):
                raise ValueError(f"Проверьте владельца или ссылку {path}")
            if path.exists():
                saved = archive / path.relative_to("/")
                move(path, saved)
                moved.append((path, saved))
            if previous is not None:
                path.parent.mkdir(parents=True, exist_ok=True)
                created.append(path)
                if isinstance(previous, bytes):
                    path.write_bytes(previous)
                    path.chmod(stat.S_IMODE(saved.stat().st_mode))
                else:
                    shutil.copy2(previous, path)
        if packages:
            # DNF shows the transaction again and asks for confirmation.
            subprocess.run(["sudo", "dnf5", "-C", "remove", "--no-autoremove", *packages], check=True)
    except BaseException:
        for path in reversed(created):
            path.unlink(missing_ok=True)
        for path, saved in reversed(moved):
            move(saved, path)
        raise
    for path in sorted({p for target in changes for p in target.parents
                        if p.is_relative_to(HOME) and p not in (HOME, CONFIG, CACHE, DATA, STATE)},
                       key=lambda p: len(p.parts), reverse=True):
        if path.is_dir() and not path.is_symlink() and not any(path.iterdir()):
            path.rmdir()
    if purge:
        shutil.rmtree(archive)
        print("Архив этой операции удалён.")


def main():
    if os.geteuid() == 0:
        raise ValueError("Запускайте от своего пользователя, без sudo")
    if not all(path.is_absolute() and path.is_relative_to(HOME) and path != HOME and ".." not in path.parts
               for path in (CONFIG, DATA, STATE, CACHE)):
        raise ValueError("Для удаления нужны пользовательские XDG-каталоги внутри домашней папки")
    if len(sys.argv) == 3 and sys.argv[1] == "--update-setup":
        path = Path(sys.argv[2])
        text = setup_script(path)
        if text != path.read_text():
            with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
                updated = Path(tmp) / path.name
                updated.write_text(text)
                shutil.copymode(path, updated)
                updated.replace(path)
        return
    if len(sys.argv) == 5 and sys.argv[1] == "--record":
        record(Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4] == "true")
        return
    parser = argparse.ArgumentParser(description="Удаление dot-4 на РЕД ОС 8. По умолчанию только проверка.")
    parser.add_argument("--apply", action="store_true", help="выполнить удаление")
    parser.add_argument("--packages", action="store_true", help="включить пакеты из транзакции установки")
    parser.add_argument("--transaction", type=int, help="явно выбрать транзакцию DNF")
    parser.add_argument("--purge", action="store_true", help="удалить архив этой операции после успеха")
    args = parser.parse_args()
    if args.transaction and not args.packages:
        parser.error("--transaction требует --packages")
    if args.purge and not args.apply:
        parser.error("--purge требует --apply")
    changes = plan_files()
    packages = package_plan(args.transaction) if args.packages else []
    for package in ("cliphist", "kitty", "starship"):
        if package in packages and (CACHE / package).is_dir():
            changes[CACHE / package] = None
    for path, previous in changes.items():
        if isinstance(previous, bytes):
            print(f"Изменить  {path}")
        elif previous:
            print(f"Восстановить  {path}  ←  {previous}")
        else:
            print(f"Убрать  {path}")
    print(f"Файлов и каталогов: {len(changes)}. Пакетов: {len(packages)}.")
    if args.apply:
        apply(changes, packages, args.purge)
        print("Удаление завершено.")
    else:
        print("Только проверка. Для выполнения добавьте --apply.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        sys.exit(f"Ошибка: {error}")
