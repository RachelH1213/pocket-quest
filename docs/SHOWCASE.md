# Running it for other people

The 12/9 showcase, and any desk it has to sit on. Written down because the
answers took an afternoon to find and none of them are guessable from the code.

> Rebuilding the Pi from a blank card: **[`PI-SETUP.md`](PI-SETUP.md)**.
> This file assumes a Pi that already runs.

## What is plugged into what

Three cables. The laptop is not one of them.

```
   wall                    wall
     |                       |
     v                       v
 +----------+   USB      +----------+
 |   Pi 5   |----------->| printer  | --> paper
 +----------+            +----------+
     :
     :  wifi  (no cable)
     :
 +-----------+
 | a browser |  <- the screen: laptop, phone, tablet, anything
 +-----------+
```

1. Pi power -> the Pi's USB-C.
2. Printer power -> its own brick. A thermal printer will not run off the bus.
3. Printer USB-B -> any USB-A port on the Pi. The only data cable there is.

The Pi needs no monitor and no keyboard: in `web` mode every key the player
presses is pressed in the browser, on somebody else's device.

**Power the printer on before starting the game.** `get_hardware()` looks for
it once, at startup, and falls back to printing into the terminal if it is not
there yet — silently, which is the expensive part. A printer that is plugged in
but switched off looks exactly like a bug in the game.

## When the paper stutters and the lines land on top of each other

Swap the roll. It is the roll, even though nothing about it looks like paper.

What it sounds and looks like, found on 2026-12-05:

- a loud stop-start grinding while paper comes out
- lines printed over one another, so the receipt is unreadable
- **progressively worse down a single receipt** -- the first lines clean, the
  last ones solid black mush

Everything about that says electrical. It is not. The feed motor is losing
steps against a roll that will not turn freely, and the further into a print
it gets the more paper it is trying to drag. The head keeps firing on time;
the paper just is not moving under it.

Three hypotheses were tested and all three were wrong, which is the reason
this is written down:

- **Not peak current from the head.** Reducing the heating dots per pass with
  `ESC 7` changed nothing; the same test printed the same mush.
- **Not the USB write pattern.** Line-by-line and one-shot writes both return
  in 0.00s: the printer buffers, so the host is never the bottleneck.
- **Not the supply.** Feeding *blank lines*, with zero heating, stuttered
  exactly the same. Nothing was being heated at all.

The test that would have settled it in one minute: feed blank paper. If that
stutters, the head and the supply are both irrelevant and it is mechanical.
Pulling the tail of a receipt by hand instead of tearing it forward is a good
way to cause this, and so is a roll that has telescoped in the compartment.

Carry a spare roll. It is the cheapest insurance in the whole setup.

## When the roll runs out

Nothing to do but put a new one in.

**Wordlings** (the showcase game) asks the printer before and after every
sheet and does not wait: a fight cannot hold a visitor at the stand while
somebody finds a roll. An empty roll skips the sheet and the screen says
`The printer is out of paper, so no paper this time. The game goes on.`; a
roll that ends part-way says the sheet is short. A printer that is pulled out
or stops answering mid-run is said the same way, and the run goes on. Nothing
is printed again later, so change the roll between players.

**Pocket Quest** (the chapter) waits for you instead, and it has asked
the printer rather than guessed: `paper_status()` was checked against this
unit on 2026-12-06 and it answers in a hundredth of a second, so the roll
ending is one of the few failures the machine knows about by itself.

Two moments, and they look different on the screen:

- **Out before a sheet starts.** `THE PRINTER IS OUT OF PAPER`, and one
  button, `THERE IS PAPER IN IT NOW`. Load the roll, press it, and the sheet
  prints. Nothing was lost and nothing was printed twice.
- **Out part-way through a sheet.** `HALF A SHEET -- IT WILL PRINT AGAIN`,
  the same button, and then **the whole receipt again**. The player is left
  holding one ruined sheet and one good one; the ruined one goes in the bin.
  It prints the whole thing rather than the missing part because nothing in
  the game knows where the paper stopped.

The second one is the one worth knowing about, because the printer does not
report it: a job sent to a machine with no paper in it is simply gone, and
the choices are on that sheet. Until 2026-12-06 that left a player holding
half a receipt with no way to find out what their options were.

If the roll is low and nobody is mid-run, change it between players rather
than during one. A run is about twenty sheets.

## The board

The three champions' cards are pinned to a board beside the stand, first place
at the top. When a run ends with the visitor's creature on a seat, the result
slip ends with `Pin your card on the board at 2ND PLACE.`: the visitor pins
the hatch card they already hold. Take the card on that seat down, pin the new
one up, and move the others down a place; the one pushed off the bottom goes in
the bin. A visitor who wants a card to take home presses **REPRINT CARD** on
the last screen (or **PRINT CARD** in the collection), once per visit to that
screen.

The house champions have no hatch card, and a jam can eat one. To set the
board up on the day, or to replace a lost card, print a **board card** for each
seat as the game has it now, first place first, without starting a game. A
board card names its seat in spaced capitals, shows the numbers that seat gives
the creature, and ends with `FOR THE BOARD`:

```bash
python3 arena.py --print-board
```

Stop the service first if it is running, so the two do not share the printer.

## The network

The screen is a different machine from the game, so they have to be on one
network. At Parsons that is `D12-datacenter`: an ordinary WPA2 network with a
shared password, which the instructor confirmed may be used for this.

`newschool` also works but is 802.1X — joining it would mean a NetID password
in plaintext on the Pi's SD card, next to the home wifi password that is
already there. `D12-datacenter` avoids that, so it is the one to use.

**The password is not in this repository and must not be put in it.** This is
a public repo; ask for the password, or read it off a machine already joined.

### Teaching the Pi about it — at home, before the showcase

This has to happen at home. At school the Pi cannot reach the network it has
not been told about, so there is no way to ssh in and tell it.

    ssh rachel@pocketquest.local 'nmcli device'       # confirm it is wlan0

    ssh -t rachel@pocketquest.local 'sudo nmcli connection add \
      type wifi con-name d12 ifname wlan0 ssid "D12-datacenter" \
      wifi-sec.key-mgmt wpa-psk wifi-sec.psk "ASK-FOR-IT" \
      connection.autoconnect yes'

Leave the home network alone. Both profiles autoconnect, NetworkManager picks
whichever is in range, and there is always a way back in.

## Starting it, on the day

    ssh -t rachel@pocketquest.local \
      'cd ~/pocket-quest && POCKETQUEST_SCREEN_HOST=0.0.0.0 \
       POCKETQUEST_SCREEN=web ~/pocketquest-venv/bin/python pocketquest.py'

It prints two addresses. The second one is the Pi's own address on the
network, and that is the one to open in a browser — on the laptop, on a
phone, on anything that has one:

    the screen is at http://127.0.0.1:8013
    and from another device at http://10.x.x.x:8013

`http://pocketquest.local:8013` works too when the devices land on the same
subnet. They do not always, and mDNS does not cross subnets, which is why the
game prints the address instead of leaving it to be guessed.

`POCKETQUEST_SCREEN_HOST` is what opens the screen to the network; without it
the server listens on 127.0.0.1 and only the Pi itself can reach it. That is
the right default for a laptop and the wrong one here.

## Starting over between players

The end of a run offers START AGAIN on the screen itself, so a visitor can
begin a new one by tapping it — no keyboard needed. Mid-run, `!` abandons a
run, and that one does need a real key.

**Where to press it.** At a menu, `!` on its own. At a question -- the name,
an item code -- type `!` into the box and press Enter. That second one only
started working on 2026-12-06: the page took `!` as a menu key and a question
has a focused text box, so a visitor who walked away at the very first
question, which is the one asking their name, left the stand with nothing on
the screen that could reset it. The terminal screen had always honoured it in
both places; the screen the showcase actually uses had not.

The page can be closed and reopened without losing anything -- the run lives
in the Pi, not in the tab -- so a visitor who closes it by accident gets
their own run back by reloading. Which is the other reason to know `!`: that
is also true of a visitor who has gone home.

## Everybody gets their own number

Each run is a new traveller, filed in order: the first is `017`, the next is
`018`, and the number is on the footer of every sheet that run prints and in
the station's own records — the junction sheet names it. Two visitors
comparing their paper are comparing two different numbers, which they were
not until 2026-12-05: everybody was `017`.

The count lives in `~/.pocketquest-numbers` on the Pi. Nothing needs doing
with it. Two things worth knowing anyway:

- To put it back for a photograph, start the game with
  `POCKETQUEST_NUMBER=017`. That pins the number and writes no count at all.
- Deleting the file starts again at `017`.

A run abandoned with `!` has already taken its number, so the count can be
ahead of the number of people who played. That is the right way round: the
station filed them.

## The narrator, which is now on

Since 2026-12-05 the model runs on the Pi itself and the service starts with
`POCKETQUEST_NARRATOR=on`. It writes one room, `BAY 3`, out of twenty-one,
and nothing in the chapter depends on it.

What that costs, at the table: when a player walks into `BAY 3` the screen
says `THE STATION IS WRITING THIS ONE ITSELF` and nothing prints for about
eight seconds, and it has taken twenty-four. That line is there so the wait
reads as the machine thinking rather than the game crashing -- if you are
standing beside somebody when it happens, it is worth saying out loud that
this is the one page the station writes rather than prints from stock, which
is the part of the project the paper cannot show.

**To turn it off**, delete the `POCKETQUEST_NARRATOR=on` line from
`deploy/pocketquest.service`, `sudo systemctl daemon-reload`, and restart.
`BAY 3` then prints the author's own text, instantly, and no other scene
changes. Worth doing if the Pi is short of memory on the day -- with the
model resident, about 500 MB of the 4 GB is left.
