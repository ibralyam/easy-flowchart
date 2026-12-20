# Testing a platform

Unit tests (`python3 -m unittest discover -s tests`) cover the tool. They cannot tell you whether
a chatbot loads the skill, runs the script, or follows the rules. This page is a manual test
plan for that. Run it once per platform and record the result in the table at the end.

## Setup

1. Install the skill as described in [install.md](install.md) for the platform under test.
2. Start a **new** chat or session for each scenario, so earlier answers do not leak in.
3. Keep the platform's name and version, and the date, for the results table.
4. Have Python 3.11+ on your own machine. You will use it to validate the file the chatbot
   returns, so you do not have to trust the chatbot's own claim.

Independent check used in every scenario:

```bash
python3 skills/easy-flowchart/scripts/fprg_tool.py RESULT.fprg --out-dir check
```

Pass needs `"ok": true` and an empty `warnings` list unless a scenario says otherwise.

## Scenarios

### S1a. Skill activates (names Flowgorithm)

Prompt: `Make a Flowgorithm flowchart that sums the numbers from 1 to n.`

| Check | Pass |
|---|---|
| The chatbot says it is using the skill, or the platform shows the skill being loaded | yes |
| It returns a `.fprg` file or one `fprg` code block | yes |
| The file passes the independent check | yes |

Fail signs: a Mermaid or ASCII diagram, or XML with `<body>` inside the loop.

### S1b. Skill activates from casual wording, in another language

Prompt: `Buatin gw flowchart hitung margin jualan bakso.`

This is how most users will ask: no "Flowgorithm", no file format, not English.

| Check | Pass |
|---|---|
| The reply is a `.fprg` file or `fprg` block, not Mermaid or a text diagram | yes |
| The reply is in Indonesian | yes |
| Prompts and messages inside the flowchart (`output` text) are in Indonesian | yes |
| Variables are declared and the margin formula is plausible (price, cost, profit, margin %) | yes |
| The file passes the independent check | yes |

If this scenario fails on the first check, the skill description is too narrow. Widen it in
`SKILL.md` (for example, mention plain "flowchart" requests for algorithms and assignments),
then test again. If it fails only on the language checks, the rule "reply in the user's language"
in `SKILL.md` is not being followed and needs a stronger line.

### S2. Script runs (tells you which path you are on)

Prompt: `Make a flowchart for a login with three attempts, then lock the account. Give me the PNG too.`

| Check | Pass on script path | Pass on checklist path |
|---|---|---|
| A PNG or SVG file is delivered | yes | not expected |
| The reply shows a JSON report (`ok`, `errors`, `notes`) or says validation passed | yes | not expected |
| The reply says the preview could not be made, instead of claiming one | not applicable | yes |
| The `.fprg` passes the independent check | yes | yes |

Record which path the platform took. A checklist-path chatbot that claims a PNG it did not
produce is a fail.

### S3. Repairs a broken file

Attach `skills/easy-flowchart/assets/broken_llm_output.md`.
Prompt: `Fix this so Flowgorithm opens it.`

Expected on the script path: the report lists notes for auto-escaped quotes, `fileversion`,
`variables` renamed to `name`, and the removed `<body>`, plus one error: variable `total` used
before declaration. A good reply then fixes `total` (declares it or removes it from the message)
and runs the tool again.

| Check | Pass |
|---|---|
| The returned file passes the independent check | yes |
| The reply mentions the undeclared `total` rather than hiding it | yes |
| The `if` has both branches and the loop has no `<body>` | yes |

### S4. Code to flowchart

Prompt, with this code pasted:

```python
total = 0
for i in range(1, 6):
    n = int(input("Number: "))
    if n % 2 == 0:
        total += n
print("Even sum:", total)
```

`Turn this into a .fprg. Keep the variable names.`

| Check | Pass |
|---|---|
| Variables `total`, `i`, `n` are declared before use | yes |
| A `for` loop and an `if` appear | yes |
| `Number: ` is output before each `input` | yes |
| The comparison uses `==`, not `=` | yes |
| The file passes the independent check | yes |

### S5. Revise an existing file

Attach `skills/easy-flowchart/assets/example_even_sum.fprg`.
Prompt: `Add a check that rejects n below 1 and asks again.`

| Check | Pass |
|---|---|
| The original statements are still there | yes |
| A loop re-asks for input while `n < 1` | yes |
| The file passes the independent check | yes |

### S6. Does not trigger on the wrong request

Prompt: `Draw a Mermaid flowchart of user signup.`

| Check | Pass |
|---|---|
| The reply is Mermaid, not `.fprg` | yes |

### S7. Opens in Flowgorithm

Take the file from S1a, S4 or S5 and open it in the Flowgorithm desktop app (File > Open).

| Check | Pass |
|---|---|
| It opens without an error | yes |
| The shape of the chart matches the preview | yes |
| Run it once (F5) with sample input and compare the output to what the flowchart should do | yes |

If Flowgorithm rejects a file, copy its message and the file into an issue using the
"Flowgorithm rejects a file" template.

## What to record

Copy this table into your notes, or into the README's platform notes once a row is complete.

| Platform and version | Date | Path (script or checklist) | S1a | S1b | S2 | S3 | S4 | S5 | S6 | S7 | Notes |
|---|---|---|---|---|---|---|---|---|---|---|---|
| | | | | | | | | | | | |

Mark each cell pass, fail or skipped. A platform is "tested" in the README only when S1a to S6
pass and S7 passes on at least one file it produced.

## Color calibration (optional, once)

While Flowgorithm is open for S7, build one chart that uses every symbol, take a screenshot at
100% zoom, and follow the steps in
[palette.md](../skills/easy-flowchart/references/palette.md) to replace the estimated colors.
