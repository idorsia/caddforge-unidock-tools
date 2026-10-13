"""Check that a repackaging release retains the pinned upstream runtime files."""
from __future__ import annotations

import argparse
from email.parser import BytesParser
import hashlib
import json
from pathlib import Path
import tarfile
import zipfile

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name, parse_wheel_filename

try:
    import tomllib
except ModuleNotFoundError:
    import tomli as tomllib


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def verify(root: Path) -> None:
    provenance = json.loads((root / "UPSTREAM.json").read_text())
    project = tomllib.loads((root / "pyproject.toml").read_text())["project"]
    name = provenance["distribution"]
    version = provenance["version"]
    module = provenance["import_package"]
    require(project["name"] == name and project["version"] == version,
            "Project metadata and source provenance disagree")
    overrides = provenance.get("runtime_overrides", {})
    binary_path = "src/unidock_tools/modules/protein_prep/receptor_topology/bin/autogrid4"
    require(not overrides or (module == "unidock_tools" and set(overrides) == {binary_path}),
            "Only the documented AutoGrid executable may override upstream runtime bytes")
    runtime_files = {path: overrides.get(path, record)
                     for path, record in provenance["runtime_files"].items()}
    vendor_files = {}
    if overrides:
        vendor = root / "vendor/autogrid"
        native = json.loads((vendor / "PROVENANCE.json").read_text())
        require(native["original_executable"]["sha256"] ==
                provenance["runtime_files"][binary_path]["sha256"],
                "Original executable provenance changed")
        require(native["replacement_executable"]["sha256"] == overrides[binary_path]["sha256"],
                "Replacement executable provenance differs from runtime override")
        require(native["replacement_executable"]["executable"] is True and
                overrides[binary_path]["executable"] is True,
                "Replacement executable must retain execution permission")
        for relative, expected in {**native["source_files"], **native["build_files"]}.items():
            require(digest((vendor / relative).read_bytes()) == expected,
                    f"AutoGrid source/build input changed: {relative}")
        require(not (vendor / "source/bhtree.cpp").exists() and
                not (vendor / "source/bhtree.h").exists(),
                "Omitted BH-tree files must not enter the release")
        vendor_files = {p.relative_to(root).as_posix(): p.read_bytes()
                        for p in vendor.rglob("*")
                        if p.is_file() and "__pycache__" not in p.parts}
    for path, record in runtime_files.items():
        source = root / path
        require(source.is_file() and digest(source.read_bytes()) == record["sha256"],
                f"Upstream runtime file changed: {path}")
        require(bool(source.stat().st_mode & 0o111) == record["executable"],
                f"Upstream executable mode changed: {path}")
    expected_paths = set(provenance["runtime_files"])
    actual_paths = {p.relative_to(root).as_posix() for p in (root / "src").rglob("*")
                    if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
                    and not any(part.endswith(".egg-info") for part in p.parts)}
    require(expected_paths == actual_paths, "Runtime source file set changed")
    wheels = list((root / "dist").glob("*.whl"))
    sdists = list((root / "dist").glob("*.tar.gz"))
    require(len(wheels) == 1 and len(sdists) == 1,
            "Expected exactly one wheel and one sdist; remove stale artifacts before rebuilding")
    wheel = wheels[0]
    wheel_name, wheel_version, _, tags = parse_wheel_filename(wheel.name)
    require(wheel_name == canonicalize_name(name) and str(wheel_version) == version,
            "Unexpected wheel filename")
    expected_platform = ("manylinux_2_28_x86_64" if overrides else
                         "linux_x86_64" if module == "unidock_tools" else "any")
    require({str(tag) for tag in tags} == {f"py3-none-{expected_platform}"},
            "Wheel platform/ABI tag does not match the bundled runtime")
    runtime = {p.removeprefix("src/"): r for p, r in runtime_files.items()
               if p.startswith(f"src/{module}/")}
    with zipfile.ZipFile(wheel) as archive:
        names = set(archive.namelist())
        info = next(p.rsplit("/", 1)[0] for p in names if p.endswith(".dist-info/METADATA"))
        metadata = BytesParser().parsebytes(archive.read(f"{info}/METADATA"))
        require(metadata["Name"] == name and metadata["Version"] == version,
                "Unexpected wheel distribution metadata")
        require(metadata["License-Expression"] == project["license"],
                "Wheel licence expression does not match the source")
        require(metadata["Requires-Python"] == project["requires-python"],
                "Wheel Python requirement does not match the source")
        expected_urls = {f"{label}, {url}" for label, url in project["urls"].items()}
        require(set(metadata.get_all("Project-URL", [])) == expected_urls,
                "Wheel project URLs differ from maintained source metadata")
        dependencies = metadata.get_all("Requires-Dist", [])
        runtime_dependencies = [d for d in dependencies
                                if "extra" not in str(Requirement(d).marker or "")]
        require({str(Requirement(d)) for d in runtime_dependencies} ==
                {str(Requirement(d)) for d in project["dependencies"]},
                "Unexpected runtime dependencies")
        require(set(metadata.get_all("Provides-Extra", [])) == {"release"},
                "Release tools must remain an optional extra")
        require(all(Requirement(d).url is None for d in dependencies),
                "PyPI distributions must not contain direct URL requirements")
        actual = {}
        for path in names:
            normalized = path
            for scheme in ("purelib", "platlib"):
                marker = f".data/{scheme}/"
                if marker in path:
                    normalized = path.split(marker, 1)[1]
            if normalized.startswith(f"{module}/") and not normalized.endswith("/"):
                require(normalized not in actual, f"Duplicate wheel runtime file: {normalized}")
                actual[normalized] = path
        require(set(actual) == set(runtime), "Wheel runtime file set differs from upstream")
        for path, record in runtime.items():
            require(digest(archive.read(actual[path])) == record["sha256"],
                    f"Wheel runtime file changed or missing: {path}")
        for filename in project["license-files"]:
            require(archive.read(f"{info}/licenses/{filename}") == (root / filename).read_bytes(),
                    f"Wheel licence/notice changed or missing: {filename}")
        wheel_metadata = archive.read(f"{info}/WHEEL").decode()
        pure = "false" if module == "unidock_tools" else "true"
        require(f"Root-Is-Purelib: {pure}" in wheel_metadata,
                "Wheel incorrectly declares platform independence")
        if module == "unidock_tools":
            require("unidocktools = unidock_tools.main:main_cli" in
                    archive.read(f"{info}/entry_points.txt").decode(),
                    "Upstream console command was not preserved")
        for path, content in vendor_files.items():
            relative = path.removeprefix("vendor/autogrid/")
            suffix = f".data/data/share/caddforge-unidock-tools/autogrid/{relative}"
            matches = [p for p in names if p.endswith(suffix)]
            require(len(matches) == 1 and archive.read(matches[0]) == content,
                    f"Wheel corresponding source/build input missing or changed: {path}")
        if overrides:
            original_hash = provenance["runtime_files"][binary_path]["sha256"]
            require(all(digest(archive.read(path)) != original_hash for path in names
                        if not path.endswith("/")),
                    "Original executable with unverified source entered the wheel")
    with tarfile.open(sdists[0]) as archive:
        prefix = archive.getnames()[0].split("/", 1)[0]
        for path, record in runtime_files.items():
            member = archive.extractfile(f"{prefix}/{path}")
            require(member is not None and digest(member.read()) == record["sha256"],
                    f"Sdist runtime file changed or missing: {path}")
        for filename in [*project["license-files"], "UPSTREAM.json", "RELEASING.md", "VALIDATION.md",
                         "pyproject.toml", "scripts/verify_release.py", "scripts/check_release.py", "scripts/check_platform.py",
                         ".github/workflows/release.yml", ".gitattributes"]:
            member = archive.extractfile(f"{prefix}/{filename}")
            require(member is not None and member.read() == (root / filename).read_bytes(),
                    f"Sdist release input changed or missing: {filename}")
        for path, content in vendor_files.items():
            member = archive.extractfile(f"{prefix}/{path}")
            require(member is not None and member.read() == content,
                    f"Sdist corresponding source/build input missing or changed: {path}")
        for path, record in provenance["upstream_files"].items():
            if path == ".gitignore" or path in overrides:
                continue
            packaged_path = f"upstream-packaging/{path}" if path in provenance["changed_upstream_files"] else path
            member = archive.extractfile(f"{prefix}/{packaged_path}")
            require(member is not None and digest(member.read()) == record["sha256"],
                    f"Sdist original upstream file changed or missing: {packaged_path}")
        if overrides:
            original_hash = provenance["runtime_files"][binary_path]["sha256"]
            require(all(digest(archive.extractfile(member).read()) != original_hash
                        for member in archive.getmembers() if member.isfile()),
                    "Original executable with unverified source entered the sdist")
    print(f"{name} {version}: runtime hashes, sdist, wheel metadata, licences, and dependencies verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path, nargs="?", default=Path("."))
    args = parser.parse_args()
    verify(args.package.resolve())
