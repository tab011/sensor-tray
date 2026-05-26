# sensor-tray

A tiny system-tray applet that displays one hardware sensor value next to its
icon (default: CPU temperature). Clicking the icon raises a small summary
window listing every metric the host can read; a gear button in the upper
right of that window flips it into settings mode, where the docked metric can
be reassigned.

Designed to sit quietly in the panel and use almost nothing — a single Python
process polling `psutil` once every few seconds.

## Usage

- The tray icon shows the **docked metric** (default: CPU temperature) next
  to a small symbolic glyph. The glyph automatically matches the metric —
  thermometer for temperature, chip for load, RAM stick for memory, disk
  platter for storage, battery for charge — so the iconography never lies.
- Click the icon, then **Show summary…** from the menu, to raise a small
  popup listing every available metric. The currently-docked one is bold.
- Click the **gear** in the upper-right of the popup to flip into settings
  mode, where you can pick a different metric to dock. Click the gear
  again to return to the summary. The change persists across restarts.

## Install

The recommended path is the bundled installer; it detects your distro
family (RHEL / Fedora / CentOS / Alma / Rocky, Debian / Ubuntu / Mint,
Arch, openSUSE), installs the right system packages, deploys the app to
`~/.local/share/sensor-tray/`, and registers an autostart entry.

```sh
./install.sh                  # install + autostart
./install.sh --no-autostart   # install without autostart
./install.sh --uninstall      # remove
```

For multi-host or repeatable deploys, see [`ansible/`](ansible/README.md) —
there's a separate playbook for enabling GNOME's AppIndicator tray
support (the prerequisite that makes any of this visible on stock GNOME).

### Manual install

If you'd rather not run the installer:

- Fedora: `sudo dnf install python3-gobject gtk3 libappindicator-gtk3 gnome-shell-extension-appindicator python3-psutil`
- Debian/Ubuntu: `sudo apt install python3-gi gir1.2-gtk-3.0 gir1.2-appindicator3-0.1 python3-psutil gnome-shell-extension-appindicator`

Then `./run.sh`.

## Metrics

| Key            | Source                                | Shown when            |
|----------------|---------------------------------------|-----------------------|
| `cpu_temp`     | `psutil.sensors_temperatures()`       | always                |
| `cpu_load`     | `psutil.cpu_percent()`                | always                |
| `mem_pct`      | `psutil.virtual_memory().percent`     | always                |
| `disk_pct`     | `psutil.disk_usage('/').percent`      | always                |
| `battery_pct`  | `psutil.sensors_battery().percent`    | laptop chassis only   |

Battery is gated on the SMBIOS chassis type (`/sys/class/dmi/id/chassis_type`)
so it's hidden on desktops and towers where it'd always read `—`.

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

## Requirements

- A desktop environment that hosts AppIndicators (KDE, XFCE, MATE,
  Cinnamon, Budgie out of the box; GNOME via the **AppIndicator and
  KStatusNotifierItem Support** extension).
- Python 3.10+.
- `python3-gobject`, `gtk3`, `libappindicator-gtk3` (or
  `ayatana-appindicator3`), `psutil`. The installer handles these.

### GNOME note

GNOME's top bar doesn't natively host third-party tray icons; that's what
the AppIndicator extension is for. If your tray appears empty after
installing, run the dedicated Ansible playbook in
[`ansible/`](ansible/README.md), which also fixes the
`disable-user-extensions` master kill-switch that silently disables every
user extension at once.

## License

MIT — see [`LICENSE`](LICENSE).

## Contributing

Issues and PRs welcome. The code is one Python file plus a handful of
hand-drawn 16×16 symbolic SVGs — easy to extend with new metrics (just
add a reader to `read_metric()`, an entry to `_BASE_METRICS`, and a
matching icon under `icons/`).
