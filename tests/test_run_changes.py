"""The script behind /run-changes, with fake claude and openspec commands."""

import json
import os
import subprocess
import sys

import pytest

FAKE_OPENSPEC = """
import json, pathlib, sys
root = pathlib.Path("openspec/changes")
if sys.argv[1] == "list":
    changes = []
    for folder in sorted(root.iterdir()):
        tasks = (folder / "tasks.md").read_text()
        changes.append({"name": folder.name, "completedTasks": tasks.count("[x]"),
                        "totalTasks": tasks.count("- [")})
    print(json.dumps({"changes": changes}))
elif (root / sys.argv[2] / "invalid").exists():
    print("spec is broken"); sys.exit(1)
"""

# Behaves as told by behaviour.json: {change: action}.
FAKE_CLAUDE = """
import json, os, pathlib, re, subprocess, sys
if "--version" in sys.argv: sys.exit()
prompt = sys.stdin.read()
change = re.search(r"OpenSpec change `(.+?)`", prompt).group(1)
here = pathlib.Path(__file__).parent
with open(here / "calls.jsonl", "a") as file:
    print(json.dumps({"change": change, "args": sys.argv[1:], "prompt": prompt}), file=file)
action = json.loads((here / "behaviour.json").read_text()).get(change, "finish")
if action == "crash":
    print("not json"); sys.exit(1)
if action == "limit":
    print(json.dumps({"is_error": True, "result": "usage limit reached", "session_id": "s"}))
    sys.exit(1)
tasks = pathlib.Path("openspec/changes", change, "tasks.md")
text = tasks.read_text()
tasks.write_text(text.replace("[ ]", "[x]", 1 if action == "partial" else -1))
pathlib.Path(change + ".txt").write_text("built")
if action == "switch":
    subprocess.run(["git", "switch", "-q", "-c", "elsewhere"])
if action != "dirty":
    subprocess.run(["git", "add", "-A"])
    subprocess.run(["git", "commit", "-q", "-m", "feat: " + change])
print(json.dumps({"is_error": False, "result": "Built " + change + " \\u2713", "session_id": "id-" + change,
                  "permission_denials": [{"tool_name": "Bash", "tool_input": {"command": "git push"}}]}))
"""


def git(folder, *arguments):
    result = subprocess.run(
        ["git", *arguments], cwd=folder, capture_output=True, text=True, check=True
    )
    return result.stdout.strip()


@pytest.fixture
def project(render, tmp_path, monkeypatch):
    tools = tmp_path / "bin"
    tools.mkdir()
    for name, code in (("openspec", FAKE_OPENSPEC), ("claude", FAKE_CLAUDE)):
        (tools / f"{name}.py").write_text(code, "utf-8")
        if os.name == "nt":
            (tools / f"{name}.cmd").write_text(
                f'@"{sys.executable}" "{tools / name}.py" %*\n'
            )
        else:
            (tools / name).write_text(
                f'#!/bin/sh\nexec "{sys.executable}" "{tools / name}.py" "$@"\n'
            )
            (tools / name).chmod(0o755)
    (tools / "behaviour.json").write_text("{}")
    monkeypatch.setenv("PATH", f"{tools}{os.pathsep}{os.environ['PATH']}")
    config = tmp_path / "gitconfig"
    config.write_text("[user]\nname = Test\nemail = test@example.com\n")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))

    project = render()
    for change in ("add-a", "add-b", "add-c"):
        folder = project / "openspec/changes" / change
        folder.mkdir(parents=True)
        (folder / "tasks.md").write_text("- [ ] 1.1 one\n- [ ] 1.2 two\n")
    git(project, "init", "-b", "main")
    git(project, "add", "-A")
    git(project, "commit", "-m", "docs: propose changes")
    return project


ALL = ("add-a=feat/add-a", "add-b=feat/add-b", "add-c=feat/add-c")


def run(project, *arguments):
    return subprocess.run(
        [
            sys.executable,
            str(project / ".workflow/run_changes.py"),
            "--model",
            "sonnet",
            *arguments,
        ],
        cwd=project,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def behave(tmp_path, **actions):
    actions = {name.replace("_", "-"): action for name, action in actions.items()}
    (tmp_path / "bin/behaviour.json").write_text(json.dumps(actions))


def calls(tmp_path):
    file = tmp_path / "bin/calls.jsonl"
    lines = file.read_text().splitlines() if file.exists() else []
    return [json.loads(line) for line in lines]


def report(project):
    (file,) = project.glob(".workflow/runs/*/report.md")
    return file.read_text("utf-8")


def test_each_change_gets_its_own_session_on_a_chained_branch(project, tmp_path):
    result = run(project, *ALL)
    assert result.returncode == 0, result.stdout + result.stderr
    assert [call["change"] for call in calls(tmp_path)] == ["add-a", "add-b", "add-c"]
    history = git(project, "log", "--reverse", "--format=%s", "feat/add-c").splitlines()
    assert history[1:] == ["feat: add-a", "feat: add-b", "feat: add-c"]
    assert git(project, "rev-parse", "feat/add-c~1") == git(
        project, "rev-parse", "feat/add-b"
    )
    assert git(project, "rev-list", "--count", "main") == "1"


def test_sessions_use_the_model_and_cannot_ask(project, tmp_path):
    run(project, ALL[0])
    arguments = " ".join(calls(tmp_path)[0]["args"])
    assert "--model sonnet" in arguments
    assert "--permission-mode auto" in arguments
    assert "--permission-prompts none" in arguments
    assert "bypass" not in arguments and "dangerously" not in arguments


def test_the_prompt_follows_the_workflow(project, tmp_path):
    run(project, ALL[0])
    prompt = calls(tmp_path)[0]["prompt"]
    for text in (
        "openspec-apply-change",
        "superpowers:test-driven-development",
        "superpowers:verification-before-completion",
        "superpowers:requesting-code-review",
        "subagent",
        "feat/add-a",
        "archive",
    ):
        assert text in prompt


def test_the_report_has_what_the_audit_needs(project):
    run(project, *ALL)
    text = report(project)
    assert "Built add-a ✓" in text
    assert "git diff main...feat/add-a" in text
    assert "git diff feat/add-a...feat/add-b" in text
    assert "claude --resume id-add-a" in text
    assert "git push" in text
    assert git(project, "status", "--porcelain") == ""


@pytest.mark.parametrize(
    ("action", "reason"),
    [
        ("partial", "1 of 2 tasks"),
        ("dirty", "uncommitted"),
        ("switch", "elsewhere"),
        ("limit", "usage limit reached"),
        ("crash", "session failed"),
    ],
)
def test_the_chain_stops_at_the_first_unfinished_change(
    project, tmp_path, action, reason
):
    behave(tmp_path, add_b=action)
    result = run(project, *ALL)
    assert result.returncode == 1
    assert [call["change"] for call in calls(tmp_path)] == ["add-a", "add-b"]
    text = report(project)
    assert reason in text
    assert "add-c" in text and "not started" in text


def test_a_stopped_chain_can_continue(project, tmp_path):
    behave(tmp_path, add_b="partial")
    run(project, *ALL)
    behave(tmp_path)
    result = run(project, *ALL[1:])
    assert result.returncode == 0, result.stdout + result.stderr
    assert git(project, "rev-list", "--count", "feat/add-c") == "5"


def assert_refused(result, tmp_path, reason):
    assert result.returncode == 2
    assert reason in result.stdout
    assert calls(tmp_path) == []


def test_uncommitted_work_is_refused(project, tmp_path):
    (project / "mine.txt").write_text("x")
    assert_refused(run(project, *ALL), tmp_path, "uncommitted")


def test_unknown_changes_are_refused_before_starting(project, tmp_path):
    assert_refused(run(project, ALL[0], "nope=feat/nope"), tmp_path, "nope")


def test_invalid_changes_are_refused_before_starting(project, tmp_path):
    (project / "openspec/changes/add-b/invalid").write_text("x")
    git(project, "add", "-A")
    git(project, "commit", "-m", "docs: break it")
    assert_refused(run(project, *ALL), tmp_path, "spec is broken")


def test_changes_without_tasks_are_refused(project, tmp_path):
    (project / "openspec/changes/add-b/tasks.md").write_text("later")
    git(project, "commit", "-am", "docs: empty")
    assert_refused(run(project, *ALL), tmp_path, "no tasks")


def test_an_unrelated_branch_with_the_same_name_is_refused(project, tmp_path):
    git(project, "branch", "feat/add-b")
    result = run(project, *ALL)
    assert result.returncode == 1
    assert "does not contain" in report(project)
    assert [call["change"] for call in calls(tmp_path)] == ["add-a"]


# --- Where the skill is available ---

SKILL = ".claude/skills/run-changes/SKILL.md"


def test_the_skill_is_started_only_by_the_user(render):
    text = (render() / SKILL).read_text("utf-8")
    assert "disable-model-invocation: true" in text
    assert "/run-changes" in (render("b") / "CLAUDE.md").read_text("utf-8")


def test_it_works_without_pre_commit(render):
    folder = render(use_precommit=False)
    assert (folder / ".workflow/run_changes.py").exists()
    assert not (folder / ".workflow/check_conventions.py").exists()
    assert not (folder / ".workflow/conventions.json").exists()


def test_it_is_left_out_when_every_commit_needs_approval(render):
    folder = render(commit_policy="always_ask")
    assert not (folder / ".claude/skills").exists()
    assert not (folder / ".workflow/run_changes.py").exists()
    assert "/run-changes" not in (folder / "CLAUDE.md").read_text("utf-8")
    assert (folder / ".workflow/check_conventions.py").exists()
