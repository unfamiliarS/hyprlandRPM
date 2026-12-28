#!/usr/bin/env python3
"""Keep one hardware-decoded mpvpaper instance per Hyprland output."""

import fcntl
import json
import logging
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

CONFIG = Path(os.getenv("XDG_CONFIG_HOME") or Path.home() / ".config")
STATE = Path(os.getenv("XDG_STATE_HOME") or Path.home() / ".local/state")
OPTIONS = ("no-audio loop hwdec=vaapi-copy scale=bilinear interpolation=no "
           "video-sync=display-resample panscan=1.0 video-scale-x=1.0 video-scale-y=1.0 "
           "video-align-x=0.5 video-align-y=0.5 load-scripts=no")
VIDEO_SUFFIXES = {".mp4", ".webm", ".mkv", ".avi", ".mov"}


def outputs():
    try:
        result = subprocess.run(["hyprctl", "-j", "monitors"], capture_output=True, text=True, timeout=3)
        if result.returncode == 0:
            return {monitor["name"] for monitor in json.loads(result.stdout)}
    except (subprocess.TimeoutExpired, json.JSONDecodeError):
        pass
    return None


def stop_player(player):
    if player.poll() is not None:
        return
    player.terminate()
    try:
        player.wait(timeout=2)
    except subprocess.TimeoutExpired:
        player.kill()
        player.wait()


def supervise(video, session):
    players = {}
    retries = {}
    stopping = False

    def stop(*_):
        nonlocal stopping
        stopping = True

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    try:
        while not stopping and session.is_dir() and video.is_file():
            monitors = outputs()
            if monitors is None:
                # Hyprland can be busy during a mode change or a config reload.
                time.sleep(1)
                continue
            now = time.monotonic()
            for name, (player, started) in list(players.items()):
                if name not in monitors:
                    stop_player(player)
                    del players[name]
                    retries.pop(name, None)
                    continue
                status = player.poll()
                if status is None:
                    continue
                del players[name]
                delay = 1 if now - started > 30 else min(30, retries.get(name, (0, 0))[1] * 2 or 1)
                retries[name] = (now + delay, delay)
                logging.warning("%s: mpvpaper PID %d exited (%d), retry in %ds",
                                name, player.pid, status, delay)
            for name in sorted(monitors - players.keys()):
                if stopping or now < retries.get(name, (0, 0))[0]:
                    continue
                player = subprocess.Popen(["mpvpaper", "-o", OPTIONS, name, str(video)],
                                          stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                          stderr=subprocess.DEVNULL)
                players[name] = (player, now)
                logging.info("%s: started mpvpaper PID %d with vaapi-copy", name, player.pid)
            time.sleep(1)
    finally:
        for player, _ in players.values():
            stop_player(player)


def main():
    session = Path(os.environ["XDG_RUNTIME_DIR"]) / "hypr" / os.environ["HYPRLAND_INSTANCE_SIGNATURE"]
    if not session.is_dir():
        return
    arg = sys.argv[1]
    if arg == "--restore":
        settings = CONFIG / "illogical-impulse/config.json"
        if not settings.is_file():
            return
        arg = json.loads(settings.read_text()).get("background", {}).get("wallpaperPath", "")
    with (session / "end4-video.lock").open("a+") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            if arg != "--stop":
                return
            lock.seek(0)
            pid = int(lock.read())
            try:
                os.kill(pid, signal.SIGTERM)
            except ProcessLookupError:
                return
            fcntl.flock(lock, fcntl.LOCK_EX)
            return
        if arg == "--stop":
            return
        video = Path(arg)
        if video.suffix.lower() not in VIDEO_SUFFIXES or not video.is_file():
            return
        log = STATE / "quickshell/video-wallpaper.log"
        log.parent.mkdir(parents=True, exist_ok=True)
        logging.basicConfig(filename=log, format="%(asctime)s %(message)s", level=logging.INFO)
        lock.seek(0)
        lock.truncate()
        lock.write(str(os.getpid()))
        lock.flush()
        supervise(video, session)


if __name__ == "__main__":
    main()
