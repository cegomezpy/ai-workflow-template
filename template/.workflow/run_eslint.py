"""Run the project's own ESLint on the given files.

Usage: run_eslint.py <frontend folder> <files...>
Run by pre-commit from the repository root. Uses only the standard library.
"""

import subprocess
import sys
from pathlib import Path

CONFIG_PATTERNS = ("eslint.config.*", ".eslintrc*")


def main(argv: list[str]) -> int:
    """Return ESLint's exit code, or 0 when the project has no ESLint config."""
    sys.stdout.reconfigure(encoding="utf-8")
    frontend = Path(argv[0]).resolve()
    if not any(match for name in CONFIG_PATTERNS for match in frontend.glob(name)):
        print(f"Skipped: no ESLint config in {argv[0]}")
        return 0

    # Workspaces may install ESLint in a parent folder.
    folders = (frontend, *frontend.parents)
    candidates = (folder / "node_modules/eslint/bin/eslint.js" for folder in folders)
    binary = next((path for path in candidates if path.exists()), None)
    if binary is None:
        print(f"ESLint is not installed. Run `npm ci` in {argv[0]}")
        return 1

    files = [str(Path(file).resolve()) for file in argv[1:]]
    return subprocess.run(
        ["node", str(binary), *files], cwd=frontend, check=False
    ).returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
