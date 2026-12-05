#!/usr/bin/env python3
"""Measure the distance from the print head to the tear bar, in lines.

`hardware.TEAR_FEED` is that distance, and it is the only thing standing
between a receipt and being torn off whole: feed less and the bottom of every
sheet -- the rule, the player's name -- is still inside the printer when the
paper is pulled. Feed more and the extra is paid once per sheet, which on a
twelve-sheet run is most of a hand's length of blank paper.

It cannot be looked up. It is a property of this plastic case, not of the
printer or the paper, so it has to be measured on the unit in front of you.

    ssh pocketquest 'sudo systemctl stop pocketquest'
    scp deploy/tear-ruler.py pocketquest:/tmp/
    ssh pocketquest '~/pocketquest-venv/bin/python /tmp/tear-ruler.py'
    ssh pocketquest 'sudo systemctl start pocketquest'

Then read off whichever number is sitting at the tear bar and put it in
`POCKETQUEST_TEAR_FEED`, or in `TEAR_FEED`'s default.

The numbers count *down* to zero on purpose, and nothing is fed afterwards.
Zero is the last thing printed, so zero is at the head, and the number N is N
lines above it -- which makes the number at the bar its own answer. The first
version of this ruler counted up and then fed nine lines at the end, and the
number it gave back could be read two ways with a three-line difference
between them, which is the whole measurement.
"""

import sys

from escpos.printer import Usb

VENDOR, PRODUCT, IN_EP, OUT_EP = 0x0416, 0x5011, 0x81, 0x03
HIGHEST = 20

p = Usb(VENDOR, PRODUCT, in_ep=IN_EP, out_ep=OUT_EP)
p.hw("INIT")
p.set(align="left", bold=False, width=1, height=1)
p.text("=" * 32 + "\n")
p.text("TEAR BAR RULER\n")
p.text("WHICH NUMBER IS AT THE BAR?\n")
p.text("=" * 32 + "\n")
for n in range(HIGHEST, -1, -1):
    p.text(f"{n:>2} ---------------------------\n")

print("printed; read the number at the tear bar", file=sys.stderr)
