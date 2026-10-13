"""Validate built distribution identity and an optional public release tag."""
from __future__ import annotations

import argparse
from email.parser import BytesParser
import json
import os
from pathlib import Path
import zipfile

from packaging.version import Version

try:
    import tomllib
except ModuleNotFoundError:
    import tomli as tomllib


def check_release(root: Path, tag: str | None = None) -> None:
    """Require wheel, source metadata, provenance, and release tag to agree."""
    project = tomllib.loads((root / "pyproject.toml").read_text())["project"]
    provenance = json.loads((root / "UPSTREAM.json").read_text())
    expected = Version(project["version"])
    if provenance["distribution"] != project["name"] or provenance["version"] != project["version"]:
        raise ValueError("Project identity differs from UPSTREAM.json")
    wheels = list((root / "dist").glob("*.whl"))
    if len(wheels) != 1:
        raise ValueError("Expected exactly one built wheel")
    with zipfile.ZipFile(wheels[0]) as archive:
        metadata_files = [name for name in archive.namelist() if name.endswith(".dist-info/METADATA")]
        if len(metadata_files) != 1:
            raise ValueError("Expected exactly one wheel metadata file")
        metadata = BytesParser().parsebytes(archive.read(metadata_files[0]))
    if metadata["Name"] != project["name"] or Version(metadata["Version"]) != expected:
        raise ValueError("Built wheel identity differs from the source")
    if tag is not None:
        if not tag.startswith("v"):
            raise ValueError("Release tags must start with v")
        released = Version(tag[1:])
        if released.local is not None or released.is_devrelease:
            raise ValueError("Release tags must use a public, non-development version")
        if released != expected:
            raise ValueError(f"Tag {tag} does not match built version {expected}")
    print(f"Validated {project['name']} {expected}" + (f" for {tag}" if tag else ""))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path, nargs="?", default=Path("."))
    parser.add_argument("--tag", help="Release tag to verify; omitted for branch/PR validation")
    args = parser.parse_args()
    tag = args.tag
    if tag is None and os.environ.get("IS_RELEASE") == "true":
        tag = os.environ["RELEASE_TAG"]
    check_release(args.package.resolve(), tag)
