# Releasing

GitHub is enough. A release is a git tag; the workflow builds the zip and attaches it.

## First publish

Nothing has been pushed yet. Run these from the repo root after you confirm the owner name and
the license holder in `LICENSE`, `plugin.json`, `marketplace.json` and `SKILL.md`.

```bash
git init -b main
git add .
git commit -m "Initial release"
gh repo create ibralyam/easy-flowchart --public --source . --push \
  --description "AI skill that creates and previews Flowgorithm .fprg flowcharts"
gh repo edit --add-topic flowgorithm --add-topic fprg --add-topic flowchart \
  --add-topic agent-skills --add-topic claude-code --add-topic education
```

The description and topics matter more than usual: the name is generic, and they are what makes
the repo findable by "Flowgorithm".

## Each release

1. Update `CHANGELOG.md`.
2. Set the same version in `.claude-plugin/plugin.json` and `metadata.version` in `SKILL.md`.
3. Run the checks below.
4. Tag and push:

```bash
git tag v1.2.0
git push origin v1.2.0
```

`.github/workflows/release.yml` runs the tests, builds `dist/easy-flowchart.zip` and
`.skill`, and creates the GitHub Release with generated notes.

## Checks before tagging

```bash
python3 -m unittest discover -s tests -v
python3 scripts/build_release.py
claude plugin validate .
python3 -I skills/easy-flowchart/scripts/fprg_tool.py skills/easy-flowchart/assets/example_even_sum.fprg --out-dir /tmp/smoke
```

Also unzip `dist/easy-flowchart.zip` into an empty directory and run the tool from there. The
archive must have `easy-flowchart/SKILL.md` at its top level.

## Where else to list it

- Claude Code users install straight from the repo, no registry needed.
- `npx skills add` also reads the repo directly.
- Optional: submit to community skill lists once the repo has a release and a few users. Each list
  has its own rules.

## Rules for the name

`claude-*` and `anthropic-*` are reserved for plugins. Do not use "Flowgorithm" as the project
name; the project is unofficial, and the README says so.
