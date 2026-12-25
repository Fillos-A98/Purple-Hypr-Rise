"""Install a fixed set of desktop files, preserving local customizations."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
HOME = Path.home()
STATE = HOME / ".local/state/purple-hypr-rise"
MANIFEST = STATE / "installed.json"
HOOK = b"""#!/bin/sh
# Purple Hypr Rise: only update after merges in this checkout.
exec ./install.sh
"""

# Explicit paths keep local wallpapers, caches, shell files and services out.
CONFIG = """
cava/config
cava/shaders/bar_spectrum.frag
cava/shaders/eye_of_phi.frag
cava/shaders/northern_lights.frag
cava/shaders/orion_circle.frag
cava/shaders/orion_circle_rotate.frag
cava/shaders/orion_saturn_core.frag
cava/shaders/orion_saturn_subring.frag
cava/shaders/pass_through.vert
cava/shaders/spectrogram.frag
cava/shaders/winamp_line_style_spectrum.frag
cava/themes/solarized_dark
cava/themes/tricolor
fastfetch/config.jsonc
hypr/hyprland.lua
hypr/hyprlauncher.conf
hypr/hyprtoolkit.conf
hypr/wallpapers/wallpaper22.png
kitty/kitty.conf
qt6ct/qt6ct.conf
swappy/config
swaync/config.json
swaync/style.css
waybar/config.jsonc
waybar/style.css
waybar/scripts/arch-server-status.py
waybar/scripts/clock-tools.py
waybar/scripts/codex-usage.py
waybar/scripts/soft-chime.wav
waybar/scripts/speed_test.py
waybar/scripts/tray.py
waybar/scripts/tray_calendar.py
waybar/scripts/wallpaper.py
""".split()


def files():
    config = ROOT / "config"
    for name in CONFIG:
        yield config / name, Path(".config") / name
    for name in ("purple-settings", "ee-preset-overlay"):
        yield ROOT / "scripts" / name, Path(".local/bin") / name
    for name in ("applications/org.fillos.PurpleSettings.desktop",
                 "color-schemes/HyprLavender.colors"):
        yield ROOT / "assets" / name, Path(".local/share") / name


def signature(path):
    return [hashlib.sha256(path.read_bytes()).hexdigest(), stat.S_IMODE(path.stat().st_mode)]


def write(path, content, mode):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        tmp = Path(stream.name)
        try:
            stream.write(content)
            stream.flush()
            tmp.chmod(mode)
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)


def hooks_path():
    def git(*args):
        return subprocess.run(["git", "-C", ROOT, *args], capture_output=True, text=True)
    if git("rev-parse", "--show-toplevel").stdout.strip() != str(ROOT):
        raise ValueError("--auto needs a Git checkout")
    if git("config", "--get", "core.hooksPath").returncode != 1:
        raise ValueError("Custom core.hooksPath detected. Run ./install.sh manually.")
    result = git("rev-parse", "--absolute-git-dir")
    path = ROOT / ".git"
    if result.stdout.strip() != str(path) or path.is_symlink() or (path / "hooks").is_symlink():
        raise ValueError("Automatic updates require a regular, standalone clone")
    hook = path / "hooks/post-merge"
    if hook.is_symlink() or (hook.exists() and hook.read_bytes() != HOOK):
        raise ValueError("Existing post-merge hook left untouched. Run ./install.sh manually.")
    return hook


def sync(args):
    hook = hooks_path() if args.auto or args.no_auto else None
    if args.no_auto:
        if hook.exists():
            print("Disable post-merge updates")
            if not args.dry_run:
                saved = Path(tempfile.mkdtemp(prefix="hook-", dir=STATE))
                shutil.move(hook, saved / "post-merge")
                print("Previous hook:", saved)
        return
    if MANIFEST.is_symlink():
        raise ValueError("Refusing a linked install manifest")
    state = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    if not isinstance(state, dict):
        raise ValueError("Invalid install manifest")
    pending = []
    kept = 0
    for source, rel in files():
        if not source.is_file() or source.is_symlink() or source.resolve() != source:
            raise ValueError(f"Missing or linked source: {source}")
        path = HOME / rel
        key = str(rel)
        if path.is_symlink() or path.parent.resolve() != path.parent or (path.exists() and not path.is_file()):
            print("SKIP linked or special path", rel)
            kept += 1
            continue
        desired = signature(source)
        current = signature(path) if path.exists() else None
        if current == desired:
            state[key] = desired
            continue
        if current and current != state.get(key) and not args.replace:
            print("KEEP local", rel)
            kept += 1
            continue
        print("UPDATE" if current else "CREATE", rel)
        pending.append((source, rel, current, desired))

    def backup(rel):
        nonlocal snapshot
        if snapshot is None:
            snapshot = Path(tempfile.mkdtemp(prefix=time.strftime("%Y%m%d-%H%M%S-"), dir=STATE))
            print("Backup:", snapshot)
        dest = snapshot / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(HOME / rel, dest)

    snapshot = None
    if not args.dry_run:
        for _, rel, current, _ in pending:
            if current:
                backup(rel)
        for source, rel, current, desired in pending:
            target = HOME / rel
            if (target.is_symlink() or target.parent.resolve() != target.parent or
                    (signature(target) if target.exists() else None) != current):
                raise ValueError(f"Destination changed during installation: {rel}. Run again.")
            write(target, source.read_bytes(), desired[1])
            if signature(target) != desired:
                raise ValueError(f"Verification failed: {rel}")
            state[str(rel)] = desired
        content = (json.dumps(state, indent=2, sort_keys=True) + "\n").encode()
        if not MANIFEST.exists() or MANIFEST.read_bytes() != content:
            write(MANIFEST, content, 0o600)

    if hook:
        print("Enable post-merge updates")
        if not args.dry_run and not hook.exists():
            write(hook, HOOK, 0o755)
    print("Dry run." if args.dry_run else "Done.", len(pending), "changes,", kept, "local paths preserved.")
    if kept:
        print("Review KEEP entries before using --replace. Linked paths are always skipped.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="show the plan without writing files")
    parser.add_argument("--replace", action="store_true", help="back up and overwrite conflicting regular files")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--auto", action="store_true", help="install a post-merge hook in this clone")
    group.add_argument("--no-auto", action="store_true", help="disable this installer’s post-merge hook")
    args = parser.parse_args()
    if STATE.resolve() != STATE:
        raise ValueError("Refusing a linked state directory")
    if args.dry_run:
        sync(args)
        return
    if os.geteuid() == 0:
        raise ValueError("Run as your desktop user without sudo")
    STATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (STATE / "install.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        sync(args)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        sys.exit(f"Install failed: {error}")
