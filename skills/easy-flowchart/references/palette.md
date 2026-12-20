# Palette: matching Flowgorithm's default look

`fprg_tool.py` colors each element type separately, like Flowgorithm, instead of one accent
color. Default theme: `flowgorithm` (pastel fills, thin dark outline, white background).
Other built-in theme: `classic-red` (the first version, kept for compatibility).

## What was verified (and from where)

| Fact | Source |
|---|---|
| Latest Flowgorithm is 4.5 (8 Oct 2024) | flowgorithm.net |
| The default color scheme is named **Pastel**; customizable schemes since v2.5 | flowgorithm.org, System Administrator Notes. Found in an earlier session, page not re-opened on 20 Dec 2026 |
| Input = blue parallelogram, Output = green parallelogram | flowgorithm.org features page; TestingDocs Input and Output pages |
| Declare = pale yellow once it holds a variable (gray while empty) | TestingDocs Declare page; "Let's dive into Flowgorithm" gitbook ("yellow rectangle") |
| Shape colors are shared by generated code and console; watch window: Integer blue, Real purple, String red, Boolean teal | flowgorithm.org features page |
| Control line turns orange when a symbol can be added there (editor only, not drawn) | TestingDocs |

## What is NOT verified

Flowgorithm does not publish hex values for its schemes, and the sources above name colors for
only three element types. So:

- `declare`, `input`, `output`: the HUE is verified, the exact hex is an eyeballed pastel.
- `assign`, `call`, `if`, `while`/`for`/`do`, `terminal` (Main/End/Return): ESTIMATED, chosen to sit
  in the same pastel family. They may differ from the real scheme.

To make them exact, get one screenshot of a Flowgorithm chart using every symbol (default
Pastel scheme, 100% zoom), sample the fill of each shape (any color picker, or Pillow
`Image.getpixel` at the shape centre) and put the values in a JSON file:

```json
{"assign": "#RRGGBB", "call": "#RRGGBB", "if": "#RRGGBB", "while": "#RRGGBB",
 "for": "#RRGGBB", "do": "#RRGGBB", "terminal": "#RRGGBB"}
```

then run `python3 skills/easy-flowchart/scripts/fprg_tool.py chart.fprg --palette my_palette.json`, or paste them into
`THEMES['flowgorithm']` in the script to make them the default.

## Why each estimated color

| Role | Fill | Reason |
|---|---|---|
| assign | `#ffddb0` peach | Distinct from the yellow declare box next to it |
| call | `#ebcdeb` light purple | Marks a jump to another function |
| if | `#f8cbd2` light pink | Decision shapes should stand out from the rectangles |
| while, for, do | `#d8ccf0` lavender | One color for all loops so a loop reads as one family |
| terminal | `#e2e2e2` gray | Start and End should not compete with the steps |

## Palette keys

`bg`, `line`, `text`, `muted` (branch labels), `stroke`, `strokeWidth`, `lineWidth`, and one key
per role: `declare assign input output call if while for do terminal other`. A role value is a fill
string, or `{"fill": "...", "stroke": "...", "width": 2, "text": "..."}`.
`python3 skills/easy-flowchart/scripts/fprg_tool.py x --dump-palette [--theme NAME]` prints the active palette.

## Contrast

Every run reports `text_contrast`: WCAG ratio of text on each element fill (AA needs 4.5 or more).
The default theme scores 11 to 16 on all roles. If you edit colors, keep dark text on light fills
and re-check that report.

## Disclosure in the output

With the default theme the report lists `estimated_roles` and adds a note naming them. Roles you
override with `--palette` are removed from that list.
