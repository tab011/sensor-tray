# sensor-tray — Ansible

Two playbooks, deliberately separated so each does one thing.

## `install-sensor-tray.yml`

Deploys the app: installs system dependencies for the detected distro
family (RHEL / Debian / Arch / SUSE), drops the code into
`~/.local/share/sensor-tray/`, and registers an XDG autostart entry.

```sh
ansible-playbook -i hosts ansible/install-sensor-tray.yml \
  -e target_user=tbaker
```

## `enable-appindicator.yml`

Enables GNOME's AppIndicator / KStatusNotifierItem support so tray icons
(this app, Solaar, KeePassXC, Dropbox, etc.) appear in the top bar. Does
three things that all need to be true:

1. Installs the `gnome-shell-extension-appindicator` package.
2. Adds `appindicatorsupport@rgcjonas.gmail.com` to
   `org.gnome.shell enabled-extensions`.
3. Turns off the `org.gnome.shell disable-user-extensions` master
   kill-switch (the silent culprit if *nothing* you've enabled is loading).

```sh
ansible-playbook -i hosts ansible/enable-appindicator.yml
```

On Wayland, activation finishes at the next GNOME login — there is no
in-session shell reload. After that one logout/login, every AppIndicator
tray icon should appear.

## Inventory

Both playbooks expect an inventory file. A trivial one:

```ini
# hosts
localhost ansible_connection=local
```
