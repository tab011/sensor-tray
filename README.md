# sensor-tray

A tiny system-tray applet that displays one hardware sensor value next to its
icon (default: CPU temperature). Clicking the icon raises a small summary
window listing every metric the host can read; a gear button in the upper
right of that window flips it into settings mode, where the docked metric can
be reassigned.

Designed to sit quietly in the panel and use almost nothing — a single Python
process polling `psutil` once every few seconds.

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

## License

MIT — see `LICENSE`.
