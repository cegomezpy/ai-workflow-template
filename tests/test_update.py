import shutil
import subprocess

import copier
import pytest


def git(folder, *arguments):
    identity = ["-c", "user.name=Test", "-c", "user.email=test@example.com"]
    subprocess.run(
        ["git", *identity, *arguments], cwd=folder, check=True, capture_output=True
    )


def commit_all(folder, message):
    git(folder, "add", "-A")
    git(folder, "commit", "-m", message)


@pytest.fixture
def versioned_template(tmp_path, template_source):
    template = tmp_path / "template"
    shutil.copytree(template_source, template)
    git(template, "init", "-b", "main")
    commit_all(template, "feat: first version")
    git(template, "tag", "v0.0.1")
    return template


@pytest.fixture
def project(tmp_path, versioned_template):
    folder = tmp_path / "project"
    copier.run_copy(
        str(versioned_template),
        folder,
        data={"project_name": "demo", "technologies": ["python"]},
        defaults=True,
        quiet=True,
        skip_tasks=True,
    )
    git(folder, "init", "-b", "main")
    append(folder / "CLAUDE.md", "MY OWN RULE")
    commit_all(folder, "chore: start")
    return folder


def append(path, line):
    with path.open("a", encoding="utf-8", newline="\n") as file:
        file.write(f"{line}\n")


def release_new_rule(template):
    append(template / "includes/tech/python.md", "- NEW TEMPLATE RULE")
    commit_all(template, "feat: add a rule")
    git(template, "tag", "v0.0.2")


def assert_updates_cleanly(project):
    copier.run_update(project, defaults=True, overwrite=True, quiet=True, unsafe=True)
    updated = (project / "CLAUDE.md").read_text("utf-8")
    assert "MY OWN RULE" in updated and "NEW TEMPLATE RULE" in updated
    assert "<<<<<<<" not in updated


def test_update_keeps_user_edits(project, versioned_template):
    release_new_rule(versioned_template)
    assert_updates_cleanly(project)


def test_update_works_in_a_windows_clone(tmp_path, project, versioned_template):
    clone = tmp_path / "clone"
    git(tmp_path, "clone", "-c", "core.autocrlf=true", str(project), str(clone))
    release_new_rule(versioned_template)
    assert_updates_cleanly(clone)
