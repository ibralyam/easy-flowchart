# Usage

## Prompts that work well

| You want | Say | Attach |
|---|---|---|
| New flowchart | "Flowchart for a login with three attempts, lock the account after the third failure" | nothing |
| From code | "Convert this function to a .fprg. Keep variable names" | the source file |
| From a problem | "Make a .fprg for this assignment" | the PDF or a photo |
| From a drawing | "Rebuild this flowchart as a .fprg" | the photo |
| Revision | "Add a retry loop around the input" | the `.fprg` |

Tips: name the inputs and outputs you expect, say which language the on-screen messages should be
in, and say if the flow must stay interactive (menus, repeat until valid).

## Open the result in Flowgorithm

File > Open, choose the `.fprg`. If Flowgorithm rejects a file, send the error text back to the
model and ask it to fix the XML, then re-run the tool.

## Command line

```
python3 skills/easy-flowchart/scripts/fprg_tool.py INPUT [options]
```

`INPUT` is a `.fprg` or `.xml` file, a chat or markdown file that contains a fenced `fprg` block,
or `-` for standard input.

| Option | Default | Meaning |
|---|---|---|
| `--out-dir DIR` | `.` | Where to write the files |
| `--name BASE` | from the flowchart name | Base file name |
| `--png` | off | Also write a PNG (needs `cairosvg`, `rsvg-convert` or `inkscape`) |
| `--lang en\|id` | `en` | Branch labels: Yes/No or Ya/Tidak |
| `--theme NAME` | `flowgorithm` | `flowgorithm` (pastel, per element) or `classic-red` |
| `--palette FILE` | none | JSON file that overrides palette keys |
| `--dump-palette` | off | Print the active palette as JSON and exit |

Install a PNG backend with `pip install cairosvg`, or put `rsvg-convert` on your PATH. Without
either, the tool writes the SVG and notes that the PNG was skipped.

### Exit codes

| Code | Meaning |
|---|---|
| 0 | No lint errors (warnings may exist) |
| 1 | Lint errors. Files were still written |
| 2 | The XML could not be parsed. Nothing was written |

### Report

The tool prints JSON:

```json
{
  "ok": false,
  "fatal": null,
  "errors":   [{"text": "Variable \"total\" used before declaration (<output>).", "where": "Main > output"}],
  "warnings": [{"text": "<input variable=\"x\"> is not preceded by an <output> prompt.", "where": "Main > input"}],
  "notes":    ["<body> inside <while> removed (loop content goes directly under the loop tag)."],
  "files":    ["out/score-check.fprg", "out/score-check.svg", "out/score-check.png"],
  "theme": "flowgorithm",
  "text_contrast": {"declare": 15.7, "input": 11.8, "branch-label": 7.5}
}
```

`errors` must be empty before delivery. `warnings` are judgment calls. `notes` list automatic
repairs. `text_contrast` is the WCAG ratio of text on each element fill (4.5 or more passes AA).

## Change the colors

1. Dump a template: `python3 skills/easy-flowchart/scripts/fprg_tool.py x --dump-palette > my.json`
   (or copy one from `skills/easy-flowchart/assets/palettes/`).
2. Keep only the keys you want to change, for example `{"assign": "#ffd9a8"}`.
3. Run with `--palette my.json`. Check `text_contrast` stays at 4.5 or more.

Keys: `bg line text muted stroke strokeWidth lineWidth` and one per role: `declare assign input
output call if while for do terminal other`. A role is a fill string or
`{"fill": "...", "stroke": "...", "width": 2, "text": "..."}`.

To match Flowgorithm exactly, follow the calibration steps in
[palette.md](../skills/easy-flowchart/references/palette.md).

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `fatal` with an XML parse message | Broken markup. Fix the line shown, or ask the model to re-send the whole file |
| `DOCTYPE and ENTITY declarations are not allowed` | `.fprg` never needs them. Remove the declaration |
| `Variable "x" used before declaration` | Add a `declare` before the first use, in the same function |
| Flowgorithm refuses the file | Check the file is the one the tool wrote, not the model's draft, then send Flowgorithm's message to the model |
| No PNG written | Install `cairosvg` or `rsvg-convert` |
| Text looks cramped in the picture | Long labels wrap at fixed widths. Shorten the text |
| The model ignores the skill | Say "use the easy-flowchart skill", or check the skill is enabled for your account |
