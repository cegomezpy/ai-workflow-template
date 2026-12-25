"""Cases found by using the template in projects that differ from the defaults."""

import json
import re
import subprocess
import sys

import pytest
import yaml
from conftest import REPO


def custom(**answers):
    return {"use_recommended_conventions": False, **answers}


def load(project, path):
    return yaml.safe_load((project / path).read_text("utf-8"))


def check(project, *arguments):
    script = project / ".workflow/check_conventions.py"
    return subprocess.run(
        [sys.executable, str(script), *arguments],
        cwd=project,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def commit_is_accepted(project, message):
    file = project / "message.txt"
    file.write_text(message, "utf-8")
    return check(project, "commit-msg", str(file)).returncode == 0


def rejected_names(project, paths):
    subprocess.run(["git", "init"], cwd=project, check=True, capture_output=True)
    for path in paths:
        file = project / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("", "utf-8")
    subprocess.run(["git", "add", "-A"], cwd=project, check=True, capture_output=True)
    return check(project, "file-names").stdout


# --- ESLint hook ---


def eslint_hook(project):
    repos = load(project, ".pre-commit-config.yaml")["repos"]
    hooks = [hook for repo in repos for hook in repo["hooks"]]
    return next(hook for hook in hooks if hook["id"] == "eslint")


def run_eslint(project, folder, *files):
    script = project / ".workflow/run_eslint.py"
    return subprocess.run(
        [sys.executable, str(script), folder, *files],
        cwd=project,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


@pytest.mark.parametrize("folder", ["frontend", "apps/web", "mi app"])
def test_eslint_hook_matches_the_frontend_folder(render, folder):
    hook = eslint_hook(render(technologies=["react"], frontend_dir=folder))
    assert hook["args"] == [folder]
    assert re.search(hook["files"], f"{folder}/src/user-card.tsx")
    assert not re.search(hook["files"], "other/src/user-card.tsx")


def test_eslint_is_skipped_with_a_message_without_config(render):
    project = render(technologies=["react"], frontend_dir="web")
    (project / "web").mkdir()
    result = run_eslint(project, "web", "web/a.ts")
    assert result.returncode == 0
    assert "no ESLint config" in result.stdout


def test_missing_eslint_is_explained(render):
    project = render(technologies=["react"], frontend_dir="web")
    (project / "web").mkdir()
    (project / "web/eslint.config.mjs").write_text("", "utf-8")
    result = run_eslint(project, "web", "web/a.ts")
    assert result.returncode == 1
    assert "npm ci" in result.stdout
    assert "Traceback" not in result.stderr


def test_eslint_runs_in_the_frontend_folder(render):
    project = render(technologies=["react"], frontend_dir="mi app")
    binary = project / "mi app/node_modules/eslint/bin/eslint.js"
    binary.parent.mkdir(parents=True)
    binary.write_text(
        "console.log(process.cwd(), process.argv.slice(2).join('|')); process.exit(3)",
        "utf-8",
    )
    (project / "mi app/eslint.config.mjs").write_text("", "utf-8")
    result = run_eslint(project, "mi app", "mi app/src/a.ts")
    assert result.returncode == 3
    assert "mi app" in result.stdout and "a.ts" in result.stdout


def test_eslint_script_is_only_for_react(render):
    assert not (render() / ".workflow/run_eslint.py").exists()


@pytest.mark.parametrize("folder", ["frontend/", "./frontend", "apps\\web", "/web", ""])
def test_unusable_folders_are_rejected(render, folder):
    with pytest.raises(ValueError):
        render(technologies=["react"], frontend_dir=folder)


# --- File names fixed by tools ---

REACT_FILES = [
    "main.tsx",
    "index.ts",
    "index.css",
    "vite.config.ts",
    "eslint.config.js",
    "vite-env.d.ts",
    "app/[id].tsx",
    "app/$id.tsx",
    "app/_layout.tsx",
]
PYTHON_FILES = [
    "app/__init__.py",
    "manage.py",
    "conftest.py",
    "setup.py",
    "app/migrations/0001_initial.py",
    "tests/test_user.py",
]
STYLES = ["snake_case", "kebab-case", "PascalCase", "camelCase"]


@pytest.mark.parametrize("style", STYLES)
def test_standard_file_names_pass_in_every_style(render, style):
    project = render(
        technologies=["react", "python", "cpp"],
        **custom(
            file_naming_react=style, file_naming_python=style, file_naming_cpp=style
        ),
    )
    assert rejected_names(project, REACT_FILES + PYTHON_FILES + ["main.cpp"]) == "\n"


def test_wrong_names_are_still_rejected(render):
    project = render(technologies=["react", "python"])
    output = rejected_names(project, ["src/UserCard.tsx", "app/UserService.py"])
    assert "UserCard.tsx" in output and "UserService.py" in output


# --- Commit messages ---


@pytest.mark.parametrize(
    "message",
    ["amend! feat: add login\n\nfeat: add login", 'Reapply "feat: add login"'],
)
def test_more_git_messages_are_accepted(render, message):
    assert commit_is_accepted(render(), message)


def test_formats_can_start_with_a_hash(render):
    project = render(
        **custom(
            commit_style="custom", commit_format="#123 text", commit_regex=r"^#\d+ \S"
        )
    )
    assert commit_is_accepted(project, "# comment\n#\n#123 add login")
    assert not commit_is_accepted(project, "add login")


# --- Custom answers and languages ---


@pytest.mark.parametrize(
    "answers",
    [
        {"commit_style": "custom"},
        {"branch_style": "custom"},
        {"technologies": ["react"], "file_naming_react": "custom"},
        {"technologies": ["python"], "file_naming_python": "custom"},
        {"technologies": ["cpp"], "file_naming_cpp": "custom"},
    ],
)
def test_custom_choices_need_a_description(render, answers):
    with pytest.raises(ValueError):
        render(**custom(**answers))


def test_spanish_specs_keep_the_headings_openspec_needs(render):
    spanish = load(
        render("es", **custom(docs_language="Spanish")), "openspec/config.yaml"
    )
    assert "headings" in spanish["context"] and "SHALL" in spanish["context"]
    assert "SHALL" not in load(render("en"), "openspec/config.yaml")["context"]


# --- Existing projects ---


def test_merge_checks_only_the_branch_on_the_updated_target(render):
    text = (render() / ".claude/commands/git/merge.md").read_text("utf-8")
    assert "--all-files" not in text
    assert "--from-ref <target> --to-ref HEAD" in text
    assert text.index("git pull --rebase") < text.index("git rebase <target>")


def test_skill_keeps_the_commit_message_hook():
    text = (REPO / "skills/init-workflow/SKILL.md").read_text("utf-8")
    assert text.count("default_install_hook_types") >= 2


def test_backslashes_survive_in_json(render):
    regex = r"^\w+\\t: .+$"
    project = render(
        **custom(commit_style="custom", commit_format="x", commit_regex=regex)
    )
    config = (project / ".workflow/conventions.json").read_text("utf-8")
    assert json.loads(config)["commit_pattern"] == regex
