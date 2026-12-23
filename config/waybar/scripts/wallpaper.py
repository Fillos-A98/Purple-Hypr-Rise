#!/usr/bin/python
import fcntl
import json
import os
from pathlib import Path
import signal
import subprocess as sp
import sys
import time

folder = Path.home() / ".config/hypr"
selection = folder / ".selected-wallpaper"
default = folder / "wallpaper22.png"


def current():
    if selection.exists():
        path = folder / selection.read_text()
        if path.parent == folder and path.is_file():
            return path
    return default


def backgrounds():
    layers = json.loads(sp.check_output(["hyprctl", "-j", "layers"]))
    return {item["pid"] for screen in layers.values()
            for item in screen["levels"]["0"] if item["namespace"] == "mpvpaper"}


def apply(path):
    if path.parent != folder or not path.is_file():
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
