# Security

## What the tool does

`fprg_tool.py` reads one input file or standard input, writes files to `--out-dir`, and may call
`rsvg-convert` or `inkscape` for PNG output. It makes no network requests and does not execute the flowchart.

## Known risk and the guard

Python's `xml.etree.ElementTree` expands internal entities, so a crafted file can use many nested
entities to exhaust memory. `.fprg` files never need a DTD, so `parse()` rejects any input that
contains a DOCTYPE or ENTITY declaration before parsing. The guard is a text match, covered by a
test, and has not had an independent review.

Other points:

- Default output file names come from the flowchart name through `slug()`, which keeps ASCII
  letters, digits, spaces (turned into hyphens), underscores and hyphens. A name passed with
  `--name` is used as given.
- `rsvg-convert` and `inkscape` are run with a fixed argument list, never through a shell.
- Treat a `.fprg` from someone else like any downloaded file. Open it in Flowgorithm only if you
  trust the source.
- A skill can instruct an agent to run scripts. Read `SKILL.md` and `scripts/` before installing a
  skill from any source, this one included.

## Reporting

Use GitHub's private vulnerability reporting on this repository (Security tab > Report a
vulnerability). Include the input file and the command. Expect a first reply within 7 days.
