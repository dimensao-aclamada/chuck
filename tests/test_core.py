"""Tests for the main Chuck orchestrator."""

import json
import pytest
from pathlib import Path
import chuck
from chuck.core import Chuck, ContextNotFoundError, NoSnapshotError


@pytest.fixture
def project(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    (src / "main.py").write_text("def main():\n    print('hello')\n")
    (src / "utils.py").write_text("def helper():\n    return 42\n")
    (tmp_path / "README.md").write_text("# Project\n\nThis is the readme.\n")
    return tmp_path


@pytest.fixture
def c(project):
    return chuck.init(str(project))


def test_init_creates_chuck_dir(project):
    c = chuck.init(str(project))
    assert (project / ".chuck").exists()
    assert (project / ".chuck" / "config.json").exists()


def test_init_idempotent(project):
    chuck.init(str(project))
    chuck.init(str(project))  # second call should not raise
    assert (project / ".chuck").exists()


def test_context_define(c, project):
    c.context("src", ["src/**/*.py"])
    assert "src" in c.contexts()


def test_context_multiple(c, project):
    c.context("src", ["src/**/*.py"])
    c.context("docs", ["README.md"])
    assert set(c.contexts()) == {"src", "docs"}


def test_context_not_found(c):
    with pytest.raises(ContextNotFoundError):
        c.snapshot("nonexistent")


def test_snapshot_creates_files(c, project):
    c.context("src", ["src/**/*.py"])
    snap = c.snapshot("src")

    assert snap.file_count == 2
    assert snap.total_tokens > 0
    snap_dir = project / ".chuck" / "contexts" / "src" / "snapshots"
    assert len(list(snap_dir.glob("*.json"))) == 1


def test_snapshot_updates_manifest(c, project):
    c.context("src", ["src/**/*.py"])
    c.snapshot("src")
    manifest = project / ".chuck" / "contexts" / "src" / "manifest.json"
    assert manifest.exists()
    data = json.loads(manifest.read_text())
    assert "files" in data


def test_no_snapshot_error(c):
    c.context("src", ["src/**/*.py"])
    with pytest.raises(NoSnapshotError):
        c.digest("src")


def test_digest_markdown(c, project):
    c.context("src", ["src/**/*.py"])
    c.snapshot("src")
    result = c.digest("src")
    assert isinstance(result, str)
    assert "# Context: src" in result


def test_digest_xml(c, project):
    c.context("src", ["src/**/*.py"])
    c.snapshot("src")
    result = c.digest("src", format="xml")
    assert '<chuck context="src"' in result


def test_digest_json(c, project):
    c.context("src", ["src/**/*.py"])
    c.snapshot("src")
    result = c.digest("src", format="json")
    data = json.loads(result)
    assert data["context"] == "src"


def test_diff_no_changes(c, project):
    c.context("src", ["src/**/*.py"])
    c.snapshot("src")
    diff = c.diff("src")
    assert not diff.has_changes


def test_diff_with_change(c, project):
    c.context("src", ["src/**/*.py"])
    c.snapshot("src")
    (project / "src" / "main.py").write_text("def main():\n    print('new')\n")
    diff = c.diff("src")
    assert diff.has_changes
    assert any(f.path == "src/main.py" for f in diff.modified)


def test_diff_digest(c, project):
    c.context("src", ["src/**/*.py"])
    c.snapshot("src")
    (project / "src" / "main.py").write_text("def main():\n    pass\n")
    result = c.diff_digest("src")
    assert isinstance(result, str)


def test_status_single_context(c, project):
    c.context("src", ["src/**/*.py"])
    c.snapshot("src")
    status = c.status("src")
    assert status["name"] == "src"
    assert status["file_count"] == 2
    assert status["snapshot_count"] == 1


def test_status_all_contexts(c, project):
    c.context("src", ["src/**/*.py"])
    c.context("docs", ["README.md"])
    c.snapshot("src")
    status = c.status()
    assert "src" in status
    assert "docs" in status


def test_reset_clears_snapshots(c, project):
    c.context("src", ["src/**/*.py"])
    c.snapshot("src")
    c.snapshot("src")  # two snapshots
    c.reset("src")
    snap_dir = project / ".chuck" / "contexts" / "src" / "snapshots"
    assert len(list(snap_dir.glob("*.json"))) == 0


def test_reset_all(c, project):
    c.context("src", ["src/**/*.py"])
    c.context("docs", ["README.md"])
    c.snapshot("src")
    c.snapshot("docs")
    c.reset()
    for name in ["src", "docs"]:
        snap_dir = project / ".chuck" / "contexts" / name / "snapshots"
        assert len(list(snap_dir.glob("*.json"))) == 0


def test_docs_generates_files(c, project):
    c.context("src", ["src/**/*.py"])
    c.snapshot("src")
    paths = c.docs("src")
    assert Path(paths["chuck_md"]).exists()
    assert Path(paths["agents_md"]).exists()
    chuck_content = Path(paths["chuck_md"]).read_text()
    assert "Chuck Context: src" in chuck_content


def test_multiple_snapshots(c, project):
    c.context("src", ["src/**/*.py"])
    c.snapshot("src")
    (project / "src" / "main.py").write_text("# changed\n")
    c.snapshot("src")
    snap_dir = project / ".chuck" / "contexts" / "src" / "snapshots"
    assert len(list(snap_dir.glob("*.json"))) == 2


def test_config_persists(project):
    """Config should persist across Chuck instances."""
    c1 = chuck.init(str(project))
    c1.context("src", ["src/**/*.py"])

    c2 = Chuck(project)
    assert "src" in c2.contexts()


def test_chuck_version():
    assert chuck.__version__ == "1.0.0"
