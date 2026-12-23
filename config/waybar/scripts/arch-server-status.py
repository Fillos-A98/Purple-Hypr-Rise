#!/usr/bin/env python3
"""Cached, nonblocking Tailscale reachability status for Arch-server."""
from __future__ import annotations

import fcntl
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

HOST = os.environ.get("WAYBAR_SERVER_HOST", "").strip()
NAME = os.environ.get("WAYBAR_SERVER_NAME", "Server")
ICON = "󰒋"
INTERVAL = 60
CACHE = Path(os.environ.get("TAILSCALE_STATUS_CACHE", "~/.cache/waybar/arch-server.json")).expanduser()
TAILSCALE = os.environ.get("TAILSCALE_BIN", "tailscale")


def read_cache() -> dict:
    try:
        with CACHE.open("r", encoding="utf-8") as stream:
            value = json.load(stream)
        return value if isinstance(value, dict) and value.get("host") == HOST else {}
    except (OSError, ValueError):
        return {}


def write_cache(value: dict) -> None:
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".arch-server-", dir=CACHE.parent)
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(value, stream, separators=(",", ":"))
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, CACHE)
        os.chmod(CACHE, 0o600)
    finally:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass


def tailscale_binary() -> str | None:
    if os.path.sep in TAILSCALE:
        return TAILSCALE if Path(TAILSCALE).is_file() else None
    return shutil.which(TAILSCALE) or ("/usr/bin/tailscale" if Path("/usr/bin/tailscale").is_file() else None)


def check_server() -> tuple[str, str]:
    binary = tailscale_binary()
    if not binary:
        return "unknown", "Tailscale CLI unavailable"
    try:
        status = subprocess.run([binary, "status", "--json"], capture_output=True, text=True, timeout=2)
        if status.returncode != 0:
            return "unknown", "Tailscale is not running"
        info = json.loads(status.stdout)
        if info.get("BackendState") != "Running":
            return "unknown", "Tailscale is not running"
    except (OSError, subprocess.TimeoutExpired, ValueError, AttributeError):
        return "unknown", "Tailscale is not running"
    try:
        ping = subprocess.run(
            [binary, "ping", "--c", "1", "--timeout", "2s", "--until-direct=false", HOST],
            capture_output=True,
            text=True,
            timeout=3,
        )
        if ping.returncode == 0 and "pong" in ping.stdout.casefold():
            return "up", "online"
        return "down", "offline"
    except subprocess.TimeoutExpired:
        return "down", "offline"
    except OSError:
        return "unknown", "Tailscale is not running"


def refresh() -> None:
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    lock_path = CACHE.with_suffix(CACHE.suffix + ".lock")
    with lock_path.open("a", encoding="utf-8") as lock:
        os.chmod(lock_path, 0o600)
        try:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        data = read_cache()
        now = int(time.time())
        if now - int(data.get("lastAttempt", 0)) < INTERVAL:
            return
        data.update({"host": HOST, "lastAttempt": now, "refreshing": True})
        write_cache(data)
        try:
            state, message = check_server()
            data.update({"state": state, "message": message, "lastSuccess": now})
        except Exception:
            data.update({"state": "unknown", "message": "Status unknown"})
        finally:
            data["refreshing"] = False
            write_cache(data)


def request_refresh_if_due(data: dict) -> None:
    try:
        due = time.time() - float(data.get("lastAttempt", 0)) >= INTERVAL
    except (TypeError, ValueError):
        due = True
    if due:
        try:
            subprocess.Popen(
                [sys.executable, str(Path(__file__).resolve()), "refresh"],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
                close_fds=True,
            )
        except OSError:
            pass


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else "waybar"
    if not HOST:
        if mode == "waybar":
            print(json.dumps({"text": ICON, "tooltip": "Set WAYBAR_SERVER_HOST to enable the server check.", "class": "unknown"}))
        return 0
    if mode == "refresh":
        refresh()
        return 0
    if mode != "waybar":
        return 2
    data = read_cache()
    request_refresh_if_due(data)
    state = data.get("state") if data.get("lastSuccess") else "unknown"
    if state not in ("up", "down", "unknown"):
        state = "unknown"
    text = {"up": "online", "down": "offline", "unknown": "status unknown"}[state]
    if state == "unknown" and data.get("message") == "Tailscale is not running":
        text = "Tailscale is not running"
    print(json.dumps({"text": ICON, "tooltip": f"{NAME}: {text}", "class": state}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
