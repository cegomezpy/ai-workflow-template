# Workflow template: OpenSpec plans, Superpowers builds

[Leer en español](README.es.md)

Sets up a new or existing project to work with Claude Code like this:

| Phase | What you use |
|---|---|
| Explore an idea | `/openspec-explore` |
| Proposal, specs, design and tasks | `/openspec-propose` |
| Implement | `/openspec-apply-change` + Superpowers TDD |
| Implement several changes unattended | `/run-changes` |
| Verify and review | Superpowers |
| Close | `/openspec-archive-change` |

It only sets up the workflow. It does not create code, Docker files or CI.

## Requirements

- [uv](https://docs.astral.sh/uv/), git and Node.js
- OpenSpec 2.x: `npm install -g @fission-ai/openspec`
- Superpowers in Claude Code: `/plugin install superpowers@claude-plugins-official`

## New project

```
uvx copier copy --trust gh:cegomezpy/ai-workflow-template my-project
```

Answer the questions and open Claude Code in `my-project`. The command already creates the repository with the branch you choose (`main` by default), installs the OpenSpec skills, makes the first commit and installs the pre-commit hooks. The first run takes a few minutes because it downloads the hooks.

`--trust` lets the template run those steps, which are in `scripts/setup_project.py`. If one fails, it tells you which commands are left to run. If the folder already had files or is inside a repository, it only creates the template's files and does not touch git.

## Existing project

Install the skill once per machine (Windows):

```
git clone https://github.com/cegomezpy/ai-workflow-template.git
cd ai-workflow-template
powershell -ExecutionPolicy Bypass -File install.ps1
```

Then open Claude Code in your project and run:

```
/init-workflow
```

Claude works out the answers from your code and git history, shows you what will change and waits for your approval. It keeps your rules, permissions and specs, and makes no commits.

## Run all pending changes

When you have several changes planned and committed:

```
/run-changes sonnet
```

1. Claude shows you the order, branches and tasks, and waits for your approval.
2. It implements each change in a new session with the model you choose, following `CLAUDE.md`: TDD, verification and review. Each branch starts from the previous one.
3. If a change cannot be finished, the chain stops there. This is checked in the repository: all tasks complete, everything committed and valid specs.
4. At the end it guides you through the audit, change by change. Nothing is archived, pushed or merged without your approval.

Reports are saved in `.workflow/runs/`, outside git. Do not edit the folder while it runs.

The sessions use Claude Code's `auto` mode: they edit, run commands and commit without asking, and anything that would need your permission is denied. The blocks reduce the risk but do not cover every variant of a command. That is why the skill is left out if you choose to approve every commit.

## What you can choose

- **Project:** technologies (Django/DRF, React + TypeScript, Python + uv, C++/CMake, other) and architecture.
- **Workflow:** response language, TDD, code review, trivial fixes, commits, base branch and pre-commit.
- **Conventions:** file names per technology, commit format and language, branches, language of code and specs, test names and free text.

With pre-commit, badly formatted commit messages and badly named new files are rejected. Names that tools require, such as `vite.config.ts` or `__init__.py`, are always accepted. In React projects your own ESLint also runs; without a configuration, it is skipped. The rules are in `.workflow/conventions.json`. The other conventions are instructions for Claude.

## Bring template improvements to a project

With everything saved in git, inside the project:

```
uvx copier update --trust --defaults
```

It keeps your changes. Anything that clashes is marked as a git conflict. Copier looks for the template at the address saved in `.copier-answers.yml`.

`copier update` takes the latest version tag. To publish an improvement, commit, create a tag and push both, for example `git tag v0.2.0` and `git push origin main v0.2.0`.

## Add a technology

1. Add it to `technologies` in `copier.yml`.
2. Create `includes/tech/<name>.md` with its conventions and its test and lint commands.
3. Add its name to `template/openspec/config.yaml.jinja` and, if needed, its entries to `.gitignore.jinja`, `.pre-commit-config.yaml.jinja` and `.workflow/conventions.json.jinja`.
4. Add its test command to `tests/test_claude_md.py` and run `uv run pytest`.

## Development

`uv run pytest` runs everything. `uv run pytest -m "not slow"` skips the test that installs the hooks. The design is in `docs/design.md`.

To try changes without publishing them, use the absolute path of your copy instead of `gh:cegomezpy/ai-workflow-template`, or `install.ps1 -Source .` for the skill.

## License

[MIT](LICENSE)
