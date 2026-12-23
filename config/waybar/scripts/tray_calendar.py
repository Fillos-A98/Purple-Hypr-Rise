"""Waybar's Monday-first calendar and local date notes."""
import calendar
from datetime import date, timedelta
import os
from pathlib import Path
import sqlite3

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gtk

MONTHS = "January February March April May June July August September October November December".split()
DAYS = "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()
CSS = b"""
#agenda {background:#251b33; border-radius:10px; padding:10px;}
#agenda * {font-family:"JetBrainsMono Nerd Font Mono"; font-size:14px;}
#agenda button {padding:2px 5px; min-height:28px; min-width:22px; border-radius:8px;}
#agenda .month label {font-size:17px; color:#f1eaff;}
#agenda .weekday {font-size:12px; color:#aa98bd;}
#agenda .weekend {color:#dba6e7;}
#agenda .day {background:transparent; border:1px solid transparent; min-width:30px;}
#agenda .day:hover {background:#48345f;}
#agenda .outside label {color:#877696;}
#agenda .today {border-color:#bd92fa;}
#agenda .chosen {background:#d5b8ff;}
#agenda .chosen label {color:#271837;}
#agenda .noted {box-shadow:inset 0 -3px #7edfc3;}
#agenda .chosen.noted {box-shadow:inset 0 -3px #347464;}
#agenda .week {color:#bea9d2; font-size:12px;}
#agenda entry {background:#191221; border:1px solid #584170; border-radius:8px;
               padding:7px; min-height:20px; box-shadow:none;}
#agenda entry:focus {border-color:#c39aff;}
#agenda .error {color:#ff919f;}
"""


class CalendarPanel(Gtk.Box):
    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.set_name("agenda")
        css = Gtk.CssProvider()
        css.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css, 801)
        self.db = None
        self.selected = date.today()
        header = Gtk.Box(spacing=5)
        self.add(header)
        self.back = self.control(header, "‹", "Previous month", lambda: self.move(-1))
        self.title = self.control(header, "", "Choose month and year", self.change_view)
        self.title.get_style_context().add_class("month")
        self.title.set_hexpand(True)
        self.forward = self.control(header, "›", "Next month", lambda: self.move(1))
        self.control(header, "Today", "Jump to today", self.today)

        self.stack = Gtk.Stack()
        self.add(self.stack)
        grid = Gtk.Grid(column_homogeneous=True, column_spacing=3, row_spacing=3)
        self.stack.add_named(grid, "days")
        for i, name in enumerate(DAYS):
            label = Gtk.Label(label=name[:3].upper())
            label.get_style_context().add_class("weekday")
            if i >= 5:
                label.get_style_context().add_class("weekend")
            grid.attach(label, i, 0, 1, 1)
        self.cells = []
        for i in range(42):
            cell = Gtk.Button()
            cell.set_focus_on_click(False)
            cell.get_style_context().add_class("day")
            cell.connect("clicked", lambda b: self.select(b.day))
            grid.attach(cell, i % 7, i // 7 + 1, 1, 1)
            self.cells.append(cell)

        months = Gtk.Grid(column_homogeneous=True, row_homogeneous=True,
                          column_spacing=6, row_spacing=6)
        self.stack.add_named(months, "months")
        self.months = []
        for i, name in enumerate(MONTHS):
            b = Gtk.Button(label=name[:3])
            b.connect("clicked", lambda _, m=i+1: self.pick(self.year, m))
            months.attach(b, i % 3, i // 3, 1, 1)
            self.months.append(b)

        footer = Gtk.Box(spacing=6)
        self.add(footer)
        self.caption = Gtk.Label(xalign=0)
        footer.pack_start(self.caption, True, True, 0)
        self.week = Gtk.Label()
        self.week.get_style_context().add_class("week")
        footer.add(self.week)
        self.note = Gtk.Entry(placeholder_text="Add a note for this day")
        self.note.get_accessible().set_name("Day note")
        self.add(self.note)
        self.note.connect("changed", self.save)
        self.connect("map", lambda _: self.today())

    def control(self, box, text, tip, callback):
        b = Gtk.Button(label=text)
        b.set_tooltip_text(tip)
        b.set_focus_on_click(False)
        b.connect("clicked", lambda _: callback())
        box.add(b)
        return b

    def today(self):
        self.select(date.today())

    def pick(self, year, month):
        last = calendar.monthrange(year, month)[1]
        self.select(date(year, month, min(last, self.selected.day)))

    def move(self, direction):
        if self.stack.get_visible_child_name() == "months":
            self.show_year(self.year + direction)
            return
        year, m = divmod(self.selected.year * 12 + self.selected.month - 1 + direction, 12)
        if 1 < year < 9999:
            self.pick(year, m + 1)

    def change_view(self):
        if self.stack.get_visible_child_name() == "months":
            self.select(self.selected)
        else:
            self.show_year(self.selected.year)

    def show_year(self, year):
        self.year = max(2, min(year, 9998))
        self.back.set_tooltip_text("Previous year")
        self.forward.set_tooltip_text("Next year")
        self.stack.set_visible_child_name("months")
        self.title.set_label(str(self.year))
        for i, b in enumerate(self.months, 1):
            self.style(b, "chosen", (self.year, i) == (self.selected.year, self.selected.month))

    @staticmethod
    def style(widget, name, enabled):
        ctx = widget.get_style_context()
        (ctx.add_class if enabled else ctx.remove_class)(name)

    def storage(self):
        if self.db is None:
            root = Path(os.environ.get("XDG_STATE_HOME") or Path.home()/".local/state") / "waybar"
            root.mkdir(parents=True, exist_ok=True, mode=0o700)
            db = sqlite3.connect(root / "calendar.sqlite3", timeout=0.2)
            db.execute("CREATE TABLE IF NOT EXISTS notes(day TEXT PRIMARY KEY, body TEXT)")
            self.db = db
        return self.db

    def select(self, day):
        if not 1 < day.year < 9999:
            return
        self.selected = day
        self.back.set_tooltip_text("Previous month")
        self.forward.set_tooltip_text("Next month")
        self.style(self.week, "error", False)
        self.stack.set_visible_child_name("days")
        self.title.set_label(f"{MONTHS[day.month-1]} {day.year}")
        self.caption.set_text(f"{DAYS[day.weekday()]}, {day.day} {MONTHS[day.month-1][:3]}")
        self.week.set_text(f"Week {day.isocalendar().week:02}")
        first = day.replace(day=1)
        start = first - timedelta(days=first.weekday())
        try:
            notes = dict(self.storage().execute("SELECT day, body FROM notes WHERE day BETWEEN ? AND ?",
                                               (start.isoformat(), (start+timedelta(days=41)).isoformat())))
            self.note.set_sensitive(True)
            self.note.set_placeholder_text("Add a note for this day")
        except (sqlite3.Error, OSError):
            notes = {}
            self.note.set_sensitive(False)
            self.note.set_placeholder_text("Notes unavailable")
        self.loading = True
        self.note.set_text(notes.get(day.isoformat(), ""))
        self.loading = False
        today = date.today()
        for i, b in enumerate(self.cells):
            d = start + timedelta(days=i)
            b.day = d
            b.set_label(str(d.day))
            b.get_accessible().set_name(d.isoformat())
            self.style(b, "outside", d.month != day.month)
            self.style(b, "today", d == today)
            self.style(b, "chosen", d == day)
            self.style(b, "noted", d.isoformat() in notes)

    def save(self, entry):
        if self.loading:
            return
        text = entry.get_text()
        try:
            with self.storage() as db:
                if text:
                    db.execute("INSERT OR REPLACE INTO notes VALUES (?,?)", (self.selected.isoformat(), text))
                else:
                    db.execute("DELETE FROM notes WHERE day=?", (self.selected.isoformat(),))
        except (sqlite3.Error, OSError):
            self.week.set_text("Not saved")
            self.style(self.week, "error", True)
            return
        self.style(self.week, "error", False)
        self.week.set_text(f"Week {self.selected.isocalendar().week:02}")
        for b in self.cells:
            if b.day == self.selected:
                self.style(b, "noted", bool(text))
