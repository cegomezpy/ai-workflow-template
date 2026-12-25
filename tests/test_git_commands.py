def command(project, name):
    path = project / f".claude/commands/git/{name}.md"
    return path.read_text("utf-8")


def test_commands_are_not_tied_to_one_project(render):
    project = render(base_branch="trunk")
    for name in ("commit", "pull", "push", "merge"):
        text = command(project, name).lower()
        for leftover in ("develop", "docker", "presentation", "sqlite"):
            assert leftover not in text


def test_base_branch_is_used(render):
    assert "trunk" in command(render(base_branch="trunk"), "merge")


def test_commit_uses_the_chosen_style(render):
    project = render(use_recommended_conventions=False, commit_style="ticket")
    text = command(project, "commit")
    assert "ABC-123: " in text and "Conventional Commits" not in text


def test_commit_uses_the_chosen_language(render):
    project = render(use_recommended_conventions=False, commit_language="Spanish")
    assert "in Spanish" in command(project, "commit")


def test_precommit_is_mentioned_only_when_used(render):
    project = render(use_precommit=False)
    for name in ("commit", "merge"):
        assert "pre-commit" not in command(project, name)
