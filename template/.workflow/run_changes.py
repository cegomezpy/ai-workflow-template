"""Implement OpenSpec changes, each one in a new unattended Claude Code session.

Usage: run_changes.py --model <model> <change>=<branch> [<change>=<branch> ...]

Every branch starts from the previous one. The chain stops at the first change
that is not finished. Nothing is pushed, merged or archived: the user audits the
result with the report in .workflow/runs/. Uses only the standard library.

Exit codes: 0 all finished, 1 the chain stopped, 2 nothing was started.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

PROMPT = """\
Implement the OpenSpec change `{change}`. This session is unattended: nobody can \
answer questions or approve permissions. The user audits the result afterwards.

- Use the openspec-apply-change skill for this change only, and follow CLAUDE.md: \
superpowers:test-driven-development for the tasks, \
superpowers:systematic-debugging for bugs, and \
superpowers:verification-before-completion before checking off each task.
- You are on the branch `{branch}`, created for this change. Commit your work \
here. Do not switch branches, push, merge or archive the change.
- If a task needs the user (a decision, a credential, a manual check, a push) or \
a command is denied, leave that task unchecked and do not work around it. Finish \
the tasks that do not depend on it. Never check off a task you could not verify.
- When no task you can do is left, run the full test suite and the linters. Then, if CLAUDE.md asks for a code review before archiving, do it now, even if some tasks are blocked: use superpowers:requesting-code-review and dispatch the reviewer as a subagent. The user explicitly asks for that subagent. Fix the important findings.
- Finish with everything committed.

End with a message for the audit, in the language CLAUDE.md sets for \nresponses: what you built, decisions you made that the \
specs did not cover, the verification commands you ran and their results, \
review findings you left open, what the user should check by hand, and what is \
blocked and why.
"""


class NotReady(Exception):
    """The run cannot start, or a change cannot be started."""


def run(*command: str) -> subprocess.CompletedProcess:
    """Run a command and capture its output."""
    # The full path is needed to run .cmd files on Windows.
    program = shutil.which(command[0])
    if program is None:
        raise NotReady(f"{command[0]} is not installed")
    return subprocess.run(
        [program, *command[1:]],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def git(*arguments: str) -> str:
    """Return the output of a git command, or raise NotReady if it fails."""
    result = run("git", *arguments)
    if result.returncode:
        raise NotReady(f"git {' '.join(arguments)}: {result.stderr.strip()}")
    return result.stdout.strip()


def task_counts() -> dict[str, tuple[int, int]]:
    """Return the completed and total tasks of every active change."""
    result = run("openspec", "list", "--json")
    try:
        changes = json.loads(result.stdout)["changes"]
    except (json.JSONDecodeError, KeyError) as error:
        output = (result.stderr or result.stdout).strip()
        raise NotReady(f"openspec list failed: {output}") from error
    return {
        change["name"]: (change["completedTasks"], change["totalTasks"])
        for change in changes
    }


def validation_error(change: str) -> str | None:
    """Return why a change is not valid, or None."""
    result = run("openspec", "validate", change)
    return (result.stdout + result.stderr).strip() if result.returncode else None


def check_ready(changes: list[str]) -> str:
    """Check everything that can fail before spending a session."""
    if run("claude", "--version").returncode:
        raise NotReady("claude does not start")
    start = git("branch", "--show-current")
    if not start:
        raise NotReady("check out a branch first")
    if git("status", "--porcelain"):
        raise NotReady("there are uncommitted changes: commit or stash them first")
    counts = task_counts()
    for change in changes:
        if change not in counts:
            raise NotReady(f"{change} is not an active change on {start}")
        if counts[change][1] == 0:
            raise NotReady(f"{change} has no tasks: finish planning it first")
        if error := validation_error(change):
            raise NotReady(f"{change} is not valid: {error}")
    return start


def enter_branch(branch: str) -> None:
    """Create the branch from the current commit, or continue an earlier run."""
    if run(
        "git", "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}"
    ).returncode:
        git("switch", "-c", branch)
        return
    if run("git", "merge-base", "--is-ancestor", "HEAD", branch).returncode:
        raise NotReady(
            f"the branch {branch} exists and does not contain the previous one"
        )
    git("switch", branch)


def run_session(change: str, branch: str, model: str) -> dict:
    """Implement one change in a new session and return Claude's JSON result."""
    command = [shutil.which("claude"), "-p", "--model", model]
    command += ["--permission-mode", "auto", "--permission-prompts", "none"]
    command += ["--output-format", "json"]
    # A code review can run in the background for more than the default 10 minutes.
    environment = {"CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS": "1800000", **os.environ}
    result = subprocess.run(
        command,
        input=PROMPT.format(change=change, branch=branch),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=environment,
        check=False,
    )
    try:
        session = json.loads(result.stdout)
    except json.JSONDecodeError:
        session = {"result": (result.stderr or result.stdout).strip()}
    if not isinstance(session, dict):
        session = {"result": str(session)}
    session["failed"] = bool(result.returncode or session.get("is_error"))
    return session


def find_problems(change: str, branch: str, session: dict) -> list[str]:
    """Check the result in the repository instead of trusting the session."""
    problems = []
    if session["failed"]:
        problems.append(f"the session failed: {session.get('result') or 'no output'}")
    current = git("branch", "--show-current")
    if current != branch:
        problems.append(f"the session ended on {current or 'no branch'}")
    if git("status", "--porcelain"):
        problems.append("there are uncommitted changes")
    counts = task_counts()
    if change not in counts:
        problems.append("the change is no longer active")
        return problems
    completed, total = counts[change]
    if completed != total:
        problems.append(f"{completed} of {total} tasks done")
    if error := validation_error(change):
        problems.append(f"the change is not valid: {error}")
    return problems


def describe(result: dict) -> str:
    """Return the report section of one change."""
    lines = [f"## {result['change']}: {result['status']}", ""]
    if result["status"] == "not started":
        return "\n".join(lines)
    lines += [
        f"- Branch: `{result['branch']}`",
        f"- Changes: `git diff {result['previous']}...{result['branch']}`",
    ]
    session = result.get("session", {})
    if session.get("session_id"):
        lines.append(f"- Session: `claude --resume {session['session_id']}`")
    lines += [f"- Problem: {problem}" for problem in result["problems"]]
    for denial in session.get("permission_denials") or []:
        details = denial.get("tool_input", {})
        what = details.get("command") or details.get("file_path") or json.dumps(details)
        lines.append(f"- Denied: {denial.get('tool_name')} `{what}`")
    if session.get("result") and not session["failed"]:
        lines += ["", session["result"].strip()]
    return "\n".join([*lines, ""])


def write_report(folder: Path, model: str, start: str, results: list[dict]) -> Path:
    """Write the report for the audit."""
    header = f"# Run of {folder.name}\n\nModel: {model}. Started from `{start}`.\n"
    report = folder / "report.md"
    sections = [header, *(describe(result) for result in results)]
    report.write_text("\n".join(sections), "utf-8")
    return report


def parse_arguments(argv: list[str]) -> argparse.Namespace:
    """Read the command line."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--model", required=True)
    parser.add_argument("changes", nargs="+", metavar="change=branch")
    arguments = parser.parse_args(argv)
    arguments.changes = [item.partition("=")[::2] for item in arguments.changes]
    if not all(change and branch for change, branch in arguments.changes):
        parser.error("write every change as change=branch")
    return arguments


def main(argv: list[str]) -> int:
    """Run the chain and return the exit code."""
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    arguments = parse_arguments(argv)
    try:
        os.chdir(git("rev-parse", "--show-toplevel"))
        start = check_ready([change for change, _ in arguments.changes])
    except NotReady as error:
        print(f"Not started: {error}")
        return 2

    runs = Path(".workflow/runs")
    folder = runs / datetime.now().strftime("%Y-%m-%d-%H%M%S")
    folder.mkdir(parents=True)
    (runs / ".gitignore").write_text("*\n", "utf-8")

    results = [
        {"change": change, "branch": branch, "status": "not started", "problems": []}
        for change, branch in arguments.changes
    ]
    previous = start
    for result in results:
        change, branch = result["change"], result["branch"]
        result["previous"] = previous
        print(f"{change}: started on {branch}")
        try:
            enter_branch(branch)
            result["session"] = run_session(change, branch, arguments.model)
            result["problems"] = find_problems(change, branch, result["session"])
        except NotReady as error:
            result["problems"].append(str(error))
        result["status"] = "stopped" if result["problems"] else "finished"
        report = write_report(folder, arguments.model, start, results)
        print(f"{change}: {result['status']}", *result["problems"], sep="\n  ")
        if result["problems"]:
            break
        previous = branch

    print(f"Report: {report.resolve()}")
    return 1 if any(result["problems"] for result in results) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
