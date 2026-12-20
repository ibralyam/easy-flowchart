---
name: easy-flowchart
description: Create, fix and preview Flowgorithm (.fprg) flowcharts from a description, pseudocode, source code, a problem statement or a photo of a flowchart. Use when the user mentions Flowgorithm or a .fprg file, or wants an algorithm flowchart for a course or assignment. Outputs a validated .fprg file plus a PNG/SVG preview. Not for Mermaid, PlantUML, draw.io or other diagram formats.
license: MIT
compatibility: Validation and rendering need Python 3.11+ (tested on 3.11 to 3.13, standard library only). PNG export is optional (cairosvg or rsvg-convert). Without code execution the skill falls back to a manual checklist.
metadata:
  author: ibralyam
  version: "1.2.0"
  unofficial: "Not affiliated with Flowgorithm or its author."
---

# easy-flowchart

Turns a request into a valid Flowgorithm 3.0 `.fprg` file and a picture of it. Reply in the
user's language. Text inside the flowchart (prompts, messages) is in the user's language too.

## Workflow

1. **Read the input.** Translate code, pseudocode, a problem statement or a flowchart photo into
   an algorithm. If the request is vague but workable, build the best version and state the
   assumption in one line. Ask only when every possible answer would make the result wrong.
2. **Write the XML** following the hard rules below. Read `references/format.md` before the first
   file of a session; it has the full tag reference and patterns.
3. **Validate and render:**
   ```bash
   python3 scripts/fprg_tool.py draft.fprg --out-dir out --png
   ```
   The input may be a bare `.fprg` or a chat file containing a ```fprg fence. Read the JSON report.
   Fix every item in `errors`, weigh each `warnings` item, re-run until `errors` is empty.
   `notes` lists what the tool repaired by itself. Deliver the repaired file the tool wrote, not
   your draft.
4. **Deliver** the `.fprg` and the `.png` (or `.svg`). Reply with one or two sentences: what you
   built or changed, and any assumption. Paste XML into the chat only if the user asks or files
   cannot be delivered.
5. **Revise** by re-sending the complete document with the change applied, never a diff. An
   attached `.fprg` is the document to revise.

No code execution (plain chat)? Skip step 3, run the checklist below by hand, and output exactly
one ```fprg block with the full XML. `references/prompt-portable.md` is the standalone version.

## Hard rules

1. Root is `<flowgorithm fileversion="3.0">` with `<attributes>` (`name`, `authors`, `about`) and
   at least one `<function>`. A function named `Main` is required:
   `<function name="Main" type="None" variable=""><parameters/><body>...</body></function>`.
2. Statements allowed in a body: `declare`, `input`, `output`, `assign`, `if`, `while`, `for`,
   `do`, `call`, `comment`. No `switch`, `break` or `return` tags.
3. `<declare name="a, b" type="Integer" array="False" size=""/>`. One type per tag, names
   comma-separated in `name`, never `variables`. Types: Integer, Real, String, Boolean. Declare
   every variable before use, loop counters and return variables included.
4. `<if>` always has both `<then>` and `<else>` (`<else/>` when empty).
5. Loop content sits directly under the loop tag. No `<body>` wrapper inside `while`, `for`, `do`.
   `do` repeats while its condition is True, so "repeat until X" needs `Not`.
6. Every `<input>` is immediately preceded by an `<output>` that asks the question.
7. XML-escape attribute values: `"` as `&quot;`, `&` as `&amp;`, `<` as `&lt;`, `>` as `&gt;`.
   Strings use double quotes and join with `&`: `expression="&quot;Total: &quot; &amp; total"`.
8. Compare with `== != < > <= >=`, combine with `And Or Not`, use `Mod` for remainders. A single
   `=` in a condition is a bug.
9. Output text is plain and short. No emoji, no divider lines such as `=====`.
10. Tree or list topics (menus, categories) become an interactive flow: ask for a choice, branch
    with `if`, repeat with a loop. Do not stack a flat run of `output` statements.
11. Do not draw ASCII or Mermaid unless asked. The script draws the chart.

## Checklist for manual mode

- [ ] `Main` exists and only allowed tags are used
- [ ] every variable declared once, before first use, names match `[A-Za-z_][A-Za-z0-9_]*`
- [ ] every `if` has `then` and `else`, and no loop contains `<body>`
- [ ] every `input` follows a question `output`
- [ ] conditions use `==`, parentheses and quotes are balanced
- [ ] `"` `&` `<` `>` are escaped in every attribute
- [ ] types fit: no String assigned to an Integer, and so on

## Files

| Path | Purpose |
|---|---|
| `scripts/fprg_tool.py` | Repair, normalize, lint and render (SVG, plus PNG through cairosvg or rsvg-convert) |
| `references/format.md` | Full tag and attribute reference, expressions, patterns, linter messages |
| `references/palette.md` | Which colors are verified against Flowgorithm and how to calibrate the rest |
| `references/prompt-portable.md` | Self-contained prompt for chatbots without skill support |
| `assets/example_*.fprg` | Four valid examples covering every statement type |
| `assets/broken_llm_output.md` | A typical bad model answer, used to test the auto-repair |
| `assets/palettes/*.json` | Palette templates for `--palette` |

Tool options: `--theme flowgorithm|classic-red`, `--palette file.json`, `--lang en|id` (branch
labels Yes/No or Ya/Tidak), `--name`, `--out-dir`, `--png`, `--dump-palette`. Exit code 0 means
no errors, 1 means lint errors (files are still written), 2 means the XML could not be parsed.
