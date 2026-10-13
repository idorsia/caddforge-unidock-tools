"""Check the installed native executable, corresponding source, and real CLI."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys

import pytest
from unidock_tools.modules.protein_prep.receptor_topology import docking_grids_generator


def test_installed_autogrid_matches_supplied_source_provenance() -> None:
    directory = Path(docking_grids_generator.__file__).parent
    assert directory.resolve().is_relative_to(Path(sys.prefix).resolve())
    vendor = Path(sys.prefix) / "share/caddforge-unidock-tools/autogrid"
    provenance = json.loads((vendor / "PROVENANCE.json").read_text())
    executable = directory / "bin/autogrid4"
    assert hashlib.sha256(executable.read_bytes()).hexdigest() == provenance["replacement_executable"]["sha256"]
    for relative, expected in provenance["source_files"].items():
        assert hashlib.sha256((vendor / relative).read_bytes()).hexdigest() == expected
    assert (vendor / "source/COPYING").is_file()
    assert (vendor / "toolchain-licenses/GCC-RUNTIME-EXCEPTION").is_file()
    assert not (vendor / "source/bhtree.cpp").exists()
    result = subprocess.run([str(executable), "--version"], capture_output=True,
                            text=True, check=True, timeout=30)
    assert provenance["reported_version"] in result.stdout


@pytest.mark.parametrize("arguments", [[], ["ligandprep"], ["proteinprep"]])
def test_installed_console_help(arguments: list[str]) -> None:
    command = Path(sys.prefix) / "bin/unidocktools"
    result = subprocess.run([str(command), *arguments, "--help"], capture_output=True,
                            text=True, check=True, timeout=30)
    assert "usage:" in result.stdout.lower()
