# Supplied AutoGrid source

This is the complete source used for the bundled `autogrid4` executable,
reported as `4.2.9+caddforge.1`. It is a modified **GPL-2.0-or-later** build,
not an unmodified upstream AutoGrid release. The Python code and parameter data
of Uni-Dock Tools remain unchanged.

## Source and changes

Base: [AutoGrid v4.2.9](https://github.com/ccsb-scripps/AutoGrid/tree/6d2847beaeac8ff43ca99094707fd74e3ca1ff37),
commit `6d2847beaeac8ff43ca99094707fd74e3ca1ff37`.
`PROVENANCE.json` records the upstream revision and original/patched file hashes.
`compatibility.patch` documents changes against that revision:

- Restore legacy 0.01 Angstrom distance lookup resolution, table sizes, and
  double precision used by the original bundled AutoGrid executable.
- Restore the directional hydrogen-bond vector loop from GPL-licensed AutoGrid
  [commit c3d5eafe](https://github.com/ccsb-scripps/AutoGrid/blob/c3d5eafe08e53c59d4479f9338b6e769e8ccdbb2/main.cpp).
  Unmodified 4.2.9 produces different hydrogen-bond maps for the default test box.
- Preserve the original float-rounded neighbor distances and receptor-interior
  collision handling through a direct atom scan. Retain OpenMP parallelism.
- Exclude `bhtree.cpp` and `bhtree.h`, which carry conflicting MSMS-specific
  notices; neither file is distributed or compiled. Update build inputs/version.

The source files in `source/` are already patched. No private patches or
unverified source files are needed to build them. The older executable was
identified as the exact ADFR Suite 1.0 binary (`4.2.7.x.2019-07-11`), but its
complete corresponding source could not be verified. It is not shipped.

## Build offline

Requirements: Python 3.10 or newer for the build helper, a C++11 compiler, Linux
headers/runtime libraries, and the static OpenMP compiler runtime (GCC `libgomp.a`), supplied by the compiler.
From the package root:

```bash
python3 vendor/autogrid/build.py --cxx c++
./build/autogrid/autogrid4 --version
```

The helper verifies all supplied source hashes, generates `default_parameters.h`
from the supplied parameter files, and records the compiler, full command, and
output hash in `build/autogrid/BUILD.json`. It performs no network access and
needs neither `csh` nor AutoTools/Meson. `--no-openmp` allows a serial build.
The included upstream build files are retained for reference; this helper is
the supported recipe for the distributed binary.

The distributed binary was built with conda-forge GCC 11.4.0 and its glibc 2.17
sysroot (`sysroot_linux-64` build `h0157908_18`). The helper uses the compiler's
original `builtin.specs` when available to omit conda's absolute environment
RPATH. It uses generic x86-64 instructions. Rebuilding with the same toolchain
reproduces the executable SHA256 in `PROVENANCE.json`; another toolchain may
produce different bytes. The wheel targets `manylinux_2_28_x86_64`: Linux
x86-64 with glibc 2.28 or newer and the platform-standard C++ runtime.
The matching GCC 11.4.0 OpenMP runtime is linked statically, avoiding an external
`libgomp` dependency. It retains GPLv3-or-later with the GCC Runtime Library
Exception 3.1; full texts and its original notice are in `toolchain-licenses/`.
The exception permits this GCC-compiled combination without changing AutoGrid
or Uni-Dock Tools licences. Auditwheel verifies the wheel's platform tag.

Both the sdist and wheel include the source, GPL text (`source/COPYING`), patch,
provenance, and build helper. After wheel installation, these are under
`share/caddforge-unidock-tools/autogrid/` in the Python environment. To build
from that installed directory, run `python3 build.py` there. Installing with pip
uses the supplied binary; it does not download or compile AutoGrid.

## CADDForge validation and tradeoff

All 29 maps (27 atom-type maps, electrostatics, and desolvation) are compared
without numerical tolerance against independently generated original references
for three public 1G9V grids, including the default 60×60×60 grid. This checks
87 maps and 6,715,907 values. The receptor API test runs real AmberTools cleaning,
PDBQT generation, GPF generation, and AutoGrid; CADDForge's actual receptor
preparation command is tested separately using the installed wheel.

```bash
OMP_NUM_THREADS=4 python -m pytest tests/test_caddforge_autogrid.py -q
python scripts/verify_release.py .
```

AmberTools must be on `PATH` for the full receptor test. GPU docking requires
Uni-Dock plus a functioning NVIDIA driver and is not validated by the map tests.
The direct scan is slower than the original spatial tree: approximately 11 s
versus 4 s for the default public grid on the validation machine with four
threads. Exact map compatibility takes priority here. CADDForge's current
default receptor command does not request AutoGrid maps, so that path is not
slowed by this change. Custom AutoGrid features outside Uni-Dock Tools' AD4 grid
path are not covered by these regression tests.
