#!/usr/bin/python
from concurrent.futures import ThreadPoolExecutor
import signal
import runpy
import json
from pathlib import Path
import subprocess as sp
import threading
import gi
import wallpaper

gi.require_version("Gtk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gtk, Gdk, GLib, GLibUnix, GdkPixbuf, GtkLayerShell as Layer
from tray_calendar import CalendarPanel
from speed_test import SpeedPanel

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
#tools, #content, tooltip {background:#1b1425; border:1px solid #8b6aa9; border-radius:12px; padding:9px;}
button {background:#322641; border:1px solid transparent; border-radius:8px;
        padding:6px 10px; min-height:26px; min-width:20px; box-shadow:none; text-shadow:none;}
button:hover {background:#463456;}
button:active {background:#60477c;}
#tools {padding:8px;}
#tools > button {min-width:72px; min-height:72px; padding:0; border-radius:13px;}
#tools .glyph {font-size:25px; min-height:32px;}
#tools > button.selected {background:#503769; border-color:#c4a1fc;}
#content {min-width:260px;}
#volume-percent {font:bold 13px "JetBrainsMono Nerd Font Mono"; min-width:32px;}
#details {font-size:14px; padding:6px 3px;}
scale trough {background:#483657; min-height:6px; border-radius:4px;}
scale highlight {background:#bc9bea; border-radius:4px;}
scale slider {background:#eadfff; min-width:16px; min-height:16px; border-radius:50%;}
#clock-panel * {font-size:14px;}
#clock-panel button, #clock-panel spinbutton {min-height:28px; padding:0 7px;}
#clock-panel spinbutton {background:#322641; border:none; border-radius:8px; padding:0;}
#clock-panel spinbutton button {padding:0 3px; min-width:18px;}
#clock-panel spinbutton entry {padding:0 4px; min-width:20px;}
#clock-panel button:disabled label {color:#94889f;}
#clock-panel .value {color:#f2d477; font-family:monospace;}
#clock-panel separator {background:#493958; min-height:1px;}
button.selected {background:#584071; border-color:#c8a6ff; transition:none;}
.up label, .limit-high label {color:#91d7a4;}
.active label, .limit-medium label {color:#f2d477;}
.down label, .limit-low label {color:#ff808b;}
.unknown label {color:#aaa5b3;}
""")
Gtk.StyleContext.add_provider_for_screen(window.get_screen(), css, 800)
panel = Gtk.Box(spacing=8)
panel.set_name("panel")
panel.set_halign(Gtk.Align.END)
panel.set_valign(Gtk.Align.START)
panel.set_margin_top(6)
panel.set_margin_end(14)
window.add(panel)


def outside(w, event):
    # Child windows (e.g. spin buttons) report their own local coordinates.
    if event.type != Gdk.EventType.BUTTON_PRESS or event.window != w.get_window():
        return False
    for widget in panel.get_children():
        rect = widget.get_allocation()
        if widget.get_visible() and rect.x <= event.x < rect.x + rect.width and rect.y <= event.y < rect.y + rect.height:
            return
    w.hide()


window.connect("button-press-event", outside)


def launch(*args):
    sp.Popen(args, start_new_session=True, stdout=sp.DEVNULL)
    window.hide()


def button(box, label, tooltip, action=None):
    b = Gtk.Button(label=label)
    b.set_focus_on_click(False)
    b.set_tooltip_text(tooltip)
    if action:
        b.connect("clicked", lambda _: action())
    box.add(b)
    return b


def show_details(button=None):
    global selected
    if selected is not None:
        selected.get_style_context().remove_class("selected")
    selected = None if selected is button else button
    details.hide()
    sound.hide()
    clock.hide()
    calendar_panel.hide()
    speed_panel.hide()
    gallery_slot.hide()
    content.hide()
    if selected is None:
        return
    selected.get_style_context().add_class("selected")
    content.show()
    if selected is speed_button:
        speed_panel.show()
    elif selected is wallpaper_button:
        gallery()
    elif selected is calendar_button:
        calendar_panel.today()
        calendar_panel.show()
    elif selected is timer:
        clock.show()
    elif selected is audio:
        sound.show()
        audio_jobs.submit(volume, revision)
    else:
        details.set_text(selected.summary)
        details.show()


def gallery():
    for page in gallery_slot.get_children():
        page.destroy()
    page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    gallery_slot.add(page)
    gallery_slot.show()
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
        grid.add(Gtk.Label(label="Add images to ~/.config/hypr"))
    for i, path in enumerate(paths):
        b = Gtk.Button()
        b.set_focus_on_click(False)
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


content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
content.set_name("content")
content.set_valign(Gtk.Align.START)
content.set_no_show_all(True)
panel.add(content)
tools = Gtk.Grid(column_spacing=6, row_spacing=6, column_homogeneous=True, row_homogeneous=True)
tools.set_name("tools")
tools.set_valign(Gtk.Align.START)
panel.add(tools)


def tool(title, glyph, action=show_details):
    b = Gtk.Button()
    b.set_focus_on_click(False)
    b.get_accessible().set_name(title)
    b.icon = Gtk.Label(label=glyph)
    b.icon.get_style_context().add_class("glyph")
    b.add(b.icon)
    b.connect("clicked", action)
    index = len(tools.get_children())
    tools.attach(b, index % 2, index // 2, 1, 1)
    return b


selected = None
details = Gtk.Label(xalign=0)
details.set_name("details")
details.set_line_wrap(True)
details.set_max_width_chars(25)
details.set_no_show_all(True)
content.add(details)
window.connect("hide", lambda _: show_details())
audio = tool("Sound", "󰕾")
volume_icon = audio.icon
percent = Gtk.Label(label="—%", xalign=1.0)
percent.set_name("volume-percent")
sound = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
content.add(sound)
slider = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1)
slider.set_draw_value(False)
slider.get_accessible().set_name("Volume")
volume_line = Gtk.Box(spacing=8)
volume_line.pack_start(slider, True, True, 0)
volume_line.add(percent)
sound.add(volume_line)
mute = button(sound, "Mute", None, lambda: change_audio("set-mute", "toggle"))
button(sound, "Open Pavucontrol", None, lambda: launch("pavucontrol"))
sound.show_all()
sound.hide()
sound.set_no_show_all(True)
clock = runpy.run_path(str(scripts / "clock-tools.py"))["clock_panel"]()
content.add(clock)
clock.show_all()
clock.hide()
clock.set_no_show_all(True)

calendar_panel = CalendarPanel()
content.add(calendar_panel)
calendar_panel.show_all()
calendar_panel.hide()
calendar_panel.set_no_show_all(True)

speed_panel = SpeedPanel()
content.add(speed_panel)
speed_panel.show_all()
speed_panel.hide()
speed_panel.set_no_show_all(True)

gallery_slot = Gtk.Box()
content.add(gallery_slot)
gallery_slot.set_no_show_all(True)
sink = "@DEFAULT_AUDIO_SINK@"
pending = 0
revision = 0


def display_volume(level, muted, version):
    if version != revision or pending:
        return
    icon = "󰖁" if muted else "󰕾" if level > 60 else "󰖀" if level > 30 else "󰕿"
    volume_icon.set_text(icon)
    percent.set_text(f"{level}%")
    mute.set_label("Unmute" if muted else "Mute")
    with slider.handler_block(slider_handler):
        slider.set_value(level)


def volume(version):
    result = sp.run(["wpctl", "get-volume", sink], capture_output=True, text=True)
    if result.returncode == 0:
        level = round(float(result.stdout.split()[1].replace(",", ".")) * 100)
        GLib.idle_add(display_volume, level, "MUTED" in result.stdout, version)


def change_audio(command, value):
    global revision
    revision += 1
    audio_jobs.submit(sp.run, ["wpctl", command, sink, value], stdout=sp.DEVNULL)
    audio_jobs.submit(volume, revision)


def commit_slider():
    global pending
    pending = 0
    change_audio("set-volume", f"{round(slider.get_value())}%")


def slider_changed(scale):
    global pending
    percent.set_text(f"{round(scale.get_value())}%")
    if not pending:
        pending = GLib.timeout_add(65, commit_slider)


slider_handler = slider.connect("value-changed", slider_changed)


def adjust(_, event):
    up = event.direction == Gdk.ScrollDirection.UP
    if event.direction == Gdk.ScrollDirection.SMOOTH:
        if not event.delta_y:
            return False
        up = event.delta_y < 0
    change_audio("set-volume", "5%+" if up else "5%-")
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
    GLib.timeout_add(seconds * 1000, refresh)


def status(script, name, interval):
    b = tool(name, "…")
    b.summary = name + "…"

    def display(data):
        b.icon.set_text(data["text"])
        b.summary = name + "\n" + data["tooltip"]
        if selected is b and b is not timer:
            details.set_text(b.summary)
        ctx = b.get_style_context()
        if getattr(b, "last_class", None) == data["class"]:
            return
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
    return b


def toggle(*_):
    if window.get_visible():
        window.hide()
    else:
        for page in gallery_slot.get_children():
            page.destroy()
        gallery_slot.hide()
        window.set_focus(None)
        window.show_all()
        audio_jobs.submit(volume, revision)
    return True


GLibUnix.signal_add(GLib.PRIORITY_DEFAULT, signal.SIGUSR1, toggle)
signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGUSR1})
periodically(audio_jobs, lambda: volume(revision), 5)
wallpaper_button = tool("Wallpapers", "󰸉")
timer = status("clock-tools.py", "Clock tools", 1)
calendar_button = tool("Calendar", "󰃭")
codex = status("codex-usage.py", "Codex", 5)
server = status("arch-server-status.py", "Server", 10)
speed_button = tool("Internet speed test", "󰓅")
settings_button = tool("Settings", "", lambda _: launch(scripts / "purple-settings"))
Gtk.main()
