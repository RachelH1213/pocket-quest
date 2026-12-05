# Building the Pi from nothing

Written 2026-12-04, the night the card turned out not to have booted since
2026-10-06. Nobody had noticed, because every decision for two months was
screen, chapter, tests and prose — laptop work, which is what the
hardware/logic split is for.

The lesson, and the reason for this file: **the card held things the
repository did not.** The udev rule existed only there; `docs/PROJECT.md` had
its path and its purpose but not its contents. A rebuild is now ten minutes
and no archaeology.

## 1. Write the card

Use **Raspberry Pi Imager**, and let it do the customisation. Not cloud-init.

A verified image is already on the laptop, so Imager has nothing to download:

```
~/Documents/pi-card-backup-20261204/image/raspios_lite_arm64_latest.img.xz
```

`2026-12-04-raspios-trixie-arm64-lite.img.xz`, sha256 checked against the
published one and matching. Choose it with **Use custom** in the OS list.

| Box | Choose |
| --- | --- |
| Raspberry Pi Device | `Raspberry Pi 5` |
| Operating System | **Use custom** → the file above |
| Storage | the 32 GB card — *check the size, it is the only guard* |

Next → **Edit Settings**:

- **General**: hostname `pocketquest`; username `rachel` with a password;
  configure wireless LAN with the home SSID, country `US`; timezone
  `America/New_York`.
- **Services**: enable SSH, **public-key authentication only**, and confirm
  the box holds a line beginning `ssh-ed25519` — Imager reads
  `~/.ssh/id_ed25519.pub`, which is the key the old card used.

Lite, not Desktop: this is a headless appliance that serves a web page, and a
desktop is a pile of things that can go wrong in front of other people.

### Why Imager and not the card's own files

Measured on the image itself rather than assumed, which is the whole point:

- **cloud-init is out.** `rpi-preseed`, the package that now does first-boot
  customisation on Raspberry Pi OS, declares `Conflicts: cloud-init`. The old
  card was provisioned by cloud-init and worked exactly once.
- **`custom.toml` is out.** The string does not appear anywhere in the
  2026-12-04 Lite image. Writing one would have been a fourth guess in one
  evening.
- The stock `cmdline.txt` has `resize` and **no `init=` hook**, so the classic
  `firstrun.sh` entry point is not wired up either.

Imager knows which mechanism this image uses. We do not have to.

### If Imager's customisation ever fails

Two mechanisms were confirmed present in the image by reading its own code,
and both work by dropping a file on the boot partition:

- `ssh` (empty file) — `sshswitch` enables the SSH server. Installing a key
  does **not** start the server; this is the step that costs an hour.
- `userconf.txt` — one line, `username:hashed-password`, read by
  `userconfig.service`. Hash with `openssl passwd -6`.

Wifi has no equally reliable drop-in file under NetworkManager, so if it comes
to this, set wifi afterwards over a wired connection or with `nmcli`.

## 2. First boot

Card in, **printer plugged in and switched on**, power in. Then:

```
ssh rachel@pocketquest.local
```

If the name does not resolve, mDNS is a convenience and not a guarantee —
find the address on the router, or scan the subnet for port 22.

## 3. Everything else

```
git clone https://github.com/RachelH1213/pocket-quest.git
sh pocket-quest/deploy/setup-pi.sh
```

That installs the packages, the venv (`--system-site-packages`, because Debian
will not let pip into the system python), `python-escpos`, the udev rule, the
systemd unit, and runs the 157 tests — on the Pi, which has never happened.
It prints what is left to do; all of it needs a decision or a password.

## What is deliberately not written down here

The wifi passwords, home and school. This repository is public. The home SSID
is not named either: a broadcast network name can place an apartment on a map.

Both passwords sit in plaintext on the card, which is unavoidable and means
the card cannot be lent or sold, and losing it means changing both.
