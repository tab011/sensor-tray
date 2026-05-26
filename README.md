# sensor-tray

A tiny system-tray applet that displays one hardware sensor value next to its
icon (default: CPU temperature). Clicking the icon raises a small summary
window listing every metric the host can read; a gear button in the upper
right of that window flips it into settings mode, where the docked metric can
be reassigned.

Designed to sit quietly in the panel and use almost nothing — a single Python
process polling `psutil` once every few seconds.

## Requirements

- GNOME with the **AppIndicator and KStatusNotifierItem Support** extension,
  KDE Plasma, XFCE, MATE, Cinnamon, or any DE that hosts AppIndicators.
- Python 3.10+
- `python3-gobject`, `gtk3`, `libappindicator-gtk3` (or
  `ayatana-appindicator3`).
- `psutil`.

### Fedora

```sh
sudo dnf install python3-gobject gtk3 libappindicator-gtk3 \
  gnome-shell-extension-appindicator python3-psutil
```

### Debian / Ubuntu

```sh
sudo apt install python3-gi gir1.2-gtk-3.0 gir1.2-appindicator3-0.1 \
  python3-psutil
```

## Run

```sh
./run.sh
```

## Autostart (GNOME / freedesktop)

```sh
mkdir -p ~/.config/autostart
cp sensor-tray.desktop ~/.config/autostart/
```

## Metrics

| Key            | Source                                |
|----------------|---------------------------------------|
| `cpu_temp`     | `psutil.sensors_temperatures()`       |
| `cpu_load`     | `psutil.cpu_percent()`                |
| `mem_pct`      | `psutil.virtual_memory().percent`     |
| `disk_pct`     | `psutil.disk_usage('/').percent`      |
| `fan_rpm`      | `psutil.sensors_fans()`               |
| `battery_pct`  | `psutil.sensors_battery().percent`    |

A metric reads `—` when the host can't supply it (e.g. fan RPM on a desktop
without controllable fans, battery on a tower).

## Config

`~/.config/sensor-tray/config.json`

```json
{
  "default_metric": "cpu_temp",
  "poll_interval_sec": 5
}
```

The file is rewritten whenever you pick a different metric in the settings
panel.

## License

MIT — see `LICENSE`.
