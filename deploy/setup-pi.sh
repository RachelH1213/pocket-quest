#!/bin/sh
# Turn a freshly imaged Raspberry Pi into the machine that runs Pocket Quest.
#
# Written 2026-12-04, the night the old card turned out not to have booted
# since October. The point of this file is that the next time a card has to be
# rebuilt it takes ten minutes and no archaeology: everything the old card held
# that the repository did not is now in the repository.
#
# Run it on the Pi, after a first boot that already has network and ssh:
#
#     ssh rachel@pocketquest.local
#     git clone https://github.com/RachelH1213/wordlings.git pocket-quest
#     sh pocket-quest/deploy/setup-pi.sh
#
# Idempotent: running it twice is the same as running it once.

set -e

REPO="$HOME/pocket-quest"
VENV="$HOME/pocketquest-venv"
say() { printf '\n== %s\n' "$1"; }

say "packages"
sudo apt-get update
# usbutils for lsusb, which the service waits on; libusb for python-escpos.
sudo apt-get install -y git python3-venv python3-pip usbutils libusb-1.0-0

say "the repository"
if [ -d "$REPO/.git" ]; then
    git -C "$REPO" pull --ff-only
else
    git clone https://github.com/RachelH1213/wordlings.git "$REPO"
fi

say "the virtual environment"
# --system-site-packages so anything Debian installed stays visible. Debian
# refuses to let pip install into the system python, which is why this exists
# at all rather than a plain pip install.
[ -d "$VENV" ] || python3 -m venv --system-site-packages "$VENV"
"$VENV/bin/pip" install --upgrade pip
# The [usb] extra is not optional for us. python-escpos 3.x made pyusb an
# optional dependency, so a plain "pip install python-escpos" installs a
# build that raises at the first USB write:
#   RuntimeError: Printing with USB connection requires a usb library
# The apt libusb-1.0-0 above is the C library; this is the Python binding
# to it, and both are needed.
"$VENV/bin/pip" install "python-escpos[usb]"
# Fail here rather than at the first receipt. Without this the missing
# binding only surfaces when someone presses a key in front of an
# audience, because get_hardware() catches the error and falls back to
# printing into the terminal.
"$VENV/bin/python" -c "import usb.core" || {
    echo "pyusb did not install -- the printer will silently fall back" >&2
    exit 1
}

say "the printer, without sudo"
sudo install -m 644 "$REPO/deploy/99-pocketquest-printer.rules" \
    /etc/udev/rules.d/99-pocketquest-printer.rules
sudo udevadm control --reload-rules
sudo udevadm trigger
# plugdev is the grant that works for a background service; uaccess alone
# only covers a logged-in seat, which a systemd unit is not.
sudo usermod -aG plugdev "$USER"

say "the service (installed, not enabled)"
sudo install -m 755 "$REPO/deploy/wait-for-printer.sh" \
    /usr/local/bin/pocketquest-wait-for-printer
sudo install -m 644 "$REPO/deploy/pocketquest.service" \
    /etc/systemd/system/pocketquest.service
sudo install -m 755 "$REPO/deploy/net-fallback.sh" \
    /usr/local/bin/pocketquest-net-fallback
sudo install -m 644 "$REPO/deploy/pocketquest-net-fallback.service" \
    /etc/systemd/system/pocketquest-net-fallback.service
sudo install -m 644 "$REPO/deploy/pocketquest-net-fallback.timer" \
    /etc/systemd/system/pocketquest-net-fallback.timer
sudo systemctl daemon-reload
# This one is enabled here rather than left for the four manual steps: it does
# nothing at all while there is a network, and the day it matters there will
# be no way to turn it on.
sudo systemctl enable --now pocketquest-net-fallback.timer

say "the tests, on this machine for the first time"
cd "$REPO"
python3 -m unittest discover -p 'test_*.py'

say "done"
cat <<'NEXT'

What is left, and none of it is guessable:

  1. Log out and back in, or reboot, so the plugdev group takes effect.
     Until then the printer still needs sudo.

  2. Teach it the showcase network, while it is still on one it knows:

       sudo nmcli connection add type wifi con-name d12 ifname wlan0 \
         ssid "D12-datacenter" wifi-sec.key-mgmt wpa-psk \
         wifi-sec.psk "ASK-FOR-IT" connection.autoconnect yes

     The password is deliberately not in this repository. It is public.

  3. Try it by hand before trusting the service. Printer ON first:

       POCKETQUEST_SCREEN=web POCKETQUEST_SCREEN_HOST=0.0.0.0 \
         ~/pocketquest-venv/bin/python pocketquest.py

     It prints the address another device has to type. Open that on a phone.

  4. Only once that works, turn on autostart:

       sudo systemctl enable --now pocketquest
       systemctl status pocketquest
       journalctl -u pocketquest -f

     To stop it taking the port while testing by hand:

       sudo systemctl stop pocketquest

NEXT
