#!/usr/bin/python3 -B
"""Prepare Hyprland SRPMs and optionally rebuild them in Mock."""

import argparse
from functools import partial
from pathlib import Path
import re
import shutil
import subprocess
import sys
from urllib.parse import urlsplit

import rpm

from build_mock import add_options, run_batch


ROOT = Path(__file__).resolve().parents[1]
END4_STAGES = [
    [
        "cpptrace", "uv", "matugen", "microtex", "wf-recorder", "mpvpaper",
        "songrec", "end4-fonts", "bibata-cursor-theme", "adw-gtk3-theme", "darkly",
        "starship",
    ],
    ["quickshell"],
]
STAGES = [
    ["hyprutils", "hyprwayland-scanner", "hyprland-protocols", "glaze", "tomlplusplus"],
    ["hyprlang", "hyprgraphics", "hyprwire", "aquamarine"],
    ["hyprcursor"],
    ["hyprland"],
    [
        "xdg-desktop-portal-hyprland", "hyprlock", "hypridle", "hyprland-qt-support",
        "uwsm", "hyprtoolkit", "hyprpicker", "hyprsunset",
    ],
    [
        "hyprland-qtutils", "hyprpolkitagent", "hyprlauncher", "hyprpaper",
        "hyprpwcenter", "hyprsysteminfo", "hyprshot", "hyprland-contrib",
        "hyprland-plugins",
    ],
    ["pyprland", "hyprland-autoname-workspaces", "swww", "python-screeninfo", "python-imageio-ffmpeg"],
    ["waypaper"],
    *END4_STAGES,
]
CHANGELOG = """%changelog
* Sat Dec 26 2026 Semyon Klintsov <semen.klincov@red-soft.ru> - {version_release}
- Build for hyprland 0.54.x
"""


def prepare_spec(source):
    specs = Path(rpm.expandMacro("%{_specdir}"))
    specs.mkdir(parents=True, exist_ok=True)
    target = specs / source.name
    shutil.copyfile(source, target)
    content = target.read_text()
    content = re.split(r"(?im)^\s*%changelog\b", content, maxsplit=1)[0].rstrip()
    # Preserve the explicit base in "%autorelease -bN" from Fedora specs.
    content = re.sub(
        r"(?im)^(Release:\s*)%autorelease(?:[ \t]+-b\s*(\d+))?[ \t]*$",
        lambda match: match[1] + (match[2] or "1") + "%{?dist}",
        content,
    )
    if "%autorelease" in content or "%autochangelog" in content:
        raise ValueError(f"Не удалось заменить автоматические макросы в {source}")
    target.write_text(content + "\n")
    spec = rpm.spec(str(target))
    header = spec.sourceHeader
    release = header["release"].removesuffix(rpm.expandMacro("%{?dist}"))
    version_release = f'{header["version"]}-{release}'
    target.write_text(content + "\n\n" + CHANGELOG.format(version_release=version_release))
    return target, spec


def copy_sources(spec, directory):
    sources = Path(rpm.expandMacro("%{_sourcedir}"))
    sources.mkdir(parents=True, exist_ok=True)
    for value, _, _ in spec.sources:
        if urlsplit(value).scheme:
            continue
        local = directory / value
        if not local.is_file():
            raise FileNotFoundError(f"Не найден локальный исходник {local}")
        shutil.copyfile(local, sources / local.name)


def prepare_package(package):
    source = ROOT / package / f"{package}.spec"
    try:
        target, spec = prepare_spec(source)
    except rpm.error as error:
        raise ValueError(f"Ошибка разбора {source}: {error}") from error
    header = spec.sourceHeader
    filename = f'{header["name"]}-{header["version"]}-{header["release"]}.src.rpm'
    srpm = Path(rpm.expandMacro("%{_srcrpmdir}")) / filename
    return srpm, partial(build_srpm, source, target, spec, srpm)


def build_srpm(source, target, spec, srpm):
    copy_sources(spec, source.parent)
    subprocess.run(["spectool", "-g", "-R", str(target)], check=True)
    subprocess.run(["rpmbuild", "-bs", str(target)], check=True)
    if not srpm.is_file():
        raise FileNotFoundError(f"Не найден собранный SRPM {srpm}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    add_options(parser, "ПАКЕТ")
    parser.add_argument("--end-4", action="store_true",
                        help="Собрать только зависимости end-4/dots-hyprland 2026.05.11")
    parser.add_argument("--srpm-only", action="store_true",
                        help=f"Собрать только SRPM в {rpm.expandMacro('%{_srcrpmdir}')}")
    parser.add_argument("packages", nargs="*", help="Имена каталогов пакетов для одного этапа")
    args = parser.parse_args()
    if sum((bool(args.packages), bool(args.stage), args.end_4)) > 1:
        parser.error("Выберите список пакетов, --stage или --end-4.")
    stages = END4_STAGES if args.end_4 else STAGES
    if args.stage:
        stages = args.stage
    elif args.packages:
        stages = [args.packages]
    for stage in stages:
        for name in stage:
            if Path(name).name != name or not (ROOT / name / f"{name}.spec").is_file():
                parser.error(f"Не найден спек {name}/{name}.spec")
    return run_batch(stages, prepare_package, args.config, args.repo,
                     srpm_only=args.srpm_only, force=args.force, urgent_success=args.urgent_success)


if __name__ == "__main__":
    sys.exit(main())
