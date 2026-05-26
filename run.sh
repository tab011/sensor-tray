#!/usr/bin/env bash
# Quick launcher. Replace with the systemd --user unit (see README) for autostart.
set -euo pipefail
cd "$(dirname "$0")"
exec python3 sensor_tray.py
