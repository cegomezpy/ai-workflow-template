import json
import subprocess

import yaml


def openspec_config(project):
    return yaml.safe_load((project / "openspec/config.yaml").read_text("utf-8"))


def settings(project):
    return json.loads((project / ".claude/settings.json").read_text("utf-8"))


def git(project, *arguments):
    return subprocess.run(["git", *arguments], cwd=project, capture_output=True)


def test_openspec_config_guides_apply_and_archive(render):
    config = openspec_config(
        render(docs_language="Spanish", use_recommended_conventions=False)
    )
    assert config["schema"] == "spec-driven"
    assert "Spanish" in config["context"]
    operations = config["operations"]
    assert any("test-driven-development" in g for g in operations["apply"]["guidance"])
    assert any("requesting-code-review" in g for g in operations["archive"]["guidance"])


def test_no_archive_review_when_on_request(render):
    config = openspec_config(render(code_review="on_request"))
    assert "archive" not in config["operations"]


def test_special_characters_keep_files_valid(render):
    text = r'API: "rates" \ C:\temp # {x}'
    project = render(project_description=text)
    assert text in openspec_config(project)["context"]
    settings(project)


def test_superpowers_is_enabled(render):
    plugins = settings(render())["enabledPlugins"]
    assert plugins == {"superpowers@claude-plugins-official": True}


def test_permissions(render):
    permissions = settings(render())["permissions"]
    assert "Read(./.env)" in permissions["deny"]
    assert "Read(./.env.*)" not in permissions["deny"]
    assert "Bash(git push *)" in permissions["ask"]
    assert "Bash(git merge *)" in permissions["ask"]
    assert "Bash(git commit *)" not in permissions["ask"]
    assert any("--no-verify" in rule for rule in permissions["deny"])


def test_git_rules_cover_powershell_too(render):
    permissions = settings(render(commit_policy="always_ask"))["permissions"]
    for rules in (permissions["ask"], permissions["deny"]):
        bash = {r.removeprefix("Bash") for r in rules if r.startswith("Bash")}
        powershell = {
            r.removeprefix("PowerShell") for r in rules if r.startswith("PowerShell")
        }
        assert bash and bash == powershell


def test_always_ask_covers_commits(render):
    permissions = settings(render(commit_policy="always_ask"))["permissions"]
    assert "Bash(git commit *)" in permissions["ask"]


def test_env_is_ignored_but_the_example_is_not(render):
    project = render()
    git(project, "init")
    assert git(project, "check-ignore", ".env").returncode == 0
    assert git(project, "check-ignore", ".claude/settings.local.json").returncode == 0
    assert git(project, "check-ignore", ".env.example").returncode == 1
