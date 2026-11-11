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

# The Symcode MJ-5890K, as macOS and the Pi both see it. The endpoints are not
# the ones python-escpos assumes: this printer takes data on 0x03, not 0x01,
# and the only way to learn that was to read the device descriptor. Measured
# 2026-10-06 on the actual unit.
PRINTER_VENDOR = 0x0416
PRINTER_PRODUCT = 0x5011
PRINTER_IN_EP = 0x81
PRINTER_OUT_EP = 0x03


class TerminalPrinter:
    """Stand-in printer. 'Prints' to the terminal."""

    # The story lands in the same scrollback as the screen, so the screen must
    # not wipe it. With real paper it can.
    is_paper = False

    def print_lines(self, lines):
        # No border here. The receipt brings its own; this just plays the part
        # of paper coming out, one blank line standing in for the tear.
        print()
        for line in lines:
            print(line)
        print()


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

    def print_lines(self, lines):
        # ESC/POS settings are sticky: they live in the printer, not in this
        # process, and survive until something resets them. One run that turned
        # on double-width left every later receipt wrapping at 16 characters
        # instead of 32. Start every receipt from a known state.
        self._device.hw("INIT")
        self._device.set(align="left", bold=False, width=1, height=1)
        for line in lines:
            self._device.text(line + "\n")
        self._device.text("\n\n\n")  # clear the tear bar before cutting
        try:
            self._device.cut()
        except Exception:
            pass  # some units have no cutter; the feed above is enough


class Keyboard:
    """The player's input.

    Choices are letters, the same letters the receipt prints next to them, so
    what is on the paper is what you type. Anything longer than a letter — a
    name, an item code — comes through `prompt`.
    """

    LETTERS = "ABCDEFGH"

    def wait_for_choice(self, labels):
        letters = self.LETTERS[: len(labels)]
        while True:
            answer = input(f"  {' / '.join(letters)} > ").strip().upper()
            if answer in letters:
                return letters.index(answer)

    def prompt(self, written, limit=20):
        """Read one line of text, after whatever has already been written.

        Capitalised and cut short because the paper has to hold it: 32
        characters is the whole line, and some of it is already spoken for.
        How the question looks on the screen is the screen's business, not
        this file's; it is handed in already written.
        """
        while True:
            answer = input(written).strip().upper()
            if answer:
                return answer[:limit]


def get_hardware():
    """Hand back a (printer, keys) pair that suits whatever is attached.

    The printer is chosen by looking for the printer, not by looking at the
    host: it is just as real plugged into a laptop as into the Pi, and the game
    should use it either way. If it is not there, the terminal stands in and
    the game still runs.
    """
    try:
        printer = ThermalPrinter()
    except Exception:
        printer = TerminalPrinter()
    return printer, Keyboard()
