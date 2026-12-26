import importlib.util
import json
import os
import subprocess

import pytest
import yaml
from conftest import REPO

SCRIPT = REPO / "template/.workflow/check_conventions.py"


@pytest.fixture(scope="module")
def checker():
    spec = importlib.util.spec_from_file_location("check_conventions", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def conventions(project):
    return json.loads((project / ".workflow/conventions.json").read_text("utf-8"))


def hook_ids(project):
    config = yaml.safe_load((project / ".pre-commit-config.yaml").read_text("utf-8"))
    return [hook["id"] for repo in config["repos"] for hook in repo["hooks"]]


@pytest.mark.parametrize(
    "message",
    [
        "feat: add login",
        "fix(api)!: drop old token",
        "\n# note\ndocs: explain setup",
        "feat: support C# clients\n\nBody ends with a period.",
        "Merge branch 'main' into feat/x",
        "merge: feat/x into main",
        'Revert "feat: add login"',
        "fixup! feat: add login",
    ],
)
def test_accepted_commits(render, checker, message):
    pattern = conventions(render())["commit_pattern"]
    assert checker.commit_error(message, pattern) is None


@pytest.mark.parametrize(
    "message",
    ["added login", "feat: Add login", "feat: add login.", "feat: " + "a" * 80, ""],
)
def test_rejected_commits(render, checker, message):
    pattern = conventions(render())["commit_pattern"]
    assert checker.commit_error(message, pattern)


def test_ticket_commits(render, checker):
    project = render(use_recommended_conventions=False, commit_style="ticket")
    pattern = conventions(project)["commit_pattern"]
    assert checker.commit_error("ABC-123: Add login.", pattern) is None
    assert checker.commit_error("feat: add login", pattern)


@pytest.mark.parametrize(
    "path, accepted",
    [
        ("app/user_service.py", True),
        ("app/__init__.py", True),
        ("app/0001_initial.py", True),
        ("app/UserService.py", False),
        ("src/user-card.test.tsx", True),
        ("src/App.tsx", True),
        ("src/.eslintrc.js", True),
        ("src/UserCard.tsx", False),
        ("README.md", True),
        ("diseño/user-card.tsx", True),
    ],
)
def test_file_names(render, checker, path, accepted):
    patterns = conventions(render(technologies=["django", "react"]))
    error = checker.file_name_error(path, patterns["file_name_patterns"])
    assert (error is None) is accepted


@pytest.mark.parametrize(
    "style, accepted, rejected",
    [
        ("PascalCase", "UserCard.tsx", "user-card.tsx"),
        ("camelCase", "userCard.tsx", "UserCard.tsx"),
        ("snake_case", "user_card.tsx", "user-card.tsx"),
    ],
)
def test_chosen_file_naming(render, checker, style, accepted, rejected):
    project = render(
        technologies=["react"],
        use_recommended_conventions=False,
        file_naming_react=style,
    )
    patterns = conventions(project)["file_name_patterns"]
    assert checker.file_name_error(accepted, patterns) is None
    assert checker.file_name_error(rejected, patterns)


def test_only_chosen_technologies_are_checked(render):
    patterns = conventions(render(technologies=["cpp"]))["file_name_patterns"]
    assert set(patterns) == {".cpp", ".cc", ".h", ".hpp"}


def test_empty_pattern_checks_nothing(render, checker):
    project = render(use_recommended_conventions=False, commit_style="free")
    pattern = conventions(project)["commit_pattern"]
    assert pattern == ""
    assert checker.commit_error("whatever", pattern) is None
    assert checker.file_name_error("x/Any Name.py", {".py": ""}) is None


def test_custom_regex_round_trips(render):
    regex = r'^\[\w+\] "x"'
    project = render(
        use_recommended_conventions=False,
        commit_style="custom",
        commit_format="x",
        commit_regex=regex,
    )
    assert conventions(project)["commit_pattern"] == regex


def test_invalid_custom_regex_is_reported(render, tmp_path):
    project = render(
        use_recommended_conventions=False,
        commit_style="custom",
        commit_format="x",
        commit_regex="(",
    )
    message = tmp_path / "message.txt"
    message.write_text("anything", "utf-8")
    script = project / ".workflow/check_conventions.py"
    result = subprocess.run(
        ["python", str(script), "commit-msg", str(message)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1
    assert "conventions.json" in result.stdout
    assert "Traceback" not in result.stderr


def test_python_stacks_share_one_ruff_hook(render):
    project = render(technologies=["django", "python"])
    assert hook_ids(project).count("ruff-check") == 1
    ignored = (project / ".gitignore").read_text("utf-8").splitlines()
    assert ignored.count("__pycache__/") == 1


def test_react_only_adds_eslint(render):
    ids = hook_ids(render(technologies=["react"]))
    assert "eslint" in ids and "ruff-check" not in ids and "clang-format" not in ids


def test_no_precommit(render):
    project = render(use_precommit=False)
    assert not (project / ".pre-commit-config.yaml").exists()
    assert not (project / ".workflow/check_conventions.py").exists()


@pytest.mark.slow
def test_hooks_run_in_a_path_with_spaces(render):
    project = render("Mi Diseño App", technologies=["django", "react", "python", "cpp"])
    environment = {**os.environ, "PYTHONUTF8": "1"}

    def run(*command):
        return subprocess.run(
            command,
            cwd=project,
            env=environment,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )

    run("git", "init", "-b", "main")
    run("git", "config", "user.name", "Test")
    run("git", "config", "user.email", "test@example.com")
    installed = run("pre-commit", "install")
    assert installed.returncode == 0, installed.stdout + installed.stderr
    run("git", "add", "-A")

    bad = run("git", "commit", "-m", "bad message")
    assert bad.returncode != 0
    assert "bad message" in bad.stdout + bad.stderr

    good = run("git", "commit", "-m", "feat: add project setup")
    assert good.returncode == 0, good.stdout + good.stderr

    (project / "BadName.py").write_text('"""Module."""\n', "utf-8")
    run("git", "add", "-A")
    named = run("git", "commit", "-m", "feat: add module")
    assert named.returncode != 0
    assert "BadName.py" in named.stdout + named.stderr
