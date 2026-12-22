#!/usr/bin/python
from concurrent.futures import ThreadPoolExecutor
import signal
import json
from pathlib import Path
import subprocess as sp
import threading
import gi
import wallpaper

gi.require_version("Gtk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gtk, Gdk, GLib, GLibUnix, GdkPixbuf, GtkLayerShell as Layer

scripts = Path(__file__).parent
window = Gtk.Window()
Layer.init_for_window(window)
Layer.set_namespace(window, "waybar-tray")
Layer.set_layer(window, Layer.Layer.OVERLAY)
Layer.set_keyboard_mode(window, Layer.KeyboardMode.EXCLUSIVE)
for edge in (Layer.Edge.TOP, Layer.Edge.BOTTOM, Layer.Edge.LEFT, Layer.Edge.RIGHT):
    Layer.set_anchor(window, edge, True)
window.set_visual(window.get_screen().get_rgba_visual())
window.connect("destroy", Gtk.main_quit)
window.connect("key-press-event", lambda w,e: w.hide() if e.keyval == Gdk.KEY_Escape else False)
window.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
css = Gtk.CssProvider()
css.load_from_data(b"""
* {font: bold 15px "JetBrainsMono Nerd Font Propo", "SF Pro Display"; color:#dcceff;}
window {background:transparent;}
#panel, tooltip {background:#1b1425; border:1px solid #8b6aa9; border-radius:12px; padding:9px;}
button {background:#322641; border:1px solid transparent; border-radius:8px;
        padding:6px 10px; min-height:26px; min-width:20px; box-shadow:none; text-shadow:none;}
button:hover, button:focus {background:#584071;}
button.selected {border-color:#c8a6ff;}
.up label, .limit-high label {color:#91d7a4;}
.active label, .limit-medium label {color:#f2d477;}
.down label, .limit-low label {color:#ff808b;}
.unknown label {color:#aaa5b3;}
""")
Gtk.StyleContext.add_provider_for_screen(window.get_screen(), css, 800)
panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
panel.set_name("panel")
panel.set_halign(Gtk.Align.END)
panel.set_valign(Gtk.Align.START)
panel.set_margin_top(6)
panel.set_margin_end(14)
window.add(panel)


def outside(w, event):
    rect = panel.get_allocation()
    if not (rect.x <= event.x < rect.x + rect.width and rect.y <= event.y < rect.y + rect.height):
        w.hide()


window.connect("button-press-event", outside)


def launch(*args):
    sp.Popen(args, start_new_session=True, stdout=sp.DEVNULL)
    window.hide()


def button(box, label, tooltip, action=None):
    b = Gtk.Button(label=label)
    b.set_tooltip_text(tooltip)
    if action:
        b.connect("clicked", lambda _: action())
    box.add(b)
    return b


def gallery():
    row.hide()
    for page in panel.get_children()[1:]:
        page.destroy()
    page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    panel.add(page)
    button(page, "   Шпалери", "Назад", lambda: (page.hide(), row.show_all()))
    scroll = Gtk.ScrolledWindow()
    scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
    scroll.set_max_content_height(560)
    scroll.set_propagate_natural_height(True)
    page.add(scroll)
    grid = Gtk.Grid(column_spacing=7, row_spacing=7)
    scroll.add(grid)
    paths = sorted(p for p in wallpaper.folder.iterdir() if p.is_file()
                   and p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp", ".bmp"})
    previews = []
    if not paths:
        grid.add(Gtk.Label(label="Додай зображення в ~/.config/hypr"))
    for i, path in enumerate(paths):
        b = Gtk.Button()
        b.set_tooltip_text(path.name)
        b.connect("clicked", lambda _, p=path: launch(scripts / "wallpaper.py", p))
        if path == wallpaper.current():
            b.get_style_context().add_class("selected")
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        b.add(box)
        image = Gtk.Image()
        image.set_size_request(156, 88)
        box.add(image)
        label = Gtk.Label(label=path.name)
        label.set_max_width_chars(19)
        label.set_ellipsize(3)
        box.add(label)
        grid.attach(b, i % 2, i // 2, 1, 1)
        previews.append((image, path))
    page.show_all()

    def load_images():
        for image, path in previews:
            try:
                pix = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(path), 156, 88, True)
                GLib.idle_add(image.set_from_pixbuf, pix)
            except GLib.Error:
                GLib.idle_add(image.set_from_icon_name, "image-missing", Gtk.IconSize.BUTTON)
    threading.Thread(target=load_images, daemon=True).start()


row = Gtk.Box(spacing=6)
panel.add(row)
audio = button(row, "󰕾", "Звук · прокрутка ±5%", lambda: launch("pavucontrol"))
audio.connect("button-press-event", lambda _, e: launch("pavucontrol") if e.button == 3 else False)
sink = "@DEFAULT_AUDIO_SINK@"


def volume():
    result = sp.run(["wpctl", "get-volume", sink], capture_output=True, text=True)
    if result.returncode == 0:
        level = round(float(result.stdout.split()[1]) * 100)
        icon = "󰖁" if "MUTED" in result.stdout else "󰕾" if level > 60 else "󰖀" if level > 30 else "󰕿"
        GLib.idle_add(audio.set_label, f"{icon} {level}%")


def adjust(_, event):
    up = event.direction == Gdk.ScrollDirection.UP
    if event.direction == Gdk.ScrollDirection.SMOOTH:
        if not event.delta_y:
            return False
        up = event.delta_y < 0
    audio_jobs.submit(sp.run, ["wpctl", "set-volume", sink, "5%+" if up else "5%-"])
    audio_jobs.submit(volume)
    return True


audio.add_events(Gdk.EventMask.SCROLL_MASK)
audio.connect("scroll-event", adjust)

# Keep the Waybar output pipe dedicated to the clock status.
audio_jobs = ThreadPoolExecutor(max_workers=1)
jobs = ThreadPoolExecutor(max_workers=3)


def periodically(pool, task, seconds):
    future = pool.submit(task)
    def refresh():
        nonlocal future
        if future.done():
            future = pool.submit(task)
        return True
    GLib.timeout_add_seconds(seconds, refresh)


def status(script, name, interval, action=None):
    b = button(row, "…", name, action)

    def display(data):
        b.set_label(data["text"])
        b.set_tooltip_text(name + "\n" + data["tooltip"])
        ctx = b.get_style_context()
        if hasattr(b, "last_class"):
            ctx.remove_class(b.last_class)
        b.last_class = data["class"]
        ctx.add_class(b.last_class)

    def refresh():
        try:
            data = json.loads(sp.check_output([scripts / script, "waybar"], timeout=4))
        except (OSError, sp.SubprocessError, ValueError):
            data = {"text": "?", "class": "unknown", "tooltip": "—"}
        if script == "clock-tools.py":
            try:
                print(json.dumps(data), flush=True)
            except BrokenPipeError:
                GLib.idle_add(Gtk.main_quit)
        GLib.idle_add(display, data)

    periodically(jobs, refresh, interval)


def toggle(*_):
    if window.get_visible():
        window.hide()
    else:
        for page in panel.get_children()[1:]:
            page.destroy()
        window.show_all()
        audio_jobs.submit(volume)
    return True


GLibUnix.signal_add(GLib.PRIORITY_DEFAULT, signal.SIGUSR1, toggle)
signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGUSR1})
periodically(audio_jobs, volume, 5)
status("codex-usage.py", "Codex", 5)
status("arch-server-status.py", "Сервер", 10)
status("clock-tools.py", "Таймер", 1, lambda: launch(scripts / "clock-tools.py", "menu"))
button(row, "󰸉", "Вибрати шпалери", gallery)
Gtk.main()
