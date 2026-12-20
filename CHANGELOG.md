# Changelog

## 1.2.0
- Renamed to `easy-flowchart`. All docs, prompts, examples and messages are English.
- Branch labels default to Yes/No. `--lang id` keeps Ya/Tidak.
- `parse()` rejects DOCTYPE and ENTITY declarations.
- New examples: even sum, checkout discount, scores array, scooter start. New test fixture covering every statement type.
- Report lists `estimated_roles` and a note when default colors are estimates. SVG gets `role="img"`, `aria-labelledby` and a `<desc>`. Do-loop Yes label no longer overlaps the back edge.
- Docs: install, usage, how it works, releasing, testing, contributing, security.

## 1.1.0
- Per-element Flowgorithm-style colors (`flowgorithm` theme). Old look kept as `classic-red`.
- `--palette`, `--dump-palette` and a WCAG text-contrast report.
- Linter no longer flags a function's return variable as declared twice.
- Repo layout for Claude Code, `npx skills add`, Gemini CLI and Codex.

## 1.0.0
- Format rules, auto-repair, linter, SVG/PNG renderer, portable prompt.
