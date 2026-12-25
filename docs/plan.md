# Workflow Template Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A Copier template plus an `/init-workflow` skill that set up "OpenSpec plans, Superpowers executes" in new and existing projects.

**Architecture:** `copier.yml` asks the questions and renders `template/`; per-technology text lives in `includes/`. A dependency-free Python script shipped into each project enforces commit and file-name conventions through pre-commit. The skill renders the same template to a temporary folder and merges it into existing projects.

**Tech Stack:** Copier 9.19+, Jinja2, Python 3.12+, uv, pytest, pre-commit, PowerShell 5.1 (installer).

**Spec:** `docs/design.md`

## Global Constraints

- Works on Windows; every text file is UTF-8 without BOM. Run tools with `uv run` or `uvx`; `pre-commit` is not on PATH.
- Generated files are in English. `README.md` is in Spanish.
- Skill names in generated text are the OpenSpec 2.2.0 ones: `/openspec-explore`, `/openspec-propose`, `/openspec-update-change`, `/openspec-apply-change`, `/openspec-sync-specs`, `/openspec-archive-change`. Never `/opsx:*`.
- Fixed, never a question: OpenSpec plans, Superpowers executes, verification before "done", no push or merge without approval.
- The template never generates application code, Docker or CI, and declares no Copier `_tasks` (they would require `--trust`).
- Everything under `template/` that a tool could read in this repo (`CLAUDE.md`, `.gitignore`, `.claude/*`) carries the `.jinja` suffix.
- Never read or copy `.env` files from other projects.

## Review Focus

1. Target path with spaces and `ñ` (`Mi Diseño App`): generation and hooks work. (Task 4)
2. Free-text answers with quotes, colons and backslashes: generated JSON and YAML still parse. (Task 3)
3. Git-made messages (`Merge branch`, `Revert "..."`, `fixup!`) and `#` comment lines: not rejected. (Task 4)
4. `.env.example`: stays readable and tracked while `.env` is blocked. (Task 3)
5. Django and Python + uv selected together: no duplicated hooks or ignore entries. (Task 4)

## File Structure

```
pyproject.toml  copier.yml  README.md  install.ps1  .gitignore  .gitattributes
includes/claude.md                      body of CLAUDE.md
includes/tech/{django,react,python,cpp,other}.md
template/CLAUDE.md.jinja                includes includes/claude.md
template/.claude/CLAUDE.md.jinja        same body, for projects that keep it there
template/.claude/settings.json.jinja
template/.claude/commands/git/{commit,pull,push,merge}.md.jinja
template/.workflow/check_conventions.py
template/.workflow/conventions.json.jinja
template/openspec/config.yaml.jinja
template/.pre-commit-config.yaml.jinja
template/.gitignore.jinja
template/{{_copier_conf.answers_file}}.jinja
skills/init-workflow/SKILL.md
tests/{conftest,test_questions,test_claude_md,test_config_files,test_conventions,test_git_commands,test_update,test_install}.py
```

---

### Task 1: Questions and rendering harness

**Files:** Create `pyproject.toml`, `.gitignore`, `.gitattributes`, `copier.yml`, `template/{{_copier_conf.answers_file}}.jinja`, `template/CLAUDE.md.jinja`, `template/.claude/CLAUDE.md.jinja`, `includes/claude.md`, `tests/conftest.py`, `tests/test_questions.py`

**Interfaces:**
- Produces: pytest fixture `render(folder_name: str = "demo", **answers) -> Path`. It calls `copier.run_copy(str(REPO), dst, data=answers, defaults=True, vcs_ref="HEAD", quiet=True)` and defaults `project_name` to `"demo"`.
- Produces: the question keys below, used by every later task.

| Key | Values (default first) | Asked when |
|---|---|---|
| `project_name` | str, required | always |
| `project_description` | str, `""` | always |
| `technologies` | multiselect of `django`, `react`, `python`, `cpp`, `other`; default `[]` | always |
| `other_technologies` | str, `""` | `other` selected |
| `backend_dir` | `backend` if `react` selected, else `.` | `django` selected |
| `frontend_dir` | `frontend` if `django` selected, else `.` | `react` selected |
| `architecture` | `simple`, `hexagonal` | always |
| `response_language` | `Spanish`, `English` | always |
| `tdd` | `strict`, `business_logic` | always |
| `code_review` | `before_archive`, `on_request` | always |
| `trivial_fixes_skip_openspec` | `true` | always |
| `commit_policy` | `free_on_change_branch`, `always_ask` | always |
| `base_branch` | str, `main`, non-empty | always |
| `use_precommit` | `true` | always |
| `claude_md_location` | `root`, `dot_claude` | always |
| `use_recommended_conventions` | `true` | always |
| `file_naming_python`, `file_naming_react`, `file_naming_cpp` | `snake_case`, `kebab-case`, `PascalCase`, `camelCase`, `custom`; React defaults to `kebab-case` | not recommended, and technology selected (`django` or `python` for the first) |
| `file_naming_<tech>_regex` | str, `""` | that naming is `custom` |
| `commit_style` | `conventional`, `ticket`, `free`, `custom` | not recommended |
| `commit_format`, `commit_regex` | str, `""` | `commit_style` is `custom` |
| `commit_language`, `code_language`, `docs_language` | `English`, `Spanish` | not recommended |
| `branch_style` | `feat/name`, `feature/name`, `ticket`, `custom` | not recommended |
| `branch_format` | str, `""` | `branch_style` is `custom` |
| `test_naming` | str, `""` (empty means the standard of each technology) | not recommended |
| `other_conventions` | multiline str, `""` | not recommended |

Prompts (`help`) are in Spanish. Regex answers have a validator that rejects patterns `re.compile` would refuse, if Copier's Jinja environment allows it; otherwise the checker in Task 4 reports the bad pattern.

- [ ] **Step 1:** `git init -b main`; create `pyproject.toml` with dev dependencies `pytest`, `copier>=9.19`, `pyyaml`, `pre-commit`; `.gitattributes` with `* text=auto eol=lf` and `*.ps1 text eol=crlf`. Commit with the existing docs, because Copier needs a commit to render `HEAD`.
- [ ] **Step 2: Write the failing tests**

```python
def answers(project):
    return yaml.safe_load((project / ".copier-answers.yml").read_text("utf-8"))

def test_defaults_generate_a_project(render):
    project = render()
    assert (project / "CLAUDE.md").exists()
    assert not (project / ".claude/CLAUDE.md").exists()
    assert answers(project)["base_branch"] == "main"

def test_claude_md_can_live_in_dot_claude(render):
    project = render(claude_md_location="dot_claude")
    assert (project / ".claude/CLAUDE.md").exists()
    assert not (project / "CLAUDE.md").exists()

def test_directories_default_to_the_stack(render):
    both = answers(render(technologies=["django", "react"]))
    assert (both["backend_dir"], both["frontend_dir"]) == ("backend", "frontend")
    assert answers(render("solo", technologies=["react"]))["frontend_dir"] == "."
```

- [ ] **Step 3:** Run `uv run pytest tests/test_questions.py -v`. Expected: FAIL, no `copier.yml`.
- [ ] **Step 4:** Write `copier.yml` with `_subdirectory: template`, `_min_copier_version: "9.19.0"` and conditional `_exclude` entries: `/CLAUDE.md` or `/.claude/CLAUDE.md` by location, and `.pre-commit-config.yaml` plus `.workflow` when `use_precommit` is false. Both CLAUDE.md templates contain only the include of `includes/claude.md`, which for now holds the project name.
- [ ] **Step 5:** Run the tests. Expected: PASS.
- [ ] **Step 6:** Commit `feat: add copier questions and rendering tests`.

### Task 2: CLAUDE.md content

**Files:** Modify `includes/claude.md`; create `includes/tech/*.md`, `tests/test_claude_md.py`

**Interfaces:** Consumes `render` and the question keys. Produces the headings `## Language`, `## Stack`, `## Architecture`, `## Workflow: OpenSpec plans, Superpowers executes`, `## Conventions`, `## Git`, `## Security`; Task 6 merges by these headings.

- [ ] **Step 1: Write the failing tests**

```python
def test_workflow_names_current_skills_only(render):
    text = claude_md(render())
    assert "/openspec-propose" in text and "/opsx:" not in text
    assert "superpowers:test-driven-development" in text
    assert "Do NOT use superpowers `brainstorming`, `writing-plans` or `executing-plans`" in text

def test_review_on_request_drops_the_review_row(render):
    assert "Before archiving" not in claude_md(render(code_review="on_request"))

def test_trivial_fix_rule_is_optional(render):
    assert "Trivial fixes" not in claude_md(render(trivial_fixes_skip_openspec=False))

def test_each_technology_adds_its_test_command(render):
    text = claude_md(render(technologies=["django", "react", "python", "cpp"]))
    for command in ("python -m pytest -q", "npx vitest run", "uv run pytest",
                    "ctest --test-dir build --output-on-failure"):
        assert command in text

def test_other_technology_leaves_a_marked_gap(render):
    text = claude_md(render(technologies=["other"], other_technologies="Go"))
    assert "Go" in text and "TODO(init-workflow)" in text

def test_custom_conventions_are_copied(render):
    text = claude_md(render(use_recommended_conventions=False,
                            technologies=["react"], file_naming_react="PascalCase",
                            other_conventions="Use tabs in SQL files"))
    assert "PascalCase" in text and "Use tabs in SQL files" in text

def test_file_is_short(render):
    assert len(claude_md(render(technologies=["django", "react"])).splitlines()) <= 130
```

`claude_md(project)` is a helper in this file that reads `CLAUDE.md` as UTF-8.

- [ ] **Step 2:** Run them. Expected: FAIL.
- [ ] **Step 3:** Write the workflow section with this copy. The review row, trivial-fix rule and TDD wording depend on the answers (`business_logic` reads "for business logic; other code needs tests, in any order"):

```markdown
## Workflow: OpenSpec plans, Superpowers executes

| Phase | Use |
|---|---|
| Brainstorm, explore | `/openspec-explore` |
| Proposal, specs, design, tasks | `/openspec-propose`, `/openspec-update-change` |
| Implement | `/openspec-apply-change` with `superpowers:test-driven-development` for every task |
| Bugs during implementation | `superpowers:systematic-debugging` |
| Before saying "done" | `superpowers:verification-before-completion` |
| Before archiving | `superpowers:requesting-code-review` |
| Close | `/openspec-archive-change`, only after the user confirms |

- Every feature or behavior change starts as an OpenSpec change. The user reviews it before implementation.
- Do NOT use superpowers `brainstorming`, `writing-plans` or `executing-plans` unless the user asks for them by name.
- Specs and plans live only in `openspec/`, never in `docs/superpowers/`.
- Check off a task only after its verification commands pass. If the code diverges from the specs, update the change.
- Trivial fixes (typos, config tweaks) may skip OpenSpec, but not testing or verification.
```

- [ ] **Step 4:** Write the other sections. Git: branch from `base_branch`, the commit policy, never push or merge without explicit approval, never `--no-verify`. Security: never read or commit `.env` or credentials. Hexagonal: the layers domain, application, infrastructure, presentation and their dependency rule from `<existing project>\.claude\CLAUDE.md`, without its folder tree or domain. Each technology file holds only language conventions and test and lint commands, at most 12 lines, run from `backend_dir` or `frontend_dir`.
- [ ] **Step 5:** Run the tests. Expected: PASS. Commit `feat: generate the workflow instructions`.

### Task 3: OpenSpec config, permissions and gitignore

**Files:** Create `template/openspec/config.yaml.jinja`, `template/.claude/settings.json.jinja`, `template/.gitignore.jinja`, `tests/test_config_files.py`

- [ ] **Step 1: Write the failing tests**

```python
def test_openspec_config_guides_apply_and_archive(render):
    config = openspec_config(render(docs_language="Spanish", use_recommended_conventions=False))
    assert config["schema"] == "spec-driven"
    assert "Spanish" in config["context"]
    assert any("test-driven-development" in g for g in config["operations"]["apply"]["guidance"])
    assert any("requesting-code-review" in g for g in config["operations"]["archive"]["guidance"])

def test_no_archive_review_when_on_request(render):
    assert "archive" not in openspec_config(render(code_review="on_request"))["operations"]

def test_special_characters_keep_files_valid(render):
    text = 'API: "rates" \\ C:\\temp # {x}'
    project = render(project_description=text)
    assert text in openspec_config(project)["context"]
    settings(project)

def test_permissions(render):
    permissions = settings(render())["permissions"]
    assert "Read(./.env)" in permissions["deny"]
    assert "Read(./.env.*)" not in permissions["deny"]
    assert "Bash(git push *)" in permissions["ask"]
    assert "Bash(git merge *)" in permissions["ask"]
    assert "Bash(git commit *)" not in permissions["ask"]
    assert any("--no-verify" in rule for rule in permissions["deny"])

def test_always_ask_covers_commits(render):
    assert "Bash(git commit *)" in settings(render(commit_policy="always_ask"))["permissions"]["ask"]

def test_env_is_ignored_but_the_example_is_not(render):
    project = render()
    git(project, "init")
    assert git(project, "check-ignore", ".env").returncode == 0
    assert git(project, "check-ignore", ".claude/settings.local.json").returncode == 0
    assert git(project, "check-ignore", ".env.example").returncode == 1
```

`openspec_config`, `settings` and `git` are helpers in this file: parsed YAML, parsed JSON, and `subprocess.run` without `check`.

- [ ] **Step 2:** Run them. Expected: FAIL.
- [ ] **Step 3:** Write `config.yaml.jinja`: context with the description, the technologies, the docs language, and "Specs and plans live only in OpenSpec. Superpowers is used only to implement, verify and review."
- [ ] **Step 4:** Write `settings.json.jinja`: `enabledPlugins` with `superpowers@claude-plugins-official: true`; deny reading `.env`, `.env.local`, `.env.development`, `.env.production`, `*service_account*.json`, `*.pem`, `*.key`, at the root and in subfolders. Repeat every Bash git rule for the `PowerShell` tool. Check the rule syntax against the Claude Code permissions documentation before writing it.
- [ ] **Step 5:** Write `.gitignore.jinja`: secrets, `.claude/settings.local.json`, `.claude/worktrees/`, OS files, and one Python, one Node and one C++ block according to the technologies.
- [ ] **Step 6:** Run the tests, then in one rendered project run `openspec init --tools claude --scope project --no-animation .` and `openspec new change demo-change`, and confirm that `openspec instructions apply --change demo-change` or `openspec instructions proposal --change demo-change` prints the project context. Commit `feat: generate openspec config and permissions`.

### Task 4: Convention checks

**Files:** Create `template/.workflow/check_conventions.py`, `template/.workflow/conventions.json.jinja`, `template/.pre-commit-config.yaml.jinja`, `tests/test_conventions.py`

**Interfaces:**
- Produces in `check_conventions.py`, standard library only:
  - `commit_error(message: str, pattern: str) -> str | None`
  - `file_name_error(path: str, patterns: dict[str, str]) -> str | None`, keyed by extension such as `.py`
  - `main(argv: list[str]) -> int`, with subcommands `commit-msg <file>` and `file-names`
- Produces `conventions.json`: `{"commit_pattern": str, "file_name_patterns": {".py": str, ...}}`. An empty pattern means "not checked".

Rules:
- Conventional: `^(feat|fix|refactor|chore|docs|test|perf|ci|build|style|revert|merge)(\([a-z0-9/_-]+\))?!?: [^A-Z\s].*[^.]$`, first line at most 72 characters. Ticket: `^[A-Z][A-Z0-9]+-\d+: \S.*$`.
- First lines starting with `Merge `, `merge: `, `Revert "`, `fixup! ` or `squash! ` always pass. `#` lines and leading blank lines are skipped.
- File names: `snake_case` `[a-z0-9]+(_[a-z0-9]+)*`, `kebab-case` `[a-z0-9]+(-[a-z0-9]+)*`, `PascalCase` `[A-Z][A-Za-z0-9]*`, `camelCase` `[a-z][A-Za-z0-9]*`, matched in full against the name up to its first dot, after stripping surrounding underscores.
- Extensions: Python `.py`; React `.ts .tsx .js .jsx .css`; C++ `.cpp .cc .h .hpp`. `App.tsx` and dotfiles always pass.
- `file-names` checks only files from `git diff --cached --name-only --diff-filter=A -z`, so existing and renamed files are never rejected.

- [ ] **Step 1: Write the failing unit tests**

```python
@pytest.mark.parametrize("message", [
    "feat: add login", "fix(api)!: drop old token", "\n# note\ndocs: explain setup",
    "Merge branch 'main' into feat/x", 'Revert "feat: add login"', "fixup! feat: add login",
])
def test_accepted_commits(message):
    assert commit_error(message, CONVENTIONAL) is None

@pytest.mark.parametrize("message", ["added login", "feat: Add login", "feat: add login.", "feat: " + "a" * 80])
def test_rejected_commits(message):
    assert commit_error(message, CONVENTIONAL)

@pytest.mark.parametrize("path, ok", [
    ("app/user_service.py", True), ("app/__init__.py", True), ("app/0001_initial.py", True),
    ("app/UserService.py", False), ("src/user-card.test.tsx", True), ("src/App.tsx", True),
    ("src/UserCard.tsx", False), ("README.md", True), ("diseño/user-card.tsx", True),
])
def test_file_names(path, ok):
    assert (file_name_error(path, {".py": SNAKE, ".tsx": KEBAB}) is None) is ok

def test_empty_pattern_checks_nothing():
    assert commit_error("whatever", "") is None
```

`CONVENTIONAL`, `SNAKE` and `KEBAB` are read from a rendered `conventions.json`, so the template and the script are tested together. The 72-character limit is part of the conventional pattern (a lookahead).

- [ ] **Step 2: Write the failing generation and end-to-end tests**
  - `test_python_stacks_share_one_ruff_hook`: with `["django", "python"]` the parsed config has exactly one `ruff` hook, and `.gitignore` has `__pycache__/` once.
  - `test_no_precommit`: with `use_precommit=False`, neither `.pre-commit-config.yaml` nor `.workflow` exists.
  - `test_custom_regex_round_trips`: `commit_style="custom", commit_regex=r'^\[\w+\] "x"'` equals `commit_pattern` in the JSON.
  - `test_invalid_custom_regex_is_reported`: a pattern of `(` makes `main` return 1 with a message naming `conventions.json`, not a traceback.
  - `test_hooks_run_in_a_path_with_spaces`: render into `Mi Diseño App`, `git init`, `pre-commit install`; `git commit -m "bad message"` fails, `git commit -m "feat: add project setup"` succeeds, and then adding `BadName.py` in a Python project fails. Mark it `slow`.
- [ ] **Step 3:** Run them. Expected: FAIL.
- [ ] **Step 4:** Implement the script and `conventions.json.jinja` (use `tojson` for every string).
- [ ] **Step 5:** Write `.pre-commit-config.yaml.jinja`: `default_install_hook_types: [pre-commit, commit-msg]`; the general hooks used in an existing project (trailing-whitespace, end-of-file-fixer, check-yaml, check-json, check-merge-conflict, detect-private-key, check-added-large-files); the two local convention hooks (`language: python`, `pass_filenames: false` for `file-names`); `ruff` and `ruff-format` for Django or Python; clang-format for C++; ESLint for React through `npm --prefix <frontend_dir> exec --no -- eslint --config <frontend_dir>/eslint.config.js`, `require_serial: true`. Pin current releases with `pre-commit autoupdate`. Prettier is left out, because new Vite projects do not include it.
- [ ] **Step 6:** Run `uv run pytest -v`. Expected: PASS. If Windows Smart App Control blocks a hook (WinError 4551), report it; do not disable it. Commit `feat: enforce commit and file name conventions`.

### Task 5: Git commands

**Files:** Create `template/.claude/commands/git/{commit,pull,push,merge}.md.jinja`, `tests/test_git_commands.py`

- [ ] **Step 1: Write the failing tests**

```python
def test_commands_are_not_tied_to_one_project(render):
    for name in ("commit", "pull", "push", "merge"):
        text = command(render(f"p-{name}", base_branch="trunk"), name)
        for leftover in ("develop", "docker", "presentation", "sqlite"):
            assert leftover not in text.lower()

def test_base_branch_is_used(render):
    assert "trunk" in command(render(base_branch="trunk"), "merge")

def test_commit_uses_the_chosen_style(render):
    text = command(render(use_recommended_conventions=False, commit_style="ticket"), "commit")
    assert "ABC-123: " in text and "Conventional Commits" not in text
```

- [ ] **Step 2:** Run them. Expected: FAIL.
- [ ] **Step 3:** Adapt the four files in `<existing project>\.claude\commands\git\`: group files by area instead of layer, use `base_branch`, refer to "the test commands in CLAUDE.md", and take commit style and language from the answers. Keep the approval rules: `/git:merge` does not push, never force-push without asking, never `--no-verify`.
- [ ] **Step 4:** Run the tests. Expected: PASS. Commit `feat: add git commands`.

### Task 6: `/init-workflow` skill and installer

**REQUIRED SUB-SKILL for this task:** superpowers:writing-skills

**Files:** Create `skills/init-workflow/SKILL.md`, `install.ps1`, `tests/test_install.py`

**Interfaces:** `install.ps1 [-Source <path or git URL>] [-Destination <dir>]`. Defaults: this repo, and `~/.claude/skills`. It copies `skills/init-workflow` and writes the source to `init-workflow/template-source.txt`, which the skill reads.

- [ ] **Step 1: Write the failing tests:** installing into a `tmp_path` with a space creates `SKILL.md` and a `template-source.txt` containing the source, without BOM; installing twice succeeds; other skills in the destination are untouched.
- [ ] **Step 2:** Run them (FAIL), write `install.ps1`, run them again (PASS).
- [ ] **Step 3:** Write `SKILL.md` (`name: init-workflow`, `disable-model-invocation: true`, since only the user should start it) with these steps:
  1. Check git, `uvx copier --version`, `openspec --version` (2.x) and Superpowers. If anything is missing, say how to install it and stop. If the working tree is dirty, warn and ask.
  2. Infer the answers from manifests, test configuration, `git log -50`, branches and file names. Use existing `.copier-answers.yml` answers first; if the project already has them, suggest `copier update`. Show the inferred answers and ask only about the doubtful ones.
  3. Render to a temporary folder with `uvx copier copy --defaults --data-file`, setting `claude_md_location` to where the file already is.
  4. Show a table of files to create and to change, with contradictions listed. Wait for approval.
  5. Merge following the table in the "Proyecto ya empezado" section of the design, copied into the skill. `CLAUDE.md` is merged by heading; an existing section with the same purpose is edited, not duplicated.
  6. Run `openspec init --tools claude --scope project`, or `openspec update` if `openspec/` exists. First warn that `update` removes the old `/opsx:*` commands, and replace mentions of them in `CLAUDE.md`.
  7. Validate: JSON and YAML parse, `openspec validate --all` gives no new failures, `git diff --stat` matches the approved table. Report it and do not commit.
- [ ] **Step 4:** Try it in fresh sessions on disposable copies:
  - (a) A sample project with its own `CLAUDE.md`, `settings.json` and pre-commit file: every original rule and permission is still there.
  - (b) A copy of an existing project made with `git archive HEAD` (tracked files only) plus `git init`: `.claude/CLAUDE.md` is edited in place, `openspec/specs` and `openspec/changes` have no diff, and it infers `develop`, Conventional Commits, `snake_case` and `kebab-case`. The copy has no history, so give the skill the output of `git log -50` from an existing project.
  - (c) Run it a second time on (a): the diff is empty.
- [ ] **Step 5:** Commit `feat: add init-workflow skill and installer`.

### Task 7: Updates, README and first version

**Files:** Create `README.md`, `tests/test_update.py`

- [ ] **Step 1: Write the test** `test_update_keeps_user_edits`: clone this repo to a temporary folder, commit and tag it `v0.0.1`; render a project from it, `git init`, add `MY OWN RULE` to its `CLAUDE.md` and commit; change `includes/tech/python.md` in the clone and tag `v0.0.2`; `copier.run_update(project, defaults=True, overwrite=True, quiet=True)`; assert that both `MY OWN RULE` and the new text are present and there are no `<<<<<<<` markers.
- [ ] **Step 2:** Run it. If it fails, fix the template, not the test.
- [ ] **Step 3:** Repeat the update by hand on project (a) from Task 6, and record the result in `docs/design.md`, replacing its "Sin comprobar todavía" section.
- [ ] **Step 4:** Write `README.md` in Spanish: requirements, new project (`uvx copier copy <source> <folder>`, then `git init`, `openspec init --tools claude --scope project`, `uvx pre-commit install`), existing project (`install.ps1`, `/init-workflow`), updating, the questions, and how to add a technology. Say that `copier update` needs the template at the recorded path, so a Git remote is better when using several machines.
- [ ] **Step 5:** Follow the README's new-project steps literally in an empty folder and fix whatever does not work.
- [ ] **Step 6:** Run `uv run pytest -v`. Expected: PASS. Commit `docs: explain how to use the template` and tag `v0.1.0`. Do not push.
