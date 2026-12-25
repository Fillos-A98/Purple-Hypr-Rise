#!/usr/bin/python
import fcntl
import json
import os
from pathlib import Path
import signal
import subprocess as sp
import sys
import time

root = Path.home() / ".config/hypr"
folder = root / "wallpapers"
selection = root / ".selected-wallpaper"
extensions = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def images():
    # An image in the new folder takes priority over an older copy.
    files = {}
    for directory in (root, folder):
        if directory.is_dir():
            for path in directory.iterdir():
                if path.suffix.lower() in extensions and path.is_file():
                    files[path.name] = path
    return sorted(files.values(), key=lambda path: path.name.casefold())


def current():
    choices = {p.name: p for p in images()}
    selected = selection.read_text().strip() if selection.is_file() else ""
    return choices.get(selected) or choices.get("wallpaper22.png") or next(
        iter(choices.values()), folder / "wallpaper22.png"
    )


def backgrounds():
    layers = json.loads(sp.check_output(["hyprctl", "-j", "layers"]))
    return {item["pid"] for screen in layers.values()
            for item in screen["levels"]["0"] if item["namespace"] == "mpvpaper"}


def apply(path):
    if path not in images():
        raise ValueError(path)
    old = backgrounds()
    player = sp.Popen(["mpvpaper", "-o", "no-audio image-display-duration=inf panscan=1",
                       "*", str(path)], start_new_session=True,
                      stdout=sp.DEVNULL, stderr=sp.DEVNULL)
    try:
        for _ in range(50):
            time.sleep(.1)
            if player.poll() is not None:
                break
            if player.pid in backgrounds():
                time.sleep(.35)
                if player.poll() is None:
                    break
        else:
            raise TimeoutError("mpvpaper")
        if player.poll() is not None:
            raise RuntimeError("mpvpaper")
        if len(sys.argv) > 1:
            temp = selection.with_suffix(".tmp")
            temp.write_text(path.name)
            temp.replace(selection)
    except Exception:
        if player.poll() is None:
            player.terminate()
        raise
    for pid in old:
        proc = Path(f"/proc/{pid}")
        try:
            if proc.owner() == Path.home().owner() and (proc / "comm").read_text().strip() == "mpvpaper":
                os.kill(pid, signal.SIGTERM)
        except FileNotFoundError:
            pass


if __name__ == "__main__":
    with (Path(os.environ["XDG_RUNTIME_DIR"]) / "waybar-wallpaper.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            apply(Path(sys.argv[1]) if len(sys.argv) > 1 else current())
        except Exception as error:
            sp.run(["notify-send", "Could not change wallpaper", str(error)])
            raise
