# easy-flowchart

An AI skill that creates, fixes and previews [Flowgorithm](https://www.flowgorithm.org/) (`.fprg`)
flowcharts from a chat message, a piece of code, pseudocode or a photo of a flowchart.

Unofficial. Not affiliated with Flowgorithm or its author. The name Flowgorithm is used only to
name the file format this skill writes.

![Sum of even numbers, drawn by easy-flowchart](docs/images/even_sum.png)

## What you get

- A valid `.fprg` file you can open in Flowgorithm (File > Open).
- A PNG and SVG preview with Flowgorithm-style colors per element, so you can check the flow
  without opening Flowgorithm.
- A JSON report: lint errors, warnings, and every fix the tool applied by itself.

## Why a skill and not a prompt

Models get the `.fprg` format wrong in predictable ways: a `<body>` inside a loop, an `<if>`
without `<else/>`, unescaped quotes or `&`, undeclared variables, an `input` with no question.
The skill carries three parts that deal with this:

| Part | Where | Job |
|---|---|---|
| Format rules | `SKILL.md`, `references/format.md` | The model reads them before writing |
| Repair and lint | `scripts/fprg_tool.py` | Fixes the common slips, reports the rest |
| Renderer | `scripts/fprg_tool.py` | Draws SVG, converts to PNG |

Without code execution (plain chat) the skill falls back to a checklist the model runs on itself.

## Install

| Platform | Command or step |
|---|---|
| Claude (claude.ai) | Download `easy-flowchart.zip` from [Releases](../../releases), then upload it under Plugins or Customize > Skills |
| Claude Code | `claude plugin marketplace add ibralyam/easy-flowchart` then `claude plugin install easy-flowchart@easy-flowchart-skills` |
| Codex, Cursor, Copilot and other agents | `npx skills add ibralyam/easy-flowchart` (not tested yet) |
| Gemini CLI | `gemini skills install https://github.com/ibralyam/easy-flowchart --path skills/easy-flowchart` (not tested yet) |
| Gemini app, ChatGPT | Upload the skill folder if your account has Skills (not tested yet), otherwise paste a prompt from `prompts/` or `skills/easy-flowchart/references/prompt-portable.md` |

Only Claude Code and the zip upload format were tested. To test another platform, follow [docs/testing.md](docs/testing.md). Details, limits and the date each platform was checked: [docs/install.md](docs/install.md).

## Use

Ask in plain words, in any language:

- "Make a flowchart for a checkout: keep asking for item prices until I say stop, 10% off above 100."
- "Turn this Python function into a .fprg" and attach the code.
- "Add input validation for scores from 0 to 100" and attach an existing `.fprg`.
- "Here is a photo of my flowchart, rebuild it as a .fprg."

Run the tool yourself:

```bash
python3 skills/easy-flowchart/scripts/fprg_tool.py draft.fprg --out-dir out --png
```

It writes `out/<name>.fprg`, `.svg` and `.png`, and prints the JSON report. The full option list,
report format and exit codes are in [docs/usage.md](docs/usage.md).

## Limits

- Output was linted and rendered by the tool but not opened in the Flowgorithm desktop app.
- Flowgorithm's default color scheme is called Pastel. Its docs name three element colors (Input
  blue, Output green, Declare yellow) and publish no hex values, so the other roles are
  estimates. See [palette.md](skills/easy-flowchart/references/palette.md) to calibrate them.
- The renderer does not reproduce Flowgorithm's own layout exactly.
- Supported statements: declare, input, output, assign, if, while, for, do, call, comment.
- It draws and validates. It does not run the program.

## Repository layout

```
skills/easy-flowchart/   the skill: SKILL.md, scripts/, references/, assets/
.claude-plugin/          Claude Code plugin and marketplace manifests
prompts/                 1,500-character prompt for ChatGPT Custom Instructions
docs/                    install, usage, how it works, releasing
tests/                   unit tests and fixtures
scripts/build_release.py builds dist/easy-flowchart.zip and .skill
```

## Develop

```bash
python3 -m unittest discover -s tests -v
python3 scripts/build_release.py
```

Manual platform test plan: [docs/testing.md](docs/testing.md). Contribution rules: [CONTRIBUTING.md](CONTRIBUTING.md). Security notes: [SECURITY.md](SECURITY.md).
How the pipeline works: [docs/how-it-works.md](docs/how-it-works.md).

## Credits and license

The format rules, auto-repair, linter and renderer are ported from
[FPRG Builder](https://fprg-builder.my.id/). One deliberate change: a function's return variable
may now be declared in its body without a "declared more than once" error.

MIT. See [LICENSE](LICENSE).
