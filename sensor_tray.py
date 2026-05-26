#!/usr/bin/env python3
"""sensor-tray — tiny system-tray applet showing hardware sensor values.

Docked label shows one configurable metric (default: CPU temperature).
Clicking the tray icon opens a summary window listing all available
metrics. A gear icon in the upper-right of that window flips it into
settings mode, where the docked metric can be reassigned.
"""

from __future__ import annotations

import json
import os
import signal
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("AppIndicator3", "0.1")
from gi.repository import AppIndicator3, GLib, Gtk  # noqa: E402

import psutil  # noqa: E402


CONFIG_DIR = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "sensor-tray"
CONFIG_PATH = CONFIG_DIR / "config.json"
DEFAULTS = {"default_metric": "cpu_temp", "poll_interval_sec": 5}

# Bundled symbolic icons — single-color, recolored by the shell to match the
# rest of the top-bar iconography. One per metric so the glyph swaps with the
# value (no thermometer next to a disk percentage).
ICON_DIR = Path(__file__).resolve().parent / "icons"
METRIC_ICONS = {
    "cpu_temp":    "sensor-tray-cpu-temp-symbolic",
    "cpu_load":    "sensor-tray-cpu-load-symbolic",
    "mem_pct":     "sensor-tray-mem-symbolic",
    "disk_pct":    "sensor-tray-disk-symbolic",
    "battery_pct": "sensor-tray-battery-symbolic",
}
FALLBACK_ICON = "sensor-tray-cpu-temp-symbolic"


# ---------- sensor readers ----------------------------------------------------

# SMBIOS chassis types that count as a laptop / portable / tablet.
# 3 = Desktop, 4 = Low Profile Desktop, 7 = Tower, etc. are excluded.
_LAPTOP_CHASSIS = {8, 9, 10, 11, 14, 30, 31, 32}


def is_laptop() -> bool:
    try:
        raw = Path("/sys/class/dmi/id/chassis_type").read_text().strip()
        return int(raw) in _LAPTOP_CHASSIS
    except (OSError, ValueError):
        return False


def _battery_pct() -> float | None:
    try:
        b = psutil.sensors_battery()
    except AttributeError:
        return None
    return b.percent if b else None


def _first_temp() -> float | None:
    try:
        temps = psutil.sensors_temperatures()
    except AttributeError:
        return None
    if not temps:
        return None
    for preferred in ("coretemp", "k10temp", "zenpower", "acpitz"):
        if preferred in temps and temps[preferred]:
            return temps[preferred][0].current
    for entries in temps.values():
        if entries:
            return entries[0].current
    return None


def read_metric(key: str) -> str:
    """Return a short human string for the given metric key, or '—'."""
    if key == "cpu_temp":
        v = _first_temp()
        return f"{v:.0f}°C" if v is not None else "—"
    if key == "cpu_load":
        return f"{psutil.cpu_percent(interval=None):.0f}%"
    if key == "mem_pct":
        return f"{psutil.virtual_memory().percent:.0f}%"
    if key == "disk_pct":
        return f"{psutil.disk_usage('/').percent:.0f}%"
    if key == "battery_pct":
        v = _battery_pct()
        return f"{v:.0f}%" if v is not None else "—"
    return "—"


_BASE_METRICS: list[tuple[str, str]] = [
    ("cpu_temp", "CPU temperature"),
    ("cpu_load", "CPU load"),
    ("mem_pct", "Memory used"),
    ("disk_pct", "Disk used (/)"),
]


def available_metrics() -> list[tuple[str, str]]:
    """Metric list filtered to what makes sense on this host."""
    metrics = list(_BASE_METRICS)
    if is_laptop():
        metrics.append(("battery_pct", "Battery"))
    return metrics


METRICS: list[tuple[str, str]] = available_metrics()


# ---------- config ------------------------------------------------------------

def load_config() -> dict:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    if CONFIG_PATH.exists():
        try:
            data = json.loads(CONFIG_PATH.read_text())
            return {**DEFAULTS, **data}
        except json.JSONDecodeError:
            pass
    return dict(DEFAULTS)


def save_config(cfg: dict) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(json.dumps(cfg, indent=2))


# ---------- summary / settings window ----------------------------------------

class SummaryWindow(Gtk.Window):
    def __init__(self, app: "SensorTrayApp"):
        super().__init__(title="Sensor Tray")
        self.app = app
        self.set_default_size(280, 0)
        self.set_resizable(False)
        self.set_keep_above(True)
        self.set_skip_taskbar_hint(True)
        self.set_type_hint(3)  # UTILITY
        self.set_border_width(0)
        self._in_settings = False

        self._outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.add(self._outer)

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        header.set_border_width(8)
        self._title = Gtk.Label(xalign=0)
        self._title.set_markup("<b>Sensors</b>")
        header.pack_start(self._title, True, True, 0)

        self._gear = Gtk.Button()
        self._gear.set_relief(Gtk.ReliefStyle.NONE)
        self._gear.add(Gtk.Image.new_from_icon_name(
            "emblem-system-symbolic", Gtk.IconSize.SMALL_TOOLBAR))
        self._gear.set_tooltip_text("Settings")
        self._gear.connect("clicked", self._on_gear)
        header.pack_end(self._gear, False, False, 0)
        self._outer.pack_start(header, False, False, 0)

        self._outer.pack_start(Gtk.Separator(), False, False, 0)

        self._body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self._outer.pack_start(self._body, True, True, 0)

        self._build_summary()
        self.connect("focus-out-event", self._on_focus_out)
        self.connect("delete-event", self._on_delete)

    # --- summary view ---------------------------------------------------
    def _build_summary(self) -> None:
        self._in_settings = False
        self._title.set_markup("<b>Sensors</b>")
        for c in self._body.get_children():
            self._body.remove(c)
        grid = Gtk.Grid(column_spacing=18, row_spacing=6)
        grid.set_border_width(12)
        for row, (key, label) in enumerate(METRICS):
            lbl = Gtk.Label(label=label, xalign=0)
            val = Gtk.Label(label=read_metric(key), xalign=1)
            val.set_selectable(True)
            if key == self.app.cfg["default_metric"]:
                lbl.set_markup(f"<b>{GLib.markup_escape_text(label)}</b>")
                val.set_markup(f"<b>{GLib.markup_escape_text(read_metric(key))}</b>")
            grid.attach(lbl, 0, row, 1, 1)
            grid.attach(val, 1, row, 1, 1)
        self._body.pack_start(grid, True, True, 0)
        self._body.show_all()

    # --- settings view --------------------------------------------------
    def _build_settings(self) -> None:
        self._in_settings = True
        self._title.set_markup("<b>Settings</b> — docked metric")
        for c in self._body.get_children():
            self._body.remove(c)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        box.set_border_width(12)
        group = None
        for key, label in METRICS:
            btn = Gtk.RadioButton.new_with_label_from_widget(group, label)
            if group is None:
                group = btn
            btn.set_active(key == self.app.cfg["default_metric"])
            btn.connect("toggled", self._on_metric_chosen, key)
            box.pack_start(btn, False, False, 0)
        hint = Gtk.Label(xalign=0)
        hint.set_markup(
            "<small>Click the gear again to return to the summary.</small>")
        box.pack_start(Gtk.Separator(), False, False, 6)
        box.pack_start(hint, False, False, 0)
        self._body.pack_start(box, True, True, 0)
        self._body.show_all()

    # --- callbacks ------------------------------------------------------
    def _on_gear(self, _btn) -> None:
        if self._in_settings:
            self._build_summary()
        else:
            self._build_settings()

    def _on_metric_chosen(self, btn, key: str) -> None:
        if not btn.get_active():
            return
        if self.app.cfg["default_metric"] == key:
            return
        self.app.cfg["default_metric"] = key
        save_config(self.app.cfg)
        self.app.refresh_label()

    def _on_focus_out(self, _w, _e) -> bool:
        # Close on focus-out for a true popup feel.
        self.hide()
        return False

    def _on_delete(self, *_a) -> bool:
        self.hide()
        return True

    def present_fresh(self) -> None:
        # Always come back as the summary, not whatever we were last on.
        self._build_summary()
        self.show_all()
        self.present()


# ---------- tray app ---------------------------------------------------------

class SensorTrayApp:
    def __init__(self) -> None:
        self.cfg = load_config()
        valid_keys = {k for k, _ in METRICS}
        if self.cfg["default_metric"] not in valid_keys:
            self.cfg["default_metric"] = DEFAULTS["default_metric"]
            save_config(self.cfg)

        initial_icon = METRIC_ICONS.get(self.cfg["default_metric"], FALLBACK_ICON)
        self.indicator = AppIndicator3.Indicator.new(
            "sensor-tray",
            initial_icon,
            AppIndicator3.IndicatorCategory.HARDWARE,
        )
        # Point at the bundled symbolic SVGs so the shell can recolor them to
        # match the rest of the top-bar icons regardless of icon theme.
        try:
            self.indicator.set_icon_theme_path(str(ICON_DIR))
        except Exception:
            pass
        self._current_icon: str | None = None
        self.indicator.set_status(AppIndicator3.IndicatorStatus.ACTIVE)
        self.indicator.set_label("…", "000°C")

        self.window = SummaryWindow(self)
        self.indicator.set_menu(self._build_menu())

        # Prime cpu_percent so first reading isn't 0.0.
        psutil.cpu_percent(interval=None)
        self.refresh_label()
        GLib.timeout_add_seconds(
            max(1, int(self.cfg.get("poll_interval_sec", 5))), self._tick)

    def _build_menu(self) -> Gtk.Menu:
        menu = Gtk.Menu()

        show = Gtk.MenuItem(label="Show summary…")
        show.connect("activate", lambda _i: self.window.present_fresh())
        menu.append(show)

        # Primary activate target = first menu item, so a single click on
        # the indicator (where the host supports it) jumps straight to it.
        try:
            self.indicator.set_secondary_activate_target(show)
        except Exception:
            pass

        menu.append(Gtk.SeparatorMenuItem())
        quit_item = Gtk.MenuItem(label="Quit")
        quit_item.connect("activate", lambda _i: Gtk.main_quit())
        menu.append(quit_item)
        menu.show_all()
        return menu

    def refresh_label(self) -> None:
        key = self.cfg["default_metric"]
        text = read_metric(key)
        self.indicator.set_label(f" {text}", "000°C")
        icon = METRIC_ICONS.get(key, FALLBACK_ICON)
        if icon != self._current_icon:
            try:
                self.indicator.set_icon_full(icon, key)
            except Exception:
                pass
            self._current_icon = icon

    def _tick(self) -> bool:
        self.refresh_label()
        if self.window.get_visible() and not self.window._in_settings:
            self.window._build_summary()
        return True


def main() -> None:
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    SensorTrayApp()
    Gtk.main()


if __name__ == "__main__":
    main()
