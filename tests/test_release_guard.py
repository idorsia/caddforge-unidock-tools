"""Check the version guard that runs before any automated publication."""
from pathlib import Path
import json
import runpy
import zipfile

import pytest

CHECK_RELEASE = runpy.run_path(str(Path(__file__).parents[1] / "scripts/check_release.py"))["check_release"]


def package(tmp_path: Path, version: str = "1.2.3") -> Path:
    """Create minimal metadata inputs for the publication guard."""
    (tmp_path / "pyproject.toml").write_text(f'[project]\nname = "example"\nversion = "{version}"\n')
    (tmp_path / "UPSTREAM.json").write_text(json.dumps({"distribution": "example", "version": version}))
    (tmp_path / "dist").mkdir()
    with zipfile.ZipFile(tmp_path / "dist/example.whl", "w") as archive:
        archive.writestr("example.dist-info/METADATA", f"Name: example\nVersion: {version}\n")
    return tmp_path


def test_matching_release_tag(tmp_path: Path) -> None:
    CHECK_RELEASE(package(tmp_path), "v1.2.3")


def test_branch_build_needs_no_tag(tmp_path: Path) -> None:
    CHECK_RELEASE(package(tmp_path))


@pytest.mark.parametrize("tag", ["v1.2.4", "1.2.3", "v1.2.3.dev1", "v1.2.3+local"])
def test_invalid_release_is_rejected(tmp_path: Path, tag: str) -> None:
    with pytest.raises(ValueError):
        CHECK_RELEASE(package(tmp_path), tag)


def test_wrong_wheel_version_is_rejected(tmp_path: Path) -> None:
    root = package(tmp_path)
    with zipfile.ZipFile(root / "dist/example.whl", "w") as archive:
        archive.writestr("example.dist-info/METADATA", "Name: example\nVersion: 9.0.0\n")
    with pytest.raises(ValueError):
        CHECK_RELEASE(root, "v1.2.3")
