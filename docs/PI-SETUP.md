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

Use **Raspberry Pi Imager** (v2.0.11.1 here), and let it do the customisation.

**Pick the OS from Imager's own list. Do not use "Use custom".** This was
learned the hard way on 2026-12-05 and it is the single most expensive mistake
available in this process:

> **Raspberry Pi OS (other)** → **Raspberry Pi OS Lite (64-bit)**

A local `.img.xz` chosen with "Use custom" has no entry in Imager's OS list,
and therefore no `init_format` field. Imager reads that field to decide which
first-boot mechanism to write, so without it **the entire Customisation step is
silently skipped** — the sidebar entry stays grey, `BACK` steps straight over
it, and you get a card with no user, no wifi and no SSH. From the binary:

```
OSListModel: Pruning OS entry with invalid init_format '
(valid values: '', 'systemd', 'cloudinit', 'cloudinit-rpi', 'rpi-preseed', 'none')
```

Staging the image ahead of time to save the download is therefore a false
economy: the download is four minutes, the metadata is what matters.

| Box | Choose |
| --- | --- |
| Raspberry Pi Device | `Raspberry Pi 5` |
| Operating System | **Raspberry Pi OS (other)** → **Raspberry Pi OS Lite (64-bit)** |
| Storage | the 32 GB card — *check the size, it is the only guard* |

Lite, not Desktop: this is a headless appliance that serves a web page, and a
desktop is a pile of things that can go wrong in front of other people.

### The Customisation steps, in v2's order

The sidebar runs Hostname → Localisation → User → Wi-Fi → Remote access →
Raspberry Pi Connect. Each needs NEXT; `SKIP CUSTOMISATION` abandons all of it.

- **Hostname**: `pocketquest`.
- **Localisation**: capital city **Washington DC (United States)**, which fills
  in `America/New_York` and keyboard `us`. Washington and New York share a zone.
- **User**: `rachel`, and a password. **Write the password down.** SSH can be
  made keyless, `sudo` cannot: cloud-init writes `sudo: null`, so there is no
  NOPASSWD rule and every `apt` in `setup-pi.sh` asks for it.
- **Wi-Fi**: SECURE NETWORK, the home SSID — *the current one*; it has changed
  once already and that change is what hid a dead card for two months.
- **Remote access**: Enable SSH. It is one or the other, not both:
  `Use password authentication` or `Use public key authentication`. Public key
  reads `~/.ssh/id_ed25519.pub` via the browse button and means a forgotten
  password cannot lock you out of logging in — it does not help with `sudo`.
- **Raspberry Pi Connect**: leave off. It wants a Raspberry Pi account sign-in,
  and one less service phoning home during a showcase is one less variable.

### What Imager actually writes, on this image

Measured on the written card, not assumed:

```
cmdline.txt:   ... resize cfg80211.ieee80211_regdom=US ds=nocloud;i=rpi-imager-<id>
boot:          user-data   network-config   meta-data
```

**It is cloud-init.** `user-data` carries hostname, timezone, keyboard, the
user and password hash, `ssh_pwauth`, a `runcmd` that enables ssh, and
`packages: [avahi-daemon]` — which is why `pocketquest.local` resolves at all.
`network-config` carries the SSID and PSK as netplan. `meta-data` carries
`instance-id`, and **a new instance-id is what makes cloud-init run**; the
October card failed in part because it kept the old one.

A correction to the first draft of this file, which argued from the packaging
that cloud-init was out because `rpi-preseed` declares `Conflicts: cloud-init`.
That reasoning was sound and the conclusion was wrong: `rpi-preseed` is not
installed in this image, so nothing conflicts, and `cloudinit` is exactly the
`init_format` Imager picked. Reading the written card settled in one minute
what an evening of inference got backwards.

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

The Lite image does not ship `git`, and `setup-pi.sh` lives inside the
repository that `git` is needed to fetch. Install it first — this is not
optional and the error if you skip it (`git: command not found`) looks like a
PATH problem rather than a missing package.

```
sudo apt-get update
sudo apt-get install -y git
git clone -b review-01-response https://github.com/RachelH1213/wordlings.git pocket-quest
sh pocket-quest/deploy/setup-pi.sh
```

`-b review-01-response` matters until that branch is merged: `deploy/` and the
autostart fix in `web.py` are not on `main`, so a plain clone gets a tree with
no `deploy/` directory in it.

That installs the packages, the venv (`--system-site-packages`, because Debian
will not let pip into the system python), `python-escpos`, the udev rule, the
systemd unit, and runs the 157 tests — on the Pi, which has never happened.
It prints what is left to do; all of it needs a decision or a password.

## What is deliberately not written down here

The wifi passwords, home and school. This repository is public. The home SSID
is not named either: a broadcast network name can place an apartment on a map.

Both passwords sit in plaintext on the card, which is unavoidable and means
the card cannot be lent or sold, and losing it means changing both.
