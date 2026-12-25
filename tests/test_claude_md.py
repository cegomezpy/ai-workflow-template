def claude_md(project):
    return (project / "CLAUDE.md").read_text("utf-8")


def test_workflow_names_current_skills_only(render):
    text = claude_md(render())
    assert "/openspec-propose" in text and "/opsx:" not in text
    assert "superpowers:test-driven-development" in text
    assert (
        "Do NOT use superpowers `brainstorming`, `writing-plans` or `executing-plans`"
        in text
    )


def test_review_on_request_drops_the_review_row(render):
    assert "Before archiving" in claude_md(render("always"))
    assert "Before archiving" not in claude_md(render(code_review="on_request"))


def test_trivial_fix_rule_is_optional(render):
    assert "Trivial fixes" in claude_md(render("allowed"))
    assert "Trivial fixes" not in claude_md(render(trivial_fixes_skip_openspec=False))


def test_tdd_scope_follows_the_answer(render):
    assert "for every task" in claude_md(render("strict"))
    assert "for business logic" in claude_md(render(tdd="business_logic"))


def test_commit_policy_follows_the_answer(render):
    assert "without asking" in claude_md(render("free"))
    assert "Ask before every commit" in claude_md(render(commit_policy="always_ask"))


def test_architecture_follows_the_answer(render):
    assert "infrastructure" not in claude_md(render("simple"))
    assert "infrastructure" in claude_md(render(architecture="hexagonal"))


def test_each_technology_adds_its_test_command(render):
    text = claude_md(render(technologies=["django", "react", "python", "cpp"]))
    for command in (
        "python -m pytest -q",
        "npx vitest run",
        "uv run pytest",
        "ctest --test-dir build --output-on-failure",
    ):
        assert command in text


def test_other_technology_leaves_a_marked_gap(render):
    text = claude_md(render(technologies=["other"], other_technologies="Go"))
    assert "Go" in text and "TODO(init-workflow)" in text


def test_custom_conventions_are_copied(render):
    text = claude_md(
        render(
            use_recommended_conventions=False,
            technologies=["react"],
            file_naming_react="PascalCase",
            other_conventions="Use tabs in SQL files",
        )
    )
    assert "PascalCase" in text and "Use tabs in SQL files" in text


def test_custom_formats_are_described(render):
    text = claude_md(
        render(
            use_recommended_conventions=False,
            commit_style="custom",
            commit_format="[area] message",
            branch_style="custom",
            branch_format="user/topic",
        )
    )
    assert "[area] message" in text and "user/topic" in text


def test_file_is_short_and_tidy(render):
    text = claude_md(render(technologies=["django", "react"]))
    assert len(text.splitlines()) <= 130
    assert "\n\n\n" not in text
    assert text.endswith(".\n")


def test_env_rule_matches_the_blocked_permissions(render):
    assert "unless the user explicitly asks" not in claude_md(render())
