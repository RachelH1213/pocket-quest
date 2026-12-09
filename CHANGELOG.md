# Changelog

The notable changes in each release. Releases are named and dated, not
numbered. The full record is the commit history.

## Wordlings — 2026-12-09

A second game on the same device, and the one shown at the Final Showcase.

### Added

- **Wordlings**: type a word, a model on the Pi reads it into a creature, the
  creature climbs a ladder of three champions. `arena.py`.
- Fights with four moves, three elements, three tempers, six specials and
  weather.
- Eighteen creatures drawn by code, and creatures assembled from parts for any
  other word.
- Shiny and secret creatures, numbered cards, seventeen titles, a collection.
- A web screen with animation, music and sound generated in the browser.
- Settings, a help card, keyboard hints on every button, full screen.
- English and Chinese throughout.
- A printed creature card and a printed result slip: a trophy for first place,
  the visitor's creature, dizzy stars over its head and a plaster on it, for a run that keeps no seat.
- REPRINT CARD (P) at the goodbye and PRINT CARD in the collection, once per
  visit to that screen; `arena.py --print-board` for the stand's board.
- COLLECTION (C) on the goodbye: the stand's book, open on this run's creature,
  marked YOU; its BACK is the title.
- Tap to explain: every chip, icon and number with no words on it opens a small
  bubble with its name and one line.
- A run carries on when the printer is out of paper or stops answering, and
  says so on the screen.
- A blocklist for words the stand will not hatch.
- `tools/balance.py`, a simulator for tuning the fight rules.
- `tools/layout_check.js`, a headless check that nothing overlaps or is cut.
- `docs/MAKING-OF.md`, `CONTRIBUTING.md`, this file.

### Changed

- The README now describes Wordlings. The chapter's page moved to
  `docs/CHAPTER.md`.
- `hardware.py`: a receipt may carry a picture among its lines.

### Unchanged

- Pocket Quest: The Lost Signal still runs with `python3 pocketquest.py`, and
  its 299 tests still pass.

## Pocket Quest: The Lost Signal — 2026-12-01

The first complete game: an adventure printed on receipt paper.

### Added

- One chapter, playable end to end: nine places, three endings, twelve kinds
  of paper.
- A puzzle solved by comparing two printed receipts.
- A screen (terminal or web page) for the map, the clock and the choices.
- An optional AI narrator through Ollama, with a harness that checks what it
  wrote.
- English and Chinese.
- Raspberry Pi 5 and USB thermal printer support, with setup scripts.
