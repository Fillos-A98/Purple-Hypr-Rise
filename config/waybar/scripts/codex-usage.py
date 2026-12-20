#!/usr/bin/env python3
"""Cached Codex App Server usage reader/refresh worker for Waybar."""
from __future__ import annotations

import datetime as dt
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import queue
import shutil
import time
import tomllib

INTERVAL = 60
ICON = ""
CACHE = Path(os.environ.get("CODEX_USAGE_CACHE", "~/.cache/waybar/codex-usage.json")).expanduser()
CODEX = os.environ.get("CODEX_BIN", "codex")


def read_cache() -> dict:
    try:
        with CACHE.open("r", encoding="utf-8") as stream:
            value = json.load(stream)
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def write_cache(value: dict) -> None:
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".codex-usage-", dir=CACHE.parent)
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(value, stream, separators=(",", ":"))
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp_name, CACHE)
        os.chmod(CACHE, 0o600)
    finally:
        try:
            os.unlink(tmp_name)
        except FileNotFoundError:
            pass


def local_time(timestamp: int | float) -> str:
    return dt.datetime.fromtimestamp(timestamp).astimezone().strftime("%Y-%m-%d %H:%M %Z")


def remaining(used_percent: int | float) -> int:
    return max(0, min(100, 100 - int(used_percent)))


def codex_model_from_config() -> str | None:
    codex_home = Path(os.environ.get("CODEX_HOME", "~/.codex")).expanduser()
    try:
        with (codex_home / "config.toml").open("rb") as stream:
            value = tomllib.load(stream)
        model = value.get("model")
        return model.strip() if isinstance(model, str) and model.strip() else None
    except (OSError, tomllib.TOMLDecodeError):
        return None


def resolve_codex() -> str:
    """Resolve the CLI even when a compositor-launched Waybar has a short PATH."""
    if os.path.sep in CODEX:
        return CODEX if Path(CODEX).is_file() else ""
    found = shutil.which(CODEX)
    if found:
        return found
    local_install = Path.home() / ".local/bin/codex"
    return str(local_install) if local_install.is_file() else ""


def rpc_requests() -> tuple[str, list[dict]]:
    """Use Codex's own auth handling; never inspect or print credential material."""
    codex = resolve_codex()
    if not codex:
        raise FileNotFoundError("Codex CLI not found")
    proc = subprocess.Popen(
        [codex, "app-server", "--listen", "stdio://"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        encoding="utf-8",
        bufsize=1,
        close_fds=True,
    )
    messages: queue.Queue[dict] = queue.Queue()

    def consume() -> None:
        assert proc.stdout is not None
        for line in proc.stdout:
            try:
                message = json.loads(line)
                if isinstance(message, dict):
                    messages.put(message)
            except (ValueError, TypeError):
                continue

    threading.Thread(target=consume, daemon=True).start()

    def send(value: dict) -> None:
        assert proc.stdin is not None
        proc.stdin.write(json.dumps(value, separators=(",", ":")) + "\n")
        proc.stdin.flush()

    def wait_for(request_id: int, deadline: float) -> dict:
        while True:
            remaining_time = deadline - time.monotonic()
            if remaining_time <= 0:
                raise TimeoutError("Codex App Server timed out")
            try:
                message = messages.get(timeout=min(remaining_time, 0.5))
            except queue.Empty:
                if proc.poll() is not None:
                    raise RuntimeError("Codex App Server exited")
                continue
            if message.get("id") == request_id:
                if "error" in message:
                    code = message["error"].get("code", "unknown")
                    raise RuntimeError(f"Codex App Server RPC error {code}")
                return message.get("result", {})

    try:
        deadline = time.monotonic() + 18
        send({
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {"clientInfo": {
                "name": "waybar-codex-usage",
                "title": "Waybar Codex Usage",
                "version": "1.0.0",
            }},
        })
        wait_for(1, deadline)
        send({"jsonrpc": "2.0", "method": "initialized", "params": {}})
        send({"jsonrpc": "2.0", "id": 2, "method": "account/rateLimits/read"})
        usage_response = wait_for(2, deadline)
        configured_model = codex_model_from_config()
        model_response = {}
        if configured_model is None:
            send({"jsonrpc": "2.0", "id": 3, "method": "model/list", "params": {}})
            model_response = wait_for(3, deadline)
        snapshot = usage_response.get("rateLimits")
        if not isinstance(snapshot, dict):
            raise RuntimeError("Codex usage data unavailable")
        windows = []
        for key, neutral_name in (("primary", "Primary"), ("secondary", "Secondary")):
            window = snapshot.get(key)
            if not isinstance(window, dict):
                continue
            used = window.get("usedPercent")
            if not isinstance(used, (int, float)):
                continue
            duration = window.get("windowDurationMins")
            label = "5-hour" if duration == 300 else "Daily" if duration == 1440 else neutral_name
            windows.append({
                "label": label,
                "durationMins": duration if isinstance(duration, int) else None,
                "remainingPercent": remaining(used),
                "resetsAt": window.get("resetsAt") if isinstance(window.get("resetsAt"), int) else None,
            })
        if not windows:
            raise RuntimeError("Codex returned no usage windows")
        model = configured_model
        source = "config"
        if model is None:
            data = model_response.get("data", [])
            if isinstance(data, list):
                default = next((entry for entry in data if isinstance(entry, dict) and entry.get("isDefault") is True), None)
                if default and isinstance(default.get("id"), str) and default["id"].strip():
                    model = default["id"].strip()
                    source = "catalog-default"
        if not model:
            raise RuntimeError("Current model unavailable from Codex configuration/catalog")
        return model, windows, source
    finally:
        try:
            if proc.stdin:
                proc.stdin.close()
        except OSError:
            pass
        if proc.poll() is None:
            proc.terminate()
        try:
            proc.wait(timeout=1)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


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
        data["lastAttempt"] = now
        data["refreshing"] = True
        data["error"] = None
        write_cache(data)
        try:
            model, windows, model_source = rpc_requests()
            data.update({
                "model": model,
                "modelSource": model_source,
                "windows": windows,
                "lastSuccess": int(time.time()),
                "error": None,
            })
        except Exception as exc:
            message = str(exc)
            if isinstance(exc, FileNotFoundError):
                message = "Codex CLI not found"
            elif isinstance(exc, TimeoutError):
                message = "Codex App Server timed out"
            elif not message.startswith("Codex "):
                message = "Could not read Codex usage data"
            data["error"] = message
        finally:
            data["refreshing"] = False
            write_cache(data)


def request_refresh_if_due(data: dict) -> None:
    try:
        due = time.time() - float(data.get("lastAttempt", 0)) >= INTERVAL
    except (TypeError, ValueError):
        due = True
    if not due:
        return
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


def waybar_output() -> None:
    data = read_cache()
    request_refresh_if_due(data)
    windows = data.get("windows")
    by_duration = {}
    if isinstance(windows, list):
        for window in windows:
            if isinstance(window, dict):
                duration = window.get("durationMins")
                if duration in (300, 1440):
                    by_duration[duration] = window

    complete = not data.get("error") and isinstance(data.get("lastSuccess"), int)
    complete = complete and all(
        isinstance(by_duration.get(duration, {}).get("remainingPercent"), int)
        and isinstance(by_duration.get(duration, {}).get("resetsAt"), int)
        for duration in (300, 1440)
    )
    if not complete:
        result = {
            "text": ICON,
            "tooltip": "Ліміти Codex зараз недоступні",
            "class": "unknown",
        }
    else:
        five_hour = by_duration[300]
        daily = by_duration[1440]
        minimum = min(five_hour["remainingPercent"], daily["remainingPercent"])
        state = "limit-low" if minimum <= 20 else "limit-medium" if minimum <= 50 else "limit-high"
        tooltip = (
            f"5-годинний ліміт\n"
            f"Залишок: {five_hour['remainingPercent']}%\n"
            f"Скидання: {local_time(five_hour['resetsAt'])}\n\n"
            f"Денний ліміт\n"
            f"Залишок: {daily['remainingPercent']}%\n"
            f"Скидання: {local_time(daily['resetsAt'])}"
        )
        result = {"text": ICON, "tooltip": tooltip, "class": state}
    print(json.dumps(result, ensure_ascii=False))

def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else "waybar"
    if mode == "refresh":
        refresh()
        return 0
    if mode == "waybar":
        waybar_output()
        return 0
    print("usage: codex-usage.py [waybar|refresh]", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
