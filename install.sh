#!/usr/bin/env bash
# install.sh — detect distro family, install system dependencies, deploy the
# sensor-tray app into the invoking user's ~/.local tree, and register it as
# a desktop autostart entry.
#
# Idempotent. Re-run to upgrade in place.
#
# Usage:
#   ./install.sh                    # install for $SUDO_USER (or current user)
#   ./install.sh --no-autostart     # skip the autostart .desktop entry
#   ./install.sh --uninstall        # remove the installed copy
set -euo pipefail

SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# ---------- target user --------------------------------------------------
# When invoked via sudo we want to deploy files into the *invoking* user's
# home, not /root.
if [[ ${EUID} -eq 0 && -n "${SUDO_USER:-}" && "${SUDO_USER}" != "root" ]]; then
    TARGET_USER="${SUDO_USER}"
    TARGET_HOME="$(getent passwd "${SUDO_USER}" | cut -d: -f6)"
else
    TARGET_USER="$(id -un)"
    TARGET_HOME="${HOME}"
fi

APP_DIR="${TARGET_HOME}/.local/share/sensor-tray"
AUTOSTART_DIR="${TARGET_HOME}/.config/autostart"
DESKTOP_FILE="${AUTOSTART_DIR}/sensor-tray.desktop"

# ---------- arg parsing --------------------------------------------------
DO_AUTOSTART=1
DO_UNINSTALL=0
for arg in "$@"; do
    case "$arg" in
        --no-autostart) DO_AUTOSTART=0 ;;
        --uninstall)    DO_UNINSTALL=1 ;;
        -h|--help)
            sed -n '2,12p' "${BASH_SOURCE[0]}"; exit 0 ;;
        *) echo "unknown arg: $arg" >&2; exit 2 ;;
    esac
done

# ---------- distro detection --------------------------------------------
detect_family() {
    if [[ ! -r /etc/os-release ]]; then
        echo "unknown"; return
    fi
    # shellcheck disable=SC1091
    . /etc/os-release
    local id="${ID:-}"; local like="${ID_LIKE:-}"
    case " $id $like " in
        *" fedora "*|*" rhel "*|*" centos "*|*" almalinux "*|*" rocky "*) echo "rhel" ;;
        *" debian "*|*" ubuntu "*|*" linuxmint "*|*" pop "*)             echo "debian" ;;
        *" arch "*|*" manjaro "*|*" endeavouros "*)                       echo "arch" ;;
        *" opensuse "*|*" suse "*)                                        echo "suse" ;;
        *) echo "unknown" ;;
    esac
}

install_deps() {
    local family="$1"
    case "$family" in
        rhel)
            sudo dnf install -y python3-gobject gtk3 libappindicator-gtk3 \
                python3-psutil gnome-shell-extension-appindicator ;;
        debian)
            sudo apt-get update
            sudo apt-get install -y python3-gi gir1.2-gtk-3.0 \
                gir1.2-appindicator3-0.1 python3-psutil \
                gnome-shell-extension-appindicator || true ;;
        arch)
            sudo pacman -S --needed --noconfirm python-gobject gtk3 \
                libappindicator-gtk3 python-psutil ;;
        suse)
            sudo zypper install -y python3-gobject gtk3 \
                libappindicator3-1 python3-psutil ;;
        *)
            echo "Unknown distro family; install these manually:" >&2
            echo "  python3-gobject, gtk3, libappindicator-gtk3, python3-psutil" >&2
            exit 1 ;;
    esac
}

# ---------- uninstall ----------------------------------------------------
if [[ ${DO_UNINSTALL} -eq 1 ]]; then
    pkill -u "${TARGET_USER}" -f "${APP_DIR}/sensor_tray.py" 2>/dev/null || true
    rm -rf "${APP_DIR}"
    rm -f  "${DESKTOP_FILE}"
    echo "Removed ${APP_DIR} and autostart entry."
    exit 0
fi

# ---------- install ------------------------------------------------------
FAMILY="$(detect_family)"
echo "==> Distro family: ${FAMILY}"
echo "==> Installing system dependencies"
install_deps "${FAMILY}"

echo "==> Deploying app to ${APP_DIR}"
install -d -m 0755 "${APP_DIR}" "${APP_DIR}/icons"
install -m 0755 "${SRC_DIR}/sensor_tray.py" "${APP_DIR}/sensor_tray.py"
install -m 0644 "${SRC_DIR}"/icons/*.svg     "${APP_DIR}/icons/"
# Make sure the deployed tree is owned by the target user when run via sudo.
if [[ ${EUID} -eq 0 && "${TARGET_USER}" != "root" ]]; then
    chown -R "${TARGET_USER}:" "${APP_DIR}"
fi

if [[ ${DO_AUTOSTART} -eq 1 ]]; then
    echo "==> Installing autostart entry at ${DESKTOP_FILE}"
    install -d -m 0755 "${AUTOSTART_DIR}"
    cat >"${DESKTOP_FILE}" <<EOF
[Desktop Entry]
Type=Application
Name=Sensor Tray
Comment=Tiny system-tray applet displaying hardware sensors
Exec=python3 ${APP_DIR}/sensor_tray.py
Icon=utilities-system-monitor
Categories=Utility;System;Monitor;
Terminal=false
X-GNOME-Autostart-enabled=true
EOF
    if [[ ${EUID} -eq 0 && "${TARGET_USER}" != "root" ]]; then
        chown "${TARGET_USER}:" "${DESKTOP_FILE}"
        chown "${TARGET_USER}:" "${AUTOSTART_DIR}"
    fi
fi

echo
echo "Done. Start now with:  python3 ${APP_DIR}/sensor_tray.py &"
echo "It will also auto-start on your next login."
