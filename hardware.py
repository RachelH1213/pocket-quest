"""Everything that touches real hardware lives in this file.

The game itself never imports python-escpos. It asks for a printer and an input
device, and it cannot tell whether the printer it got is the real one or the
stand-in that prints to a terminal. That is what lets the game be written and
played with no printer attached.

The input device is no longer in question: it is a computer keyboard. Arcade
buttons were the plan until 2026-11-11 and are not coming back — two buttons
cannot take a typed name, and they held every scene down to two choices, which
left no room for walking back the way you came.
"""

import os

import receipts
import screen

# The Symcode MJ-5890K, as macOS and the Pi both see it. The endpoints are not
# the ones python-escpos assumes: this printer takes data on 0x03, not 0x01,
# and the only way to learn that was to read the device descriptor. Measured
# 2026-10-06 on the actual unit.
# How long paper takes to come out. ESC/POS is one-way — the bytes go into the
# USB endpoint and nothing comes back to say the job finished — so the only way
# to know when a receipt is in somebody's hand is to know how fast the printer
# runs and count the lines. **These two numbers are a guess until they are
# timed on the unit**: print a long receipt, time it with a phone, and divide.
SECONDS_PER_LINE = 0.07
SECONDS_OF_FEED = 0.8  # the blank lines fed at the end of every receipt


class Restart(Exception):
    """The player asked for a fresh run without leaving the program.

    Raised by whatever is reading the keyboard, from anywhere in a run —
    a menu or a typed answer — and caught by `pocketquest.play`, which starts
    over with the same printer and the same screen. That last part is the
    whole point: with the browser screen a new run in a new process gets a new
    port, and the page the player is looking at goes dead. This way the page
    does not even reload.

    `!` on a keyboard, because it is on no menu and is not a letter, so it
    cannot be the answer to anything.
    """


def seconds_for(lines):
    return SECONDS_OF_FEED + SECONDS_PER_LINE * len(lines)


PRINTER_VENDOR = 0x0416
PRINTER_PRODUCT = 0x5011
PRINTER_IN_EP = 0x81
PRINTER_OUT_EP = 0x03

# How far to feed after a receipt, so its last line clears the tear bar and the
# whole sheet comes off in one piece.
#
# This was three blank lines and then `cut()`, and `cut()` is where the paper
# was going: python-escpos calls `print_and_feed(6)` before sending the cut
# command, so every sheet fed 3 + 6 = 9 lines. Those 6 exist to carry paper
# past a *cutter blade*. This unit has none -- the roll comes off the printer
# continuous, which is why the call was already wrapped in a try/except that
# said "some units have no cutter". So 6 lines a sheet, a fifth of the roll,
# were being spent on an action the hardware cannot perform, and nobody noticed
# because the symptom of a cutter that does nothing looks exactly like a
# cutter that is not there.
#
# Now it is one number, and the number is a measurement and not a taste: the
# distance from the print head to the tear bar on this housing, in lines. Print
# `deploy/tear-ruler.py` and read off whichever number lands at the bar. Set it
# shorter than that and the bottom of every sheet -- the rule, the player's
# name -- is still inside the printer when the paper is torn.
#
# Measured 2026-12-05 on this unit: **one line**, about 3.7mm. The tear bar on
# this case sits all but against the head, which is why nine lines looked
# reasonable and was not -- the last line of every sheet was clearing the bar
# by eight lines and the player tore off the eight.
#
# Three and not one. One is where the bar is; the feed also has to leave paper
# to tear *by*. The bar is serrated and the tear is made by hand, so a sheet
# that ends exactly at it tears through its own last line about as often as
# not, and the last line of every receipt in this game is a rule with the
# player's name directly above it. Two lines of margin is the cheapest
# insurance there is: six lines a sheet still come back.
TEAR_FEED = int(os.environ.get("POCKETQUEST_TEAR_FEED") or 3)


class TerminalPrinter:
    """Stand-in printer. 'Prints' to the terminal.

    With nowhere else to put it the paper lands in the same scrollback as the
    screen, interleaved, which is readable but is not what the game looks like:
    on the real thing the screen owns the window and the paper is in your hand.

    Giving it somewhere else to go fixes that on a laptop:

        POCKETQUEST_PAPER=/tmp/paper.txt python3 pocketquest.py

    and in another terminal, `tail -f /tmp/paper.txt`. The screen then clears
    itself every turn exactly as it does beside a printer, and the receipts
    come out in their own window.
    """

    def __init__(self):
        self._file = os.environ.get("POCKETQUEST_PAPER")
        if self._file:
            open(self._file, "w").close()  # a fresh roll for each run

    @property
    def is_paper(self):
        # True when the paper is somewhere other than the screen's window,
        # which is the only thing the screen needs to know before clearing it.
        return bool(self._file)

    def paper_out(self):
        return False  # a file never runs out

    def print_lines(self, lines, code=None):
        # No border here. The receipt brings its own; this just plays the part
        # of paper coming out, one blank line standing in for the tear.
        if code:
            lines = list(lines) + ["", f"[QR CODE: {code}]"]
        out = "\n" + "\n".join(lines) + "\n"
        if not self._file:
            print(out)
        else:
            with open(self._file, "a") as roll:
                roll.write(out + "\n")
                roll.flush()
        # Writing to a file is the laptop standing in for the whole machine —
        # paper in one window, screen in another — so it runs at the pace of
        # the thing it is imitating. Printing into this same terminal is
        # somebody testing, and testing should not wait for imaginary paper.
        return seconds_for(lines) if self._file else 0


class ThermalPrinter:
    """The real Symcode 58mm USB printer, over ESC/POS."""

    is_paper = True

    def __init__(self):
        from escpos.printer import Usb

        self._device = Usb(
            PRINTER_VENDOR,
            PRINTER_PRODUCT,
            in_ep=PRINTER_IN_EP,
            out_ep=PRINTER_OUT_EP,
        )
        # python-escpos opens the device lazily, on first write. Touch it here
        # so that "no printer attached" fails while we are still choosing
        # hardware, and not halfway through someone's game.
        self._device.device

    def paper_out(self):
        """Whether the roll has run out, as far as the printer will say.

        This is the one thing ESC/POS will answer about itself in real time.
        Not every unit implements it, and an unknown answer has to be read as
        "carry on" — refusing to print because a status byte did not arrive
        would be worse than printing onto no paper.
        """
        try:
            return not self._device.paper_status()
        except Exception:
            return False

    def print_lines(self, lines, code=None):
        # ESC/POS settings are sticky: they live in the printer, not in this
        # process, and survive until something resets them. One run that turned
        # on double-width left every later receipt wrapping at 16 characters
        # instead of 32. Start every receipt from a known state.
        self._device.hw("INIT")
        self._device.set(align="left", bold=False, width=1, height=1)
        for line in lines:
            self._device.text(line + "\n")
        if code:
            # Rendered as an image rather than with the printer's own QR
            # command: the native one is optional in ESC/POS and this unit
            # does not have to admit which way it went. A receipt without the
            # square is still a receipt with the address written on it, so a
            # printer that cannot do this must not take the run down with it.
            try:
                self._device.text("\n")
                self._device.qr(code, size=6, center=True)
            except Exception:
                pass
        # One feed, sized to the tear bar. No cut: see TEAR_FEED.
        self._device.text("\n" * TEAR_FEED)
        return seconds_for(lines)


class Keyboard:
    """The player's input.

    Choices are letters, the same letters the panel draws next to them, so
    what is on the screen is what you type. Anything longer than a letter — a
    name, an item code — comes through `prompt`.
    """

    LETTERS = screen.LETTERS

    RESTART_KEY = "!"

    def wait_for_choice(self, labels, letters=None, say=None):
        """The index of the choice they picked, once they pick one.

        `letters` are the letters those choices own, which are not always
        A, B, C in a row: a choice that is not showing keeps its letter out of
        circulation so that the receipts in the player's hands never disagree
        about what a letter means.

        A key that is not on the menu used to be swallowed in silence, which
        is indistinguishable from the game having frozen. Every refusal says
        something now.
        """
        letters = list(letters or self.LETTERS[: len(labels)])
        while True:
            answer = input(f"  {' / '.join(letters)} > ").strip().upper()
            if answer == self.RESTART_KEY:
                raise Restart()
            if answer in letters:
                return letters.index(answer)
            if say:
                if not answer:
                    say(f"a letter: {' or '.join(letters)}.")
                elif len(answer) > 1:
                    say("a letter here, not a word.")
                else:
                    say(f"no {answer} here. {' or '.join(letters)}.")

    def prompt(self, written, limit=20):
        """Read one line of text, after whatever has already been written.

        Capitalised and cut short because the paper has to hold it: 32
        characters is the whole line, and some of it is already spoken for.
        How the question looks on the screen is the screen's business, not
        this file's; it is handed in already written.
        """
        typed = input(written).strip().upper()
        if typed == self.RESTART_KEY:
            raise Restart()
        return typed[:limit]


def get_hardware():
    """Hand back a (printer, keys) pair that suits whatever is attached.

    The printer is chosen by looking for the printer, not by looking at the
    host: it is just as real plugged into a laptop as into the Pi, and the game
    should use it either way. If it is not there, the terminal stands in and
    the game still runs.
    """
    # POCKETQUEST_PAPER says where the paper goes, and saying that at all
    # means the real printer is not wanted: the tests set it, and so does
    # anyone working beside an attached printer they do not want driven.
    #
    # Honouring it here rather than only in TerminalPrinter matters because
    # ThermalPrinter does not fail where it can be caught. Constructing one
    # succeeds -- the device is found -- and the USB interface is not claimed
    # until the first write, which happens deep inside a run and outside this
    # try. On the Pi, with the service holding the printer, that surfaced as
    # 23 end-to-end tests erroring with "Resource busy" rather than falling
    # back to paper in a file.
    if os.environ.get("POCKETQUEST_PAPER"):
        return TerminalPrinter(), Keyboard()
    try:
        printer = ThermalPrinter()
    except Exception:
        printer = TerminalPrinter()
    return printer, Keyboard()
