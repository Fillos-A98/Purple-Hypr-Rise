#!/usr/bin/python
import datetime as dt
import fcntl
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time

root = Path(os.environ["XDG_RUNTIME_DIR"])
state = root / "waybar-clock.json"
icon = "󰀠"
names = {"alarm": "Alarm", "timer": "Timer", "watch": "Stopwatch"}


def duration(seconds):
    minutes, seconds = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02}"


def update(action=None, value=None, poll=False):
    with (root / "waybar-clock.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        data = json.loads(state.read_text()) if state.exists() else {}
        now = time.time()
        tick = time.clock_gettime(time.CLOCK_BOOTTIME)
        elapsed = data.get("elapsed", 0) + tick - data.get("start", tick)
        due = []
        if poll:
            for key, clock in (("alarm", now), ("timer", tick)):
                if key in data and data[key] <= clock:
                    due.append(names[key])
                    del data[key]
        if action == "alarm":
            target = dt.datetime.now().replace(hour=value[0], minute=value[1],
                                               second=0, microsecond=0)
            if target.timestamp() <= now:
                target += dt.timedelta(days=1)
            data["alarm"] = target.timestamp()
        elif action == "timer":
            data["timer"] = tick + value
        elif action == "watch":
            if "start" in data:
                data["elapsed"] = elapsed
                del data["start"]
            else:
                data["start"] = tick
        elif action == "reset":
            data.pop("start", None)
            data.pop("elapsed", None)
            elapsed = 0
        elif action:
            data.pop(action.removeprefix("off-"), None)
        if action or due:
            temp = state.with_suffix(".tmp")
            temp.write_text(json.dumps(data))
            temp.replace(state)
    if due:
        subprocess.Popen(["pw-play", "--volume=0.05", str(Path(__file__).with_name("soft-chime.wav"))],
                         stdout=subprocess.DEVNULL, start_new_session=True)
        subprocess.Popen(["notify-send", "-h", "boolean:suppress-sound:true", "-u", "critical", "-i", "alarm-symbolic",
                          " · ".join(due), "Time’s up"], stdout=subprocess.DEVNULL,
                         start_new_session=True)
    labels = {}
    if "alarm" in data:
        target = dt.datetime.fromtimestamp(data["alarm"])
        labels["alarm"] = ("Tomorrow " if target.date() > dt.date.today() else "") + target.strftime("%H:%M")
    if "timer" in data:
        labels["timer"] = duration(max(0, math.ceil(data["timer"] - tick)))
    if "start" in data or "elapsed" in data:
        labels["watch"] = duration(elapsed) + (" Ⅱ" if "start" not in data else "")
    return labels, "start" in data, elapsed


def clock_panel():
    from gi.repository import Gtk, GLib
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
    box.set_name("clock-panel")

    def row():
        line = Gtk.Box(spacing=6)
        box.add(line)
        return line

    def button(line, title, callback):
        b = Gtk.Button(label=title)
        b.set_focus_on_click(False)
        b.connect("clicked", callback)
        line.add(b)
        return b

    values, stops = {}, {}
    def section(key):
        if values:
            box.add(Gtk.Separator())
        line = row()
        line.pack_start(Gtk.Label(label=names[key], xalign=0), True, True, 0)
        values[key] = Gtk.Label()
        values[key].get_style_context().add_class("value")
        line.add(values[key])
        return row()

    def fields(line, defaults):
        result = []
        for i, number in enumerate(defaults):
            if i:
                line.add(Gtk.Label(label=":"))
            spin = Gtk.SpinButton.new_with_range(0, 23 if i == 0 else 59, 1)
            spin.set_wrap(True)
            spin.set_numeric(True)
            spin.set_width_chars(2)
            spin.connect("output", lambda s: (s.set_text(f"{s.get_value_as_int():02}"), True)[1])
            spin.set_value(number)
            line.add(spin)
            result.append(spin)
        return lambda: [s.get_value_as_int() for s in result]

    def apply(action, value=None):
        update(action, value)
        refresh()

    line = section("alarm")
    alarm = fields(line, [7, 0])
    button(line, "Set alarm", lambda _: apply("alarm", alarm()))
    stops["alarm"] = button(line, "Cancel", lambda _: apply("off-alarm"))
    line = section("timer")
    timer = fields(line, [0, 5, 0])
    def seconds():
        h, m, s = timer()
        return h * 3600 + m * 60 + s
    start = button(line, "Start", lambda _: seconds() and apply("timer", seconds()))
    stops["timer"] = button(line, "Stop", lambda _: apply("off-timer"))
    line = section("watch")
    toggle = button(line, "Start", lambda _: apply("watch"))
    button(line, "Reset", lambda _: apply("reset"))

    def refresh():
        labels, running, elapsed = update()
        for key, stop in stops.items():
            values[key].set_text(labels.get(key, "—"))
            stop.set_sensitive(key in labels)
        start.set_sensitive(bool(seconds()) and "timer" not in labels)
        toggle.set_label("Pause" if running else "Resume" if elapsed else "Start")
        values["watch"].set_text(duration(elapsed) + f".{int(elapsed*10)%10}")
        return True

    source = None

    def mapped(_):
        nonlocal source
        refresh()
        source = GLib.timeout_add(100, refresh)

    def unmapped(_):
        nonlocal source
        if source is not None:
            GLib.source_remove(source)
            source = None

    box.connect("map", mapped)
    box.connect("unmap", unmapped)
    return box


if __name__ == "__main__":
    if sys.argv[1:] != ["waybar"]:
        sys.exit("Open clock controls from the Waybar tray.")
    labels, running, _ = update(poll=True)
    tooltip = "\n".join(f"{name}   {labels.get(k, '—')}" for k, name in names.items())
    print(json.dumps({"text": icon, "tooltip": tooltip,
                      "class": "active" if running or labels.keys() - {"watch"} else "idle"}, ensure_ascii=False))
