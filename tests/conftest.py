import shutil
from pathlib import Path

import copier
import pytest

REPO = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="session")
def template_source(tmp_path_factory):
    """Copy the template without its git history, so Copier does not clone it."""
    source = tmp_path_factory.mktemp("source")
    shutil.copy(REPO / "copier.yml", source)
    for folder in ("includes", "scripts", "template"):
        shutil.copytree(REPO / folder, source / folder)
    return source


@pytest.fixture
def render(tmp_path, template_source):
    """Render the working tree of this template with the given answers."""

    def _render(folder_name="demo", **answers):
        destination = tmp_path / folder_name
        copier.run_copy(
            str(template_source),
            destination,
            data={"project_name": "demo", **answers},
            defaults=True,
            quiet=True,
            skip_tasks=True,
        )
        return destination

    return _render
