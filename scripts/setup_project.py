"""Finish a new project: git, OpenSpec skills, first commit and hooks.

Usage: setup_project.py <branch> <commit message> [--pre-commit]
Copier runs it in the new project's folder. It always exits with 0, because
Copier deletes the new project when a task fails.
"""

import shutil
import subprocess
import sys
from pathlib import Path

# What the template itself creates at the top level.
TEMPLATE_FILES = {
    ".claude",
    ".copier-answers.yml",
    ".gitignore",
    ".pre-commit-config.yaml",
    ".workflow",
    "CLAUDE.md",
    "openspec",
}
INSTALL = {
    "git": "https://git-scm.com/downloads",
    "openspec": "npm install -g @fission-ai/openspec",
    "uvx": "https://docs.astral.sh/uv/",
}


def show(command: list[str]) -> str:
    """Write a command the way the user would type it."""
    return " ".join(f'"{part}"' if " " in part else part for part in command)


def explain(problem: str, pending: list[list[str]]) -> None:
    """Tell the user what went wrong and which commands are left."""
    print(f"\n{problem}")
    print(f"Los archivos ya están creados. Falta ejecutar, en {Path.cwd()}:")
    for command in pending:
        print(f"  {show(command)}")


def is_existing_project() -> bool:
    """Return whether the folder had a repository or files of its own."""
    if shutil.which("git"):
        inside = subprocess.run(
            ["git", "rev-parse", "--is-inside-work-tree"],
            capture_output=True,
            check=False,
        )
        if inside.returncode == 0:
            return True
    return any(path.name not in TEMPLATE_FILES for path in Path.cwd().iterdir())


def main(argv: list[str]) -> None:
    """Run every step, or stop and say how to continue."""
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="replace", line_buffering=True)
    branch, message = argv[:2]

    if is_existing_project():
        print(
            "\nEsta carpeta ya tenía un proyecto o está dentro de un repositorio: "
            "no he tocado git ni he hecho commits."
            "\nPara combinar el flujo con un proyecto ya empezado, usa /init-workflow."
        )
        return

    steps = [
        ["git", "init", "-b", branch],
        ["openspec", "init", "--tools", "claude", "--scope", "project"],
        ["git", "add", "-A"],
        ["git", "commit", "-m", message],
    ]
    if "--pre-commit" in argv:
        # After the commit: a project's own message format may need a ticket.
        steps.append(["uvx", "pre-commit", "install", "--install-hooks"])

    tools = dict.fromkeys(step[0] for step in steps)
    missing = [tool for tool in tools if not shutil.which(tool)]
    if missing:
        hints = "".join(f"\n  {tool}: {INSTALL[tool]}" for tool in missing)
        explain(f"Falta instalar:{hints}", steps)
        return

    for number, step in enumerate(steps):
        print(f"\n> {show(step)}")
        if step[0] == "uvx":
            print("Descargando los hooks; la primera vez tarda unos minutos.")
        # The full path is needed to run .cmd files on Windows.
        command = [shutil.which(step[0]), *step[1:]]
        if subprocess.run(command, stdin=subprocess.DEVNULL, check=False).returncode:
            explain(f"Falló: {show(step)}", steps[number:])
            return

    print(f"\nListo. Abre Claude Code en {Path.cwd()} y empieza con /openspec-explore")


if __name__ == "__main__":
    main(sys.argv[1:])
