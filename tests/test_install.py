import shutil
import subprocess

import pytest
from conftest import REPO

pytestmark = pytest.mark.skipif(
    shutil.which("powershell") is None, reason="the installer needs Windows PowerShell"
)


def install(destination, *arguments):
    command = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File"]
    command += [str(REPO / "install.ps1"), "-Destination", str(destination), *arguments]
    result = subprocess.run(command, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    return destination / "init-workflow"


def test_installs_the_skill_and_records_the_public_template(tmp_path):
    skill = install(tmp_path / "my skills")
    assert (skill / "SKILL.md").exists()
    source = (skill / "template-source.txt").read_bytes()
    assert source == b"https://github.com/cegomezpy/ai-workflow-template.git"


def test_a_local_source_is_recorded_as_an_absolute_path(tmp_path, monkeypatch):
    monkeypatch.chdir(REPO)
    skill = install(tmp_path, "-Source", ".")
    assert (skill / "template-source.txt").read_text("utf-8") == str(REPO)


def test_source_can_be_a_git_url(tmp_path):
    url = "https://example.com/template.git"
    skill = install(tmp_path, "-Source", url)
    assert (skill / "template-source.txt").read_text("ascii").strip() == url


def test_reinstalling_replaces_only_this_skill(tmp_path):
    other = tmp_path / "other/SKILL.md"
    other.parent.mkdir()
    other.write_text("mine", "utf-8")
    stale = install(tmp_path) / "stale.md"
    stale.write_text("old", "utf-8")
    install(tmp_path)
    assert not stale.exists()
    assert (tmp_path / "init-workflow/SKILL.md").exists()
    assert other.read_text("utf-8") == "mine"
