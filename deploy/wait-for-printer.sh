#!/bin/sh
# Block until the thermal printer answers on the USB bus, or give up.
#
# This exists as its own file rather than a line in the unit because systemd
# expands $ in Exec= lines itself, so a shell loop written inline there is
# read by the wrong reader and quietly does nothing.
#
# Why wait at all: get_hardware() looks for the printer once, at startup, and
# falls back to printing into the terminal if it is not there -- silently.
# A printer plugged in but switched off then looks exactly like a bug in the
# game, in front of other people. Better to not start.

VENDOR_PRODUCT=0416:5011
TRIES=60          # two seconds apart, so two minutes

n=0
while [ "$n" -lt "$TRIES" ]; do
    if /usr/bin/lsusb -d "$VENDOR_PRODUCT" >/dev/null 2>&1; then
        echo "printer $VENDOR_PRODUCT is on the bus"
        exit 0
    fi
    n=$((n + 1))
    sleep 2
done

echo "no printer on $VENDOR_PRODUCT after $TRIES tries -- is it switched on?" >&2
exit 1
