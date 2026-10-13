#!/usr/bin/env python3
"""Build the supplied AutoGrid source without downloading build inputs.

SPDX-License-Identifier: GPL-2.0-or-later
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shlex
import subprocess

SOURCES = [
    "main.cpp", "bondmanager.cpp", "check_size.cpp", "setflags.cpp",
    "ad4_shared/timesys.cc", "ad4_shared/timesyshms.cc", "ad4_shared/printhms.cc",
    "prHMSfixed.cpp", "ad4_shared/printdate.cc", "strindex.cpp", "banner.cpp",
    "gpfparser.cpp", "parsetypes.cpp", "atom_parameter_manager.cpp",
    "ad4_shared/read_parameter_library.cc", "ad4_shared/parse_param_line.cc",
    "distdepdiel.cpp", "ad4_shared/memalloc.cc", "calc_vina_potential.cpp",
    "ad4_shared/threadlog.cc", "ad4_shared/targetfile.cc", "ad4_shared/stop.cc",
]


def build(build_dir: Path, output: Path, compiler: str, openmp: bool) -> None:
    """Compile checked source and record the command, toolchain, and output hash."""
    vendor = Path(__file__).resolve().parent
    source = vendor / "source"
    provenance = json.loads((vendor / "PROVENANCE.json").read_text())
    for relative, expected in provenance["source_files"].items():
        if hashlib.sha256((vendor / relative).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Vendored source changed: {relative}")
    build_dir = build_dir.resolve()
    output = output.resolve()
    build_dir.mkdir(parents=True, exist_ok=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    # Equivalent to the upstream paramdat2h.csh conversion, using Python instead of csh.
    lines: list[str] = []
    for version, name in [("4_0", "AD4_parameters.dat"), ("4_1", "AD4.1_bound.dat")]:
        lines.append(f"const char *param_string_{version}[MAX_LINES] = {{")
        for line in (source / "ad4_shared" / name).read_text().splitlines():
            if line and not line.startswith("#"):
                escaped = line.replace("\\", "\\\\").replace('"', '\\"')
                lines.append(f'"{escaped}\\n",')
        lines.append("};")
    (build_dir / "default_parameters.h").write_text("\n".join(lines) + "\n")
    command = shlex.split(compiler)
    if not command:
        raise ValueError("CXX must identify a C++ compiler")
    # Conda compilers add an absolute environment RPATH. Their original built-in
    # specs omit it; use those specs for a redistributable executable.
    builtin = subprocess.check_output(command + ["-print-file-name=builtin.specs"], text=True).strip()
    if Path(builtin).is_file():
        command.append(f"-specs={builtin}")
    command += [
        "-std=c++11", "-O3", "-Wl,--as-needed", "-Wno-write-strings", "-DUSE_8A_NBCUTOFF", "-DUSE_DOUBLE",
        "-DHAVE_SYSCONF", "-DHAVE_GETHOSTNAME", "-DHAVE_GETRUSAGE",
        f'-DPACKAGE_VERSION="{provenance["reported_version"]}"',
        '-DPACKAGE_BUGREPORT="autodock@scripps.edu"',
        "-I.", "-Iad4_shared", f"-I{build_dir}",
    ]
    if openmp:
        command.append("-fopenmp")
    command += [*SOURCES]
    if openmp:
        # Link the matching GCC OpenMP runtime statically so wheels need no
        # non-manylinux system libgomp. GCC's runtime exception permits this.
        command += ["-Wl,-Bstatic", "-lgomp", "-Wl,-Bdynamic", "-lpthread", "-ldl"]
    command += ["-o", str(output)]
    subprocess.run(command, cwd=source, check=True)
    version = subprocess.check_output(shlex.split(compiler) + ["--version"], text=True)
    record = {
        "source_commit": provenance["commit"], "compiler": version.strip(),
        "command": command, "working_directory": "vendor/autogrid/source",
        "openmp": openmp, "bhtree": False,
        "sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
    }
    (build_dir / "BUILD.json").write_text(json.dumps(record, indent=2) + "\n")
    print(f"Built {output}; SHA256 {record['sha256']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build-dir", type=Path, default=Path("build/autogrid"))
    parser.add_argument("--output", type=Path, default=Path("build/autogrid/autogrid4"))
    parser.add_argument("--cxx", default=os.environ.get("CXX", "c++"))
    parser.add_argument("--no-openmp", action="store_true")
    args = parser.parse_args()
    build(args.build_dir, args.output, args.cxx, not args.no_openmp)
