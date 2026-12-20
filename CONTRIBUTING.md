# Contributing

## Set up

Python 3.11 or newer. No dependencies for the tool or the tests. `cairosvg` is optional for PNG.

```bash
python3 -m unittest discover -s tests -v
```

## What a good change looks like

- It fixes a real failure: attach the `.fprg` or model output that broke.
- It adds a test that fails without the change.
- It keeps `fprg_tool.py` standard library only and in one file.
- It keeps `SKILL.md` under 500 lines. Long material goes to `references/`.

## Rules for text

Applies to docs, `SKILL.md`, prompts, error messages and code comments.

- English.
- Say only what the reader needs. One reason per decision, no filler.
- No em dashes, no buzzwords ("seamless", "powerful", "robust"), no generic calls to action.
- Do not claim something is verified unless you ran the check. Estimates are labeled as estimates.
- Code comments explain why, never what.

## Adding a lint rule

1. Add the check in `lint()` with a message that names the element and the fix.
2. Add a broken sample and a test asserting the message.
3. Describe the rule in `references/format.md`.

## Changing colors

Edit `THEMES` and the matching `assets/palettes/*.json` (a test checks they agree). Every role
must keep a text contrast of 4.5 or more. If you measured the color in Flowgorithm itself, say so
in `references/palette.md` and move it from the estimated list to the verified list.

## Pull requests

One topic per PR. State what you ran and what it printed. Update `CHANGELOG.md` for anything a
user would notice.

## Design direction

The preview should look like Flowgorithm's default scheme, so users need not open Flowgorithm.
The SVG has no animation and no effects beyond fills, outlines and arrows. Keep it that way.
