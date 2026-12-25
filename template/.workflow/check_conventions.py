"""Check commit messages and new file names against conventions.json.

Run by pre-commit. Uses only the standard library.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

CONFIG = Path(__file__).with_name("conventions.json")
GIT_MESSAGES = (
    "Merge ",
    "merge: ",
    'Revert "',
    'Reapply "',
    "fixup! ",
    "squash! ",
    "amend! ",
)
COMMENT = re.compile(r"#(\s|$)")
# Names that frameworks and tools impose, whatever the convention is.
IMPOSED_NAMES = {"App", "conftest", "index", "main", "manage", "setup"}
IMPOSED_PREFIXES = ("_", "[", "$", "test_")
IMPOSED_PATTERN = re.compile(r"\.config\.|\.d\.ts$|(^|/)migrations/|^[.]workflow/")


def commit_error(message: str, pattern: str) -> str | None:
    """Return why the first line of a commit message is wrong, or None."""
    lines = (line.strip() for line in message.splitlines())
    subject = next((line for line in lines if line and not COMMENT.match(line)), "")
    if not pattern or subject.startswith(GIT_MESSAGES) or re.search(pattern, subject):
        return None
    return (
        f"Commit message does not follow the project's format: {subject!r}\n"
        f"Expected to match: {pattern}"
    )


def file_name_error(path: str, patterns: dict[str, str]) -> str | None:
    """Return why a file name is wrong, or None.

    Only the part before the first dot is checked, so `user-card.test.tsx`
    is judged by `user-card`. Names imposed by tools are always accepted.
    """
    file = Path(path)
    pattern = patterns.get(file.suffix)
    name = file.name.split(".")[0]
    if not pattern or not name or name in IMPOSED_NAMES:
        return None
    if name.startswith(IMPOSED_PREFIXES) or IMPOSED_PATTERN.search(path):
        return None
    if re.fullmatch(pattern, name):
        return None
    return f"File name does not follow the project's convention: {path} (expected: {pattern})"


def added_files() -> list[str]:
    """List files staged for the first time; renames and edits are left alone."""
    command = ["git", "diff", "--cached", "--name-only", "--diff-filter=A", "-z"]
    output = subprocess.run(command, capture_output=True, check=True).stdout
    return [path for path in output.decode("utf-8").split("\0") if path]


def main(argv: list[str]) -> int:
    """Run the `commit-msg <file>` or `file-names` check."""
    sys.stdout.reconfigure(encoding="utf-8")
    config = json.loads(CONFIG.read_text("utf-8"))
    try:
        if argv[:1] == ["commit-msg"] and len(argv) == 2:
            message = Path(argv[1]).read_text("utf-8", errors="replace")
            errors = [commit_error(message, config["commit_pattern"])]
        elif argv == ["file-names"]:
            patterns = config["file_name_patterns"]
            errors = [file_name_error(path, patterns) for path in added_files()]
        else:
            print("Usage: check_conventions.py commit-msg <file> | file-names")
            return 2
    except re.error as error:
        print(f"Invalid regular expression in {CONFIG}: {error}")
        return 1
    found = [error for error in errors if error]
    print("\n".join(found))
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
