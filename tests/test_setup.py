"""The setup that Copier runs after creating a new project."""

import json
import os
import shutil
import subprocess
import sys

import pytest
from conftest import REPO

SCRIPT = REPO / "scripts/setup_project.py"


@pytest.fixture
def tools(tmp_path, monkeypatch):
    """Replace openspec and uvx with commands that record their arguments."""
    folder = tmp_path / "bin"
    folder.mkdir()
    log = tmp_path / "calls.txt"
    fake = folder / "fake.py"
    fake.write_text(
        "import sys, pathlib\n"
        f"with open({str(log)!r}, 'a') as file: print(*sys.argv[1:], file=file)\n"
        "if sys.argv[1] == 'openspec':\n"
        "    pathlib.Path('.claude/skills').mkdir(parents=True, exist_ok=True)\n"
        "    pathlib.Path('.claude/skills/made-by-openspec.md').write_text('x')\n",
        "utf-8",
    )
    for name in ("openspec", "uvx"):
        if os.name == "nt":
            script = folder / f"{name}.cmd"
            script.write_text(f'@"{sys.executable}" "{fake}" {name} %*\n')
        else:
            script = folder / name
            script.write_text(f'#!/bin/sh\n"{sys.executable}" "{fake}" {name} "$@"\n')
            script.chmod(0o755)
    monkeypatch.setenv("PATH", f"{folder}{os.pathsep}{os.environ['PATH']}")
    config = tmp_path / "gitconfig"
    config.write_text("[user]\nname = Test\nemail = test@example.com\n")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))
    return log


def git(folder, *arguments):
    result = subprocess.run(
        ["git", *arguments], cwd=folder, capture_output=True, text=True
    )
    return result.stdout.strip()


def run_copier(*arguments, folder=None):
    subprocess.run([sys.executable, "-m", "copier", *arguments], cwd=folder, check=True)


def create(template_source, destination, **answers):
    # As a separate process: Copier remembers the environment of its import.
    data = destination.with_suffix(".yml")
    data.write_text(json.dumps({"project_name": "demo", **answers}))
    command = ["copy", "--trust", "--defaults", "--data-file", str(data)]
    run_copier(*command, str(template_source), str(destination))
    return destination


def test_one_command_leaves_the_project_ready(tmp_path, template_source, tools):
    project = create(template_source, tmp_path / "my app")
    assert git(project, "branch", "--show-current") == "main"
    assert git(project, "log", "--format=%s") == "chore: set up the workflow"
    assert git(project, "status", "--porcelain") == ""
    assert "made-by-openspec.md" in git(project, "ls-files")
    calls = tools.read_text().splitlines()
    assert calls[0].startswith("openspec init --tools claude --scope project")
    assert calls[1] == "uvx pre-commit install --install-hooks"


def test_setup_follows_the_answers(tmp_path, template_source, tools):
    project = create(
        template_source,
        tmp_path / "demo",
        base_branch="develop",
        use_precommit=False,
        use_recommended_conventions=False,
        commit_language="Spanish",
        commit_style="free",
    )
    assert git(project, "branch", "--show-current") == "develop"
    assert git(project, "log", "--format=%s") == "configurar el flujo de trabajo"
    assert "uvx" not in tools.read_text()


def test_an_existing_repository_is_left_alone(tmp_path, template_source, tools):
    project = tmp_path / "old"
    project.mkdir()
    git(project, "init", "-b", "trunk")
    create(template_source, project)
    assert git(project, "log", "--format=%s") == ""
    assert not tools.exists()


def test_existing_files_are_never_committed(tmp_path, template_source, tools):
    project = tmp_path / "old"
    project.mkdir()
    (project / "secrets.txt").write_text("x")
    create(template_source, project)
    assert not (project / ".git").exists()
    assert not tools.exists()


def run_setup(folder, **environment):
    return subprocess.run(
        [sys.executable, str(SCRIPT), "main", "chore: start", "--pre-commit"],
        cwd=folder,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env={**os.environ, "PYTHONUTF8": "1", **environment},
    )


def test_a_missing_tool_is_explained_and_keeps_the_files(tmp_path, tools):
    folder = tmp_path / "demo"
    folder.mkdir()
    git_folder = os.path.dirname(shutil.which("git"))
    result = run_setup(folder, PATH=git_folder)
    # Copier deletes the new project when a task fails.
    assert result.returncode == 0
    assert "npm install -g @fission-ai/openspec" in result.stdout
    assert "git init -b main" in result.stdout
    assert not (folder / ".git").exists()


def test_a_failed_step_lists_what_is_left(tmp_path, tools):
    folder = tmp_path / "demo"
    folder.mkdir()
    empty = tmp_path / "empty"
    empty.write_text("[user]\nuseConfigOnly = true\n")
    result = run_setup(folder, GIT_CONFIG_GLOBAL=str(empty), GIT_CONFIG_NOSYSTEM="1")
    assert result.returncode == 0
    assert 'git commit -m "chore: start"' in result.stdout
    assert "uvx pre-commit install" in result.stdout
    assert "Listo" not in result.stdout


def test_updates_do_not_repeat_the_setup(tmp_path, template_source, tools):
    template = tmp_path / "template"
    shutil.copytree(template_source, template)
    for tag in ("v0.0.1", "v0.0.2"):
        (template / "includes/tech/python.md").open("a").write(f"- {tag}\n")
        git(template, "init", "-b", "main")
        git(template, "add", "-A")
        git(template, "commit", "-m", tag)
        git(template, "tag", tag)
        if tag == "v0.0.1":
            project = create(template, tmp_path / "demo", technologies=["python"])
            tools.unlink()
    run_copier("update", "--trust", "--defaults", folder=project)
    assert "- v0.0.2" in (project / "CLAUDE.md").read_text("utf-8")
    assert not tools.exists()
    assert git(project, "rev-list", "--count", "HEAD") == "1"


def test_the_skill_renders_without_running_the_setup():
    text = (REPO / "skills/init-workflow/SKILL.md").read_text("utf-8")
    assert "copier copy --skip-tasks" in text
