import yaml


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
