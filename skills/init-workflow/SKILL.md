---
name: init-workflow
description: Use when the user wants to set up the OpenSpec + Superpowers workflow in the current project, new or already started.
disable-model-invocation: true
---

# Init workflow

Set up "OpenSpec plans, Superpowers executes" in the current project by rendering a Copier template to a temporary folder and merging it. The user's existing rules, permissions and specs always survive.

Speak the user's language. Do the steps in order.

## 1. Check the tools

- `git --version`, `uvx copier --version`, and `openspec --version` (2.0 or later).
- Superpowers is enabled: its skills are in your skill list.
- The template source is the single line in `template-source.txt`, next to this file.

If anything is missing, say how to install it and stop. If the project is not a git repository, offer `git init`. If `git status --short` is not empty, warn that the changes will mix, and ask whether to continue.

If `.copier-answers.yml` exists, the project was already set up. Say that `uvx copier update --trust --defaults` brings template improvements, and continue only if the user wants to merge again. Use its answers in step 2.

## 2. Work out the answers

Read `copier.yml` in the template source for every question, its values and its defaults. For a git URL, clone it to a temporary folder first. Infer each answer:

| Answer | Look at |
|---|---|
| technologies, `backend_dir`, `frontend_dir` | `manage.py`, `package.json`, `pyproject.toml`, `uv.lock`, `CMakeLists.txt` |
| `project_description` | README, the first lines of CLAUDE.md |
| `base_branch` | the branch that feature branches merge into: `git branch -a`, `git log --merges -20` |
| commit style and language | `git log -50 --format=%s` |
| branch style | `git branch -a` |
| file naming, per technology | the names of existing files; follow the clear majority |
| workflow, architecture and languages | the existing CLAUDE.md |
| `use_precommit` | true if `.pre-commit-config.yaml` exists |
| `claude_md_location` | where CLAUDE.md is now; `root` if there is none |

Copier skips a convention question, and ignores its value, unless `use_recommended_conventions` is false. Set it to false as soon as one convention differs from the default.

Show the answers in one table, each with its evidence. Ask only about those with no evidence or with conflicting evidence, in a single round.

## 3. Render to a temporary folder

Write the answers as YAML to a temporary file, outside the project, and run:

```
uvx copier copy --skip-tasks --defaults --data-file <answers.yml> <source> <temporary folder>
```

## 4. Show the plan and wait

Compare the rendered files with the project and show a table: file, "create" or "change", and what changes. Below it, list each contradiction between the user's rules and the template, with your suggestion. Existing rules win unless the user says otherwise.

Include in the table what step 6 writes or deletes: the skills in `.claude/skills/`, a copy of them in `.agents/skills/`, and the old `/opsx:*` commands.

End your turn here. Write to the project only after the user approves this table.

## 5. Merge

| File | If it already exists |
|---|---|
| `CLAUDE.md` | Edit it where it is. For each rendered section, find the existing section with the same purpose, whatever its heading: complete it, or add the section if there is none. Keep every other rule as written |
| `openspec/config.yaml` | Add only the missing keys and guidance lines. A file with only comments counts as empty |
| `openspec/specs`, `openspec/changes` | Leave untouched |
| `.claude/settings.json` | Union of the lists and keys; nothing is removed |
| `.gitignore` | Append only the missing lines |
| `.pre-commit-config.yaml` | Make `default_install_hook_types` contain `pre-commit` and `commit-msg`; without it, commit messages are never checked. Add only the missing hooks. Keep existing versions and arguments. Skip a hook that duplicates an existing one under another id, such as `ruff` and `ruff-check` |
| `.claude/commands/git/*` | Keep the user's; add only the missing commands |
| `.claude/skills/run-changes` | Copy as rendered; leave the other skills alone |
| `.workflow/*`, `.copier-answers.yml` | Copy as rendered |

Files that do not exist are copied as rendered. Drop from `CLAUDE.md` the technology lines that the project's own instructions already cover. Fill in each `TODO(init-workflow)` with what you found in the project. Existing source files are never renamed.

Claude Code asks the user before writing to `.claude/` and `.pre-commit-config.yaml`, even after the table is approved; tell them to expect it. If a write is denied, leave that file out and list it as pending in the report.

## 6. Install the OpenSpec skills

- No `openspec` skills in `.claude/skills/`: `openspec init --tools claude --scope project --no-animation`.
- Otherwise: `openspec update`. It deletes the old `/opsx:*` commands.

Then replace mentions of `/opsx:*` in CLAUDE.md: `propose`, `explore`, `sync` and `archive` become `/openspec-propose`, `/openspec-explore`, `/openspec-sync-specs` and `/openspec-archive-change`; `apply` becomes `/openspec-apply-change` and `update` becomes `/openspec-update-change`.

## 7. Verify and report

- `.claude/settings.json` and `.workflow/conventions.json` parse as JSON; `openspec/config.yaml` and `.pre-commit-config.yaml` parse as YAML.
- With pre-commit, `default_install_hook_types` in the merged file lists both `pre-commit` and `commit-msg`.
- `openspec validate --all` reports no failures that were not there before.
- `git diff` removes no rule, permission or ignore entry of the user's, and `git status --short` matches the approved table.

Report what changed, what you left alone and why. With pre-commit, tell the user to run `uvx pre-commit install`. If `git config core.hooksPath` is set (Husky, for example), that command refuses: say so and let the user choose which tool runs the hooks. Do not commit.
