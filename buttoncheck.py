"""Milestone 2 on its own: a button press comes out as paper.

The game already reads buttons through hardware.get_hardware, so this file adds
no mechanism. What it adds is a way to find out whether the wiring is right
without playing a whole chapter to do it: press a button, get a receipt that
names which one it was and which pin it came in on.

On the Pi, with the buttons wired:

    POCKETQUEST_BUTTONS=gpio ~/pocketquest-venv/bin/python buttoncheck.py

Anywhere else it falls back to the keyboard and the terminal, which is enough
to see the two outputs differ before touching a wire.
"""

import hardware
import receipts

# Which header pin each GPIO number lands on, so the receipt can say something
# that is useful while holding a jumper wire. gpiozero counts in GPIO numbers;
# the board is labelled in header positions, and they are not the same.
HEADER_PIN = {17: 11, 27: 13}

# Two outputs that are different on the paper, not just different in a string:
# different name, different mark. A glance at the receipt is the test.
MARKS = (
    ["+---+", "| A |", "+---+"],
    ["*****", "* B *", "*****"],
)


def card(index, presses):
    gpio = hardware.GpioButtons.PINS[index]
    lines = [
        receipts.rule(),
        receipts.centre("BUTTON CHECK"),
        receipts.rule(),
        "",
    ]
    lines.extend(receipts.centre(row) for row in MARKS[index])
    lines.extend([
        "",
        receipts.centre(f"BUTTON {'AB'[index]}"),
        "",
        f"GPIO     {gpio}",
        f"HEADER   pin {HEADER_PIN[gpio]}",
        f"PRESS    {presses:02d}",
        "",
        receipts.rule(),
    ])
    return lines


def main():
    printer, buttons = hardware.get_hardware()
    counts = [0, 0]
    print("Press a button. Ctrl-C to stop.")
    while True:
        index = buttons.wait_for_choice(["button A", "button B"])
        counts[index] += 1
        printer.print_lines(card(index, counts[index]))


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print()  # leave the shell prompt on its own line
