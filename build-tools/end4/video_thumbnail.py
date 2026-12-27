"""Extract a single frame for the end-4 wallpaper selector."""

from pathlib import Path
import subprocess
import sys
import tempfile


def main(source, target, size):
    if target.is_file() and target.stat().st_mtime_ns >= source.stat().st_mtime_ns:
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as temp:
        preview = Path(temp) / "preview.png"
        subprocess.run([
            "ffmpeg", "-nostdin", "-loglevel", "error", "-i", str(source),
            "-map", "0:v:0", "-frames:v", "1",
            "-vf", f"scale={size}:{size}:force_original_aspect_ratio=decrease",
            "-threads", "1", str(preview),
        ], check=True, timeout=20)
        preview.replace(target)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]))
