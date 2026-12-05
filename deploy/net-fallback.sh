#!/bin/sh
# If nothing joined a network, become one.
#
# At a showcase the failure that costs everything is silent: the Pi comes up,
# the game runs, and the page is on an address nobody can reach because wlan0
# never associated. There is no terminal to diagnose that from and no network
# to ssh in over, so the machine has to recover by itself.
#
# It does that by making the network instead of joining one: wlan0 goes into
# access-point mode, the phone joins POCKETQUEST, and the game is at a fixed
# address that cannot change. Then the game is restarted so the card coming
# off the printer says the new thing rather than the old one.
#
# Run with --force to exercise it while a perfectly good network is present.

set -eu

IFACE=wlan0
AP_CON=pocketquest-ap
AP_SSID=POCKETQUEST
AP_ADDRESS=http://10.42.0.1:8013
DROPIN=/etc/systemd/system/pocketquest.service.d/ap.conf
WAIT_SECONDS=60

joined() {
    # Associated AND holding an address. Associated alone is not enough: a
    # wrong PSK can leave the interface flapping in "connecting" for minutes.
    nmcli -t -f DEVICE,STATE device 2>/dev/null | grep -q "^$IFACE:connected" \
        && nmcli -t -f IP4.ADDRESS device show "$IFACE" 2>/dev/null \
           | grep -q "[0-9]"
}

in_ap_mode() {
    nmcli -t -f NAME connection show --active 2>/dev/null | grep -qx "$AP_CON"
}

if [ "${1:-}" = "--force" ]; then
    echo "forced: skipping the wait"
else
    i=0
    while [ "$i" -lt "$WAIT_SECONDS" ]; do
        if joined; then
            echo "$IFACE is on a network; nothing to do"
            # Leave no stale override behind from a previous showcase.
            if [ -f "$DROPIN" ]; then
                rm -f "$DROPIN"
                systemctl daemon-reload
                systemctl restart pocketquest
                echo "removed a stale access-point override"
            fi
            exit 0
        fi
        i=$((i + 5))
        sleep 5
    done
    echo "$IFACE did not join anything in ${WAIT_SECONDS}s"
fi

if in_ap_mode; then
    echo "already an access point"
    exit 0
fi

# Open on purpose. A password would have to live somewhere, and the only
# places are this public repository or a piece of paper nobody can read until
# the printer works -- which is the thing being rescued. There is no uplink
# to share and nothing on the Pi but the game.
if ! nmcli -t -f NAME connection show 2>/dev/null | grep -qx "$AP_CON"; then
    nmcli connection add type wifi ifname "$IFACE" con-name "$AP_CON" \
        autoconnect no ssid "$AP_SSID" \
        802-11-wireless.mode ap 802-11-wireless.band bg \
        ipv4.method shared
fi
nmcli connection up "$AP_CON"

mkdir -p "$(dirname "$DROPIN")"
cat > "$DROPIN" <<CONF
# Written by pocketquest-net-fallback. In access-point mode the Pi has no
# default route, so the game cannot work out its own address; it is told.
[Service]
Environment=POCKETQUEST_SCREEN_ADDRESS=$AP_ADDRESS
Environment=POCKETQUEST_SCREEN_NETWORK=$AP_SSID
CONF
systemctl daemon-reload
systemctl restart pocketquest
echo "access point $AP_SSID is up; the game is at $AP_ADDRESS"
