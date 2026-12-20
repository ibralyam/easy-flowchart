# How it works

`skills/easy-flowchart/scripts/fprg_tool.py` is one file, standard library only. It runs these
stages in order.

```
raw text -> extract_xml -> repair_attrs -> parse -> normalize -> serialize -> lint -> render_svg -> PNG
```

| Stage | Function | What it does |
|---|---|---|
| Extract | `extract_xml` | Pulls XML out of a chat reply: fenced `fprg`/`xml` block first, otherwise the first `<flowgorithm>` element |
| Repair attributes | `repair_attrs` | Escapes bare `&` and `<` and unescaped inner quotes in attribute values so the parser accepts the file |
| Parse | `parse` | `xml.etree.ElementTree`. Refuses DOCTYPE and ENTITY declarations first |
| Normalize | `normalize`, `norm_block` | Fixes structure and records each fix as a note (below) |
| Serialize | `serialize` | Writes Flowgorithm's own layout: XML declaration, fixed attribute order, escaped values |
| Lint | `lint` | Reports errors and warnings without changing the file |
| Render | `render_svg` | Lays out the tree and writes SVG |
| PNG | `svg_to_png` | `cairosvg`, else `rsvg-convert`, else `inkscape`, else skipped with a note |

## Normalize fixes

- Sets `fileversion` to 3.0 and adds missing `attributes` (name, authors, about, saved). The default author is `easy-flowchart`.
- Adds missing `type`, `variable` and `parameters` to each function.
- Removes `<body>` inside `while`, `for`, `do` (loops hold their content directly).
- Adds a missing `<then/>` or `<else/>` to an `if` and puts `<else>` last.
- Renames `variables=` to `name=` on `declare`, fixes type capitalization, defaults `array` and `size`.
- Defaults `newline` on `output` and `direction`/`step` on `for`.

Fixes that change meaning (the `variables=` rename, the `<body>` removal, auto-escaping) are
recorded in the report's `notes`. Silent defaults are limited to missing attributes.

## Lint checks

Errors (exit 1): no function or no `Main`; variable used, read by `input`, assigned or used as a
loop variable before `declare`; variable declared twice; invalid variable name or `declare` type;
`declare` or `assign` without name or expression; `if`/`while`/`do` without condition; `for`
missing an attribute; unbalanced quotes or parentheses; unknown tag inside a body.

Warnings: `input` not preceded by an `output` prompt; condition with a single `=`; array without
size; value type mismatching the variable type; call to a function that is neither built-in nor
user-defined; `for` direction other than inc/dec; return variable never declared.

The full rule set is in [format.md](../skills/easy-flowchart/references/format.md).

## Renderer

Layout is recursive. Each statement becomes a node with a width, a height and a center line;
`seq` stacks nodes, `if_node` places the branches side by side and joins them below, `loop_node`
and `do_node` add the back edge on the left. Text width is estimated with a character-width
table, so labels wrap at fixed pixel widths (`wrap_text`).

Shapes follow Flowgorithm: rounded terminals, rectangles for declare and assign, parallelograms
for input and output, diamonds for `if` and `while`, hexagons for `for`, and a rectangle with
side bars for `call`.

Colors come from `THEMES`. A theme maps each role to a fill, stroke and text color; `build_css`
turns it into CSS classes in the SVG, and `contrast_report` computes the WCAG ratio of text on
each fill. `--palette` merges a user JSON file over the chosen theme.

## Differences from FPRG Builder

The tool is a Python port of the JavaScript in FPRG Builder, with these changes:

| Change | Reason |
|---|---|
| Return variable of a function is not pre-registered | The JS linter reported "declared more than once" for a correct file |
| DOCTYPE and ENTITY rejected | Blocks entity-expansion payloads, `.fprg` never needs them |
| Per-role palette and `--palette` | Preview matches Flowgorithm's look |
| `text_contrast` in the report | Lets a custom palette be checked |
| Branch labels default to English | `--lang id` keeps Ya/Tidak |

## What it does not do

It does not execute the algorithm, does not read binary `.fprg` variants, and does not match
Flowgorithm's exact pixel layout. Hand-written coordinates are not used because `.fprg` stores
none: Flowgorithm lays out the chart when it opens the file.
