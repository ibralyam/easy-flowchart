# Install

Checked on 19 December 2026. Menus change often. If a label differs, search the app's settings
for "skills" or "plugins". Items marked **unverified** come from a third-party source I could not
match to an official page.

The skill follows the open [Agent Skills](https://agentskills.io/specification) format: a folder
`easy-flowchart/` holding `SKILL.md` (required) and `scripts/`, `references/`, `assets/`. The
folder name must equal `name` in `SKILL.md`.

Get the files from [Releases](../../releases): `easy-flowchart.zip` and `easy-flowchart.skill`
are the same archive. Or clone the repo and use `skills/easy-flowchart/`.

## Claude (claude.ai)

Needs code execution and file creation enabled (Settings > Capabilities). Skills are available on
Free, Pro, Max, Ultra, Team and Enterprise ([Claude help](https://support.claude.com/en/articles/12512180-using-skills-in-claude)).

1. Open Plugins in the sidebar (or claude.ai/plugins), choose Add, then Upload plugin, and pick the zip.
2. If your sidebar still says Customize: Customize > Skills > + > Create skill > Upload a skill.
3. Ask for a flowchart. The skill loads when the request matches its description.

Team and Enterprise owners can disable user-created skills in Organization settings.

## Claude Code

```bash
claude plugin marketplace add ibralyam/easy-flowchart
claude plugin install easy-flowchart@easy-flowchart-skills
```

Inside a session, `/plugin` does the same. Without a marketplace, copy `skills/easy-flowchart`
to `~/.claude/skills/` (all projects) or `.claude/skills/` (one project). Skills enabled in your
claude.ai account also sync into Claude Code when you sign in with the same account.

## Codex and the ChatGPT desktop app

Codex reads skills from `.agents/skills/` in the repo and parents, `~/.agents/skills/` for the
user ([source](https://learn.chatgpt.com/docs/build-skills)).

```bash
npx skills add ibralyam/easy-flowchart -a codex
# or by hand
mkdir -p ~/.agents/skills && cp -r skills/easy-flowchart ~/.agents/skills/
```

Invoke with `$easy-flowchart` in Codex, or `@` in ChatGPT. Restart Codex if it does not show up.

## Gemini CLI

Reads `~/.gemini/skills/` or `~/.agents/skills/` (user) and `.gemini/skills/` or
`.agents/skills/` (workspace) ([source](https://geminicli.com/docs/cli/skills/)).

```bash
gemini skills install https://github.com/ibralyam/easy-flowchart --path skills/easy-flowchart --consent
gemini skills list
```

That page also says Gemini CLI was replaced by Antigravity CLI on 18 June 2026 for some user
tiers. The skills location in Antigravity is **unchecked**.

## Gemini app (web and Mac)

Google announced Skills as the replacement for Gems on 30 September 2026
([Unite.ai](https://www.unite.ai/google-brings-reusable-skills-to-gemini-chat-replacing-gems/)).
Upload a `SKILL.md` or a folder with a lowercase hyphenated name at gemini.google.com or in the
Mac app. The announcement does not mention zip files, so upload the folder. Invoke with
`/easy-flowchart`. Personal accounts aged 18 or over come first, Workspace accounts follow.

Whether the Python script runs inside the Gemini app is **unclear**. If it does not, the skill
still works through its checklist, without automatic validation or a preview image. If your
account has no Skills menu, paste `references/prompt-portable.md` at the start of a chat.

## ChatGPT

- Native skill upload: a third-party guide says Business, Enterprise, Healthcare and Edu plans
  have it, under Plugins > Skills > Add > Upload from your computer, and that admins can switch
  it off (**unverified**: OpenAI's help page could not be opened).
- Any plan: create a Project, open Project settings, and paste the prompt part of
  `references/prompt-portable.md` into the instructions.
- Custom Instructions (Settings): 1,500 characters per field, so use `prompts/compact-1500.md`.
- Custom GPTs: the same guide says new GPTs can no longer be created on personal accounts
  (**unverified**). Do not plan around them.

Plain ChatGPT does not run the script. You get one `fprg` block to save as `name.fprg`. With the
code interpreter on, ask "save it as a downloadable .fprg file".

## Other agents through npx skills

```bash
npx skills add ibralyam/easy-flowchart            # this project, into .agents/skills
npx skills add ibralyam/easy-flowchart -g         # for your user
npx skills add ibralyam/easy-flowchart -a cursor  # one specific agent
```

[vercel-labs/skills](https://github.com/vercel-labs/skills) needs Node.js 22.20 or newer. The
`skills/<name>/SKILL.md` layout at the repo root is a common convention, but its README does not
spell out the exact discovery rules. Test once after publishing.

## No skill support at all

Paste `prompts/compact-1500.md` (1,100 characters) or `references/prompt-portable.md` (5,100
characters) at the start of a chat. Quality then depends on the model following the rules, and
nothing validates the result.

## Verify the install

Ask: "Make a Flowgorithm flowchart that sums the numbers from 1 to n." A working setup returns a
`.fprg` file and a PNG. A chatbot without script access returns one `fprg` code block.
