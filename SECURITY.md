# Security

Wordlings is a course project meant to run on a private network at a stand.

## What to know before running it

- The game serves its screen over plain HTTP with no login. With
  `POCKETQUEST_SCREEN_HOST=0.0.0.0`, anyone on the same network can open it
  and play. Do not expose it to the internet.
- Words typed by visitors are passed to a local language model. The model's
  reply is checked by code and can only choose one of three elements and write
  one short sentence. See "What the model does, and what stops it" in the
  README.
- Typed words are saved on the device. See "Privacy" in the README.

## Reporting a problem

Open an issue on GitHub. If the problem should not be public, use GitHub's
"Report a vulnerability" button on the repository's Security tab.
