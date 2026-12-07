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

import language
import receipts
import screen

# The Symcode MJ-5890K, as macOS and the Pi both see it. The endpoints are not
# the ones python-escpos assumes: this printer takes data on 0x03, not 0x01,
# and the only way to learn that was to read the device descriptor. Measured
# 2026-10-06 on the actual unit.
# How long paper takes to come out. ESC/POS is one-way -- the bytes go into the
# USB endpoint and nothing comes back to say the job finished -- so the only way
# to know when a receipt is in somebody's hand is to know how fast the printer
# runs and count the lines. The wait is what stops the menu appearing while
# paper is still moving, which reads as the game having got ahead of itself.
#
# **Measured on the unit 2026-12-05.** They were a guess from October until
# then, and the comment here said to time a long receipt with a phone. Two
# things in the way of that: this unit's real-time status (`DLE EOT`) answers,
# but not one of its four status bytes changes while it prints, so it cannot be
# asked when it has finished; and its buffer is 6.4 KB, which swallows 150
# lines of text whole, so a receipt-sized job is over as far as the write is
# concerned before the paper has moved at all.
#
# What worked, and cost 19 cm of paper rather than metres: overflow the buffer
# with a `GS v 0` raster. Text costs about 11 bytes per millimetre of paper; a
# raster costs 384, so the same number of bytes buys 1/35th of the paper. Once
# the buffer is full the write loop blocks at exactly the speed the mechanism
# clears it. Three jobs -- 14408, 43208 and 72008 bytes -- blocked for 0.222,
# 1.288 and 2.130 seconds, a straight line with residuals under 0.04s, whose
# slope is **78.7 mm/s** and whose intercept gives the buffer size.
#
# 78.7 mm/s is mid-range for a 58 mm unit (50-90), which is the sanity check.
# The one thing not measurable from this end is the firmware's line spacing, so
# the strip was measured with a ruler: 143 lines came to a bit under 50 cm,
# which is 3.1-3.5 mm a line, or 0.040-0.044 seconds. Rounded **up**, because
# the error is not symmetric: too long only feels slow, while too short puts a
# menu in front of somebody whose receipt is still coming out.
SECONDS_PER_LINE = 0.045

# What the printer spends before paper moves at all, measured as the gap
# between the write returning and the first line appearing. Small, and not the
# same kind of quantity as the per-line figure, which is why it is its own
# number rather than padding.
#
# It replaces `SECONDS_OF_FEED = 0.8`, which was a second guess on top of the
# first: it stood for "the blank lines and the cut at the end of every
# receipt", and that end is now one measured feed of TEAR_FEED lines. 0.8
# against the 0.14 those lines actually take is two thirds of a second of
# waiting for nothing, on every receipt in the game. The feed is counted in
# `seconds_for` now, from the same constant that prints it, so changing one
# cannot leave the other behind.
SECONDS_OF_LATENCY = 0.15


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
    """How long this receipt will be coming out of the printer.

    The feed at the end is part of the receipt as far as somebody waiting for
    it is concerned: the paper is still moving. So it is counted here, from
    `TEAR_FEED` itself rather than from a number standing in for it.
    """
    return SECONDS_OF_LATENCY + SECONDS_PER_LINE * (
        sum(_paper_lines(line) for line in lines) + TEAR_FEED
    )


# A receipt is a list of lines, and a line is a string -- or a picture. The
# arena prints a creature on its card, and a creature is not text. Anything
# with a `raster()` is a picture as far as this file is concerned: it says how
# many lines of paper it takes (`lines`), what to send a thermal printer
# (`raster()`, ESC/POS bytes) and what to show where there is only a terminal
# (`text()`). `creature.Picture` is the one that exists; this file does not
# import it, because the hardware does not need to know what a creature is.
def _is_picture(line):
    return hasattr(line, "raster")


def _paper_lines(line):
    return line.lines if _is_picture(line) else 1


def _as_text(lines):
    """The same receipt with every picture turned into lines of characters."""
    out = []
    for line in lines:
        out.extend(line.text() if _is_picture(line) else [line])
    return out


# Chinese on this printer, measured 2026-12-05: **it has its own font ROM.**
#
# Chinese is not a codepage in ESC/POS. The 69 single-byte codepages
# python-escpos 3.1 knows are all it knows, and none of them is Chinese --
# `text()` hands a string to `MagicEncode`, which looks for a codepage holding
# every character and cannot find one for 口. The characters live behind a
# separate two-byte mode instead: `FS &` turns it on, the bytes after it are
# GBK, and the glyphs for them are in the printer or they are nowhere.
#
# They are in the printer. One line was sent under the library with `_raw` and
# the characters came out, which is the difference between a translation job
# and a Pillow job: no rendering each line to a `GS v 0` raster, no CJK font
# on the Pi -- there is not one installed -- and no 100 MB of `fonts-noto-cjk`
# on an SD card that has to be re-imaged in a hurry.
#
# What it cost to find out: one line of paper, and three `GS I` identity
# queries that all timed out, which is this unit being what it has always
# been -- it takes bytes and tells you nothing.
#
# A character is 24 dots wide against ASCII's 12, so a full line is **16
# characters, not 32**. Everything in `receipts.py` that lines up a column
# counts characters, so Chinese tables are a second typographic system and not
# a translation; `receipts.columns` is where that starts.
CHINESE_ON = b"\x1c\x26"      # FS &
CHINESE_OFF = b"\x1c\x2e"     # FS .
CHINESE_GBK = b"\x1c\x43\x01"  # FS C 1, in case the unit asks which system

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

    real = False   # nobody can walk over and pick this paper up: the game must not say it is at a printer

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
        out = "\n" + "\n".join(_as_text(lines)) + "\n"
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
    real = True    # a printer a visitor can take a card from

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

    def _write(self, line):
        """One line, by whichever of the printer's two alphabets it needs.

        An ASCII line goes through the library, which is what handles its
        codepages. A line with anything else in it is encoded whole as GBK --
        ASCII characters are themselves in GBK, so a mixed line needs no
        splitting -- and sent between `FS &` and `FS .`, because `text()`
        would hand it to `MagicEncode` and `MagicEncode` has no Chinese
        codepage to find.

        Chinese mode is turned off again on the same line it was turned on.
        ESC/POS settings live in the printer, not in this process, and a run
        that left it on would print every later receipt in a mode the next
        one did not ask for -- which is the same trap as the double-width
        that wrapped a whole evening's receipts at 16 characters.

        `replace` on the encode: a character GBK does not have becomes a
        question mark. Somebody typing an emoji into the name field should
        get a receipt with a question mark on it, not no receipt.
        """
        if _is_picture(line):
            # Already ESC/POS, and already centred and cut into bands the
            # buffer can take. Under the library, like the Chinese below.
            self._device._raw(line.raster())
            return
        if line.isascii():
            self._device.text(line + "\n")
            return
        self._device._raw(
            CHINESE_GBK
            + CHINESE_ON
            + line.encode("gbk", "replace")
            + CHINESE_OFF
            + b"\n"
        )

    def print_lines(self, lines, code=None):
        # ESC/POS settings are sticky: they live in the printer, not in this
        # process, and survive until something resets them. One run that turned
        # on double-width left every later receipt wrapping at 16 characters
        # instead of 32. Start every receipt from a known state.
        self._device.hw("INIT")
        self._device.set(align="left", bold=False, width=1, height=1)
        for line in lines:
            self._write(line)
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
                    say(language.say("a letter", letters=" or ".join(letters)))
                elif len(answer) > 1:
                    say(language.say("not a word"))
                else:
                    say(language.say(
                        "no such letter",
                        typed=answer,
                        letters=" or ".join(letters),
                    ))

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
