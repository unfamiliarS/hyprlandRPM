#!/usr/bin/python3 -B
"""Rebuild SRPMs in order and refresh a local RPM repository after each build."""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import rpm


def add_options(parser, item):
    parser.add_argument("--stage", nargs="+", action="append", metavar=item,
                        help="Пакеты одного этапа. Повторите --stage для следующего этапа.")
    parser.add_argument("--config", default="redos-80-x86_64",
                        help="Профиль Mock (по умолчанию redos-80-x86_64, как в m80)")
    parser.add_argument("--force", action="store_true",
                        help="Пересобрать пакеты, даже если они уже есть в репозитории")
    parser.add_argument("--urgent-success", action="store_true",
                        help="Отправлять уведомления об успехе с высоким приоритетом")
    parser.add_argument("--repo", type=Path, default=Path("/home/hyprland"),
                        help="Каталог репозитория (по умолчанию /home/hyprland)")


def notify(message, failed=False, urgent=False):
    print(message, file=sys.stderr if failed else sys.stdout, flush=True)
    urgency = "critical" if failed or urgent else "normal"
    try:
        subprocess.run(["notify-send", "--app-name", "Сборка RPM", "-u", urgency,
                        "Сборка RPM", message], check=True, timeout=5)
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
        print(f"Не удалось отправить уведомление через notify-send: {error}",
              file=sys.stderr, flush=True)


def published_sources(repo):
    """Match binary subpackages to their SRPM, including noarch and devel-only builds."""
    transaction = rpm.TransactionSet()
    published = set()
    for path in repo.glob("*.rpm"):
        if path.name.endswith((".src.rpm", ".nosrc.rpm")):
            continue
        try:
            with path.open("rb") as stream:
                header = transaction.hdrFromFdno(stream)
        except rpm.error as error:
            raise ValueError(f"Ошибка чтения {path}: {error}") from error
        source = header["sourcerpm"]
        if source and not header["name"].endswith(("-debuginfo", "-debugsource")):
            published.add(source)
    return published


def publish(results, previous, srpm, repo):
    packages = sorted(path for path in results.glob("*.rpm")
                      if previous.get(path) != path.stat().st_ctime_ns)
    if not any(not path.name.endswith((".src.rpm", ".nosrc.rpm")) for path in packages):
        raise ValueError(f"Mock не создал бинарные RPM в {results}")
    if not any(path.name.endswith((".src.rpm", ".nosrc.rpm")) for path in packages):
        packages.append(srpm)

    # Copy under temporary names so a failed copy cannot truncate a published RPM.
    with tempfile.TemporaryDirectory(dir=repo, prefix=".publish-") as directory:
        staging = Path(directory)
        for package in packages:
            shutil.copyfile(package, staging / package.name)
        for package in packages:
            os.replace(staging / package.name, repo / package.name)
    subprocess.run(["createrepo_c", "-d", "."], cwd=repo, check=True)


def rebuild(srpm, config, repo):
    command = ["mock", "-r", config]
    root = subprocess.check_output([*command, "--print-root-path"], text=True,
                                   stdin=subprocess.DEVNULL).strip()
    results = Path(root).parent / "result"
    # Mock may keep RPMs from previous builds in the shared result directory.
    previous = {path: path.stat().st_ctime_ns for path in results.glob("*.rpm")}
    try:
        subprocess.run([*command, str(srpm)], check=True, stdin=subprocess.DEVNULL)
        publish(results, previous, srpm, repo)
    except (OSError, ValueError, subprocess.CalledProcessError, KeyboardInterrupt):
        print(f"Результаты и журналы Mock сохранены в {results}", file=sys.stderr)
        raise


def run_batch(stages, prepare, config, repo, srpm_only=False, force=False, urgent_success=False):
    total = sum(len(stage) for stage in stages)
    skipped = 0
    current = "Подготовка"
    try:
        published = set()
        if not srpm_only:
            repo = repo.resolve()
            repo.mkdir(parents=True, exist_ok=True)
            if not force:
                published = published_sources(repo)
        for number, stage in enumerate(stages, 1):
            for item in stage:
                current = f"Этап {number}/{len(stages)}, {item}"
                print(current, flush=True)
                srpm, build_source = prepare(item)
                if srpm.name in published and (repo / srpm.name).is_file():
                    print(f"Пропуск {srpm.name} — уже опубликован в {repo}", flush=True)
                    skipped += 1
                    continue
                if build_source:
                    build_source()
                if srpm_only:
                    notify(f"Собран SRPM\n{srpm}", urgent=urgent_success)
                else:
                    rebuild(srpm, config, repo)
                    published.add(srpm.name)
                    notify(f"Сборка в Mock завершена. {srpm.name} опубликован в {repo}",
                           urgent=urgent_success)
    except KeyboardInterrupt:
        notify(f"Сборка прервана. {current}", failed=True)
        return 130
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        notify(f"Сборка остановлена. {current}. {error}", failed=True)
        return 1
    if srpm_only:
        notify(f"Сборка завершена. Исходных пакетов — {total}\n{srpm.parent}",
               urgent=urgent_success)
    else:
        notify(f"Сборка завершена. Собрано — {total - skipped}, пропущено — {skipped}\n{repo}",
               urgent=urgent_success)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    add_options(parser, "SRPM")
    parser.add_argument("srpms", nargs="*", type=Path, help="Список SRPM для одного этапа")
    args = parser.parse_args()
    if args.srpms and args.stage:
        parser.error("Передайте список SRPM или используйте --stage.")
    stages = args.stage or [args.srpms]
    if not stages[0]:
        parser.error("Укажите хотя бы один SRPM.")
    for stage in stages:
        for item in stage:
            path = Path(item)
            if not path.is_file() or not path.name.endswith((".src.rpm", ".nosrc.rpm")):
                parser.error(f"Ожидался файл SRPM, получен {item}")
    return run_batch(stages, lambda item: (Path(item).resolve(), None),
                     args.config, args.repo, force=args.force, urgent_success=args.urgent_success)


if __name__ == "__main__":
    sys.exit(main())
