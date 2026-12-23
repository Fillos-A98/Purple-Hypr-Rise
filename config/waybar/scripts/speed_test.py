#!/usr/bin/python
"""Measure HTTPS throughput to Cloudflare. Run directly or from the Waybar tray."""
from http.client import HTTPSConnection, HTTPException
import json
import socket
from threading import Event, Thread
from time import monotonic, time_ns

HOST = "speed.cloudflare.com"
LIMIT = 64_000_000
WARMUP = 1024
CHUNK = bytes(65536)


class Cancelled(Exception):
    pass


class SpeedTest:
    def __init__(self):
        self.stop = Event()
        self.conn = HTTPSConnection(HOST, timeout=8)

    def cancel(self):
        self.stop.set()
        sock = self.conn.sock
        if sock:
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

    def check(self):
        if self.stop.is_set():
            raise Cancelled

    def transfer(self, upload, size, progress):
        self.check()
        if upload:
            self.conn.putrequest("POST", "/__up")
            self.conn.putheader("Content-Type", "application/octet-stream")
            self.conn.putheader("Content-Length", str(size))
            self.conn.endheaders()
            for offset in range(0, size, len(CHUNK)):
                self.check()
                self.conn.send(CHUNK[:size-offset])
        else:
            self.conn.request("GET", f"/__down?bytes={size}&t={time_ns()}",
                              headers={"Cache-Control": "no-cache"})
        with self.conn.getresponse() as response:
            if response.status != 200:
                raise HTTPException(f"HTTP {response.status}")
            count = 0
            while data := response.read(len(CHUNK)):
                self.check()
                count += len(data)
                if not upload:
                    progress(count)
            if not upload and count != size:
                raise HTTPException("Incomplete download")

    def run(self, report):
        result = {}
        try:
            self.transfer(False, WARMUP, lambda _: None)
            for phase in ("download", "upload"):
                self.check()
                report(phase, 0)
                total, size = 0, 250_000
                start = last = monotonic()

                def progress(count):
                    nonlocal last
                    now = monotonic()
                    if now - last >= .08:
                        report(phase, (total + count) * 8e-6 / (now - start))
                        last = now

                budget = LIMIT - WARMUP if phase == "download" else LIMIT
                while total < budget:
                    size = min(size, budget - total)
                    self.transfer(phase == "upload", size, progress)
                    total += size
                    elapsed = max(.001, monotonic() - start)
                    rate = total * 8e-6 / elapsed
                    report(phase, rate)
                    if elapsed >= 3.5:
                        break
                    size = max(32_000, min(8_000_000, int(.45 * total / elapsed)))
                result[phase] = round(rate, 2)
            self.check()
            return result
        finally:
            self.conn.close()


if __name__ == "__main__":
    try:
        print(json.dumps(SpeedTest().run(lambda *_: None)))
    except (OSError, HTTPException) as error:
        raise SystemExit(f"Speed test failed: {error}")
else:
    import math
    import cairo
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk, GLib

    class Gauge(Gtk.DrawingArea):
        def __init__(self, title, color):
            super().__init__()
            self.title, self.color = title, color
            self.set_size_request(218, 203)
            self.connect("draw", self.draw_dial)
            self.get_accessible().set_name(title)
            self.value = None
            self.shown = 0
            self.limit = 100
            self.animating = False

        def set_rate(self, rate):
            self.value = rate
            self.limit = next((n for n in (10, 25, 50, 100, 250, 500, 1000, 2500, 5000, 10000)
                               if rate and rate <= n), 100 if not rate else rate)
            if rate is None:
                self.shown = 0
            if not self.animating:
                self.animating = True
                GLib.timeout_add(25, self.animate)
            self.queue_draw()

        def animate(self):
            target = self.value or 0
            self.shown += (target - self.shown) * .25
            self.animating = abs(target - self.shown) > .01
            if not self.animating:
                self.shown = target
            self.queue_draw()
            return self.animating

        def draw_dial(self, _, cr):
            accent = self.color
            muted = (.68, .61, .77)
            x, y = 109, 119
            start, sweep = math.radians(145), math.radians(250)
            angle = start + sweep * min(1, self.shown / self.limit)

            def text(label, cx, cy, size, color):
                cr.select_font_face("Noto Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
                cr.set_font_size(size)
                ext = cr.text_extents(label)
                cr.set_source_rgb(*color)
                cr.move_to(cx - ext.width/2 - ext.x_bearing, cy - ext.height/2 - ext.y_bearing)
                cr.show_text(label)

            text(self.title, x, 14, 14, accent)
            cr.set_line_cap(cairo.LINE_CAP_ROUND)
            for end, color in [(start+sweep, (.25,.19,.33)), (angle, accent)]:
                cr.set_source_rgb(*color)
                cr.set_line_width(8)
                cr.new_path()
                cr.arc(x, y, 85, start, end)
                cr.stroke()
            for i in range(41):
                a = start + sweep*i/40
                major = i % 10 == 0
                cr.set_line_width(2 if major else 1)
                cr.set_source_rgb(*(accent if a <= angle else muted))
                for r, op in [(76,cr.move_to), (68 if major else 73,cr.line_to)]:
                    op(x+r*math.cos(a), y+r*math.sin(a))
                cr.stroke()
                if major:
                    text(f"{self.limit*i/40:g}", x+56*math.cos(a), y+56*math.sin(a), 10, muted)
            cr.set_source_rgb(*accent)
            cr.set_line_width(3)
            cr.move_to(x,y)
            cr.line_to(x+43*math.cos(angle), y+43*math.sin(angle))
            cr.stroke()
            cr.arc(x,y,6,0,math.tau)
            cr.fill()
            value = "—" if self.value is None else f"{self.value:.2f}"
            text(value, x, 164, 23, (.96,.93,1))
            text("Mbps", x, 189, 12, muted)

    class SpeedPanel(Gtk.Box):
        def __init__(self):
            super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8)
            self.job = None
            self.dials = {"download": Gauge("DOWNLOAD", (.74,.59,1)),
                          "upload": Gauge("UPLOAD", (.45,.89,.78))}
            row = Gtk.Box(spacing=6)
            for dial in self.dials.values():
                row.add(dial)
            self.add(row)
            self.status = Gtk.Label(label="Cloudflare · Up to 128 MB per test")
            self.add(self.status)
            self.action = Gtk.Button(label="Start test")
            self.action.connect("clicked", self.toggle)
            self.add(self.action)
            self.connect("unmap", self.cancel)

        def cancel(self, *_):
            if self.job:
                self.job.cancel()
                self.action.set_sensitive(False)
                self.status.set_text("Stopping…")

        def toggle(self, _):
            if self.job:
                self.cancel()
                return
            for dial in self.dials.values():
                dial.set_rate(None)
            self.status.set_text("Connecting to Cloudflare…")
            self.action.set_label("Stop")
            self.job = SpeedTest()
            Thread(target=self.measure, args=(self.job,), daemon=True).start()

        def measure(self, job):
            message = "Test failed · Try again"
            try:
                job.run(lambda phase, rate: GLib.idle_add(self.update_rate, phase, rate))
                message = "Cloudflare · Test complete"
            except Cancelled:
                pass
            except (OSError, HTTPException):
                message = "Connection failed · Try again"
            finally:
                GLib.idle_add(self.finish, job, message)

        def update_rate(self, phase, rate):
            self.dials[phase].set_rate(rate)
            self.status.set_text("Downloading…" if phase == "download" else "Uploading…")

        def finish(self, job, message):
            self.job = None
            self.status.set_text("Test stopped" if job.stop.is_set() else message)
            self.action.set_label("Run again")
            self.action.set_sensitive(True)
