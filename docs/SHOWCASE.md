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

## What is off

The narrator stays off. It is one scene of twenty-one, it needs a model host
the Pi cannot be, and nothing in the chapter depends on it. The AI part of
this project is told in the README and in the measurements, not on the table.
