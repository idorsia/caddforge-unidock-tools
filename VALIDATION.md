# Preparation validation

Validated on 2026-10-13 with Python 3.13.12, setuptools 82.0.1, build 1.4.2,
Twine 7.0.0, and auditwheel 6.8.2 on Linux x86-64. Candidate: `1.1.3`.

## Source and artifacts

- The original executable is byte-identical to ADFR Suite 1.0's bundled
  `4.2.7.x.2019-07-11` AutoGrid. Its complete corresponding source was not
  verified, so it is excluded from the release artifacts.
- The replacement `4.2.9+caddforge.1` executable is built from the supplied
  AutoGrid v4.2.9 source and documented GPL-licensed compatibility patch.
  Rebuilding from the extracted source distribution with the same GCC 11.4.0
  toolchain reproduces SHA256
  `a854a6124ca238150c01cb7a1883ac11036c40852604d4605d221832138c90ab`.
- Both artifacts contain complete source, GPL text, patch, offline build helper,
  and provenance. The wheel installs them into the environment's
  `share/caddforge-unidock-tools/autogrid/` directory.
- `scripts/verify_release.py` checks all original Python/template/parameter hashes,
  the single explicit executable override, supplied source/build hashes,
  source inclusion in both artifacts, absence of the original executable,
  dependency metadata, CLI entry point, licence texts, and platform tag.
- Both artifacts pass `twine check --strict`; the wheel is built from the sdist.
- Auditwheel verifies `manylinux_2_28_x86_64` compatibility. The binary has no
  absolute RPATH and uses generic x86-64 instructions. GCC 11.4.0 libgomp is
  statically linked under GPLv3-or-later with GCC Runtime Library Exception 3.1;
  complete licence/exception/original notice texts and the runtime archive hash
  are recorded. No external libgomp installation or wheel repair is needed.
  Standard platform C/C++ libraries remain dynamic dependencies.


## CADDForge-relevant tests

Using the installed wheel in an isolated environment containing the public
CADDForge packages and scientific dependencies:

- **All 87 maps / 6,715,907 values match the original exactly** with no numerical
  tolerance: all 27 atom types, electrostatics, and desolvation, for the public
  1G9V default 60×60×60 grid, a smaller rectangular grid, and a shifted grid.
  Default references are original upstream maps. Smaller references were
  generated independently by the original executable with the recorded inputs.
- The real receptor API runs AmberTools cleaning, protein topology/PDBQT writing,
  GPF generation, and AutoGrid; all 29 requested maps exist and contain finite
  values of the expected dimensions.
- CADDForge's actual UniDock PDB-to-PDBQT helper runs the installed `unidocktools
  proteinprep` command without mocking subprocesses and produces a valid receptor.
  The current CADDForge command does not request AD4 maps by default.
- The upstream ligand-topology test passes. These are **6 focused tests** in total.
- All **82 lightweight CADDForge docking tests** pass against the installed wheel.
  External/slow tests and the two GUI TestClient files were excluded.
- Installed-wheel imports and all three CLI help commands succeed; installed
  source and executable hashes match the supplied build provenance.

Run the focused tests with Uni-Dock Tools installed and AmberTools on `PATH`:

```bash
OMP_NUM_THREADS=4 python -m pytest tests/test_caddforge_autogrid.py tests/test_caddforge_integration.py tests/ut/ligprep/test_ligand_topo.py -q
```

The CADDForge integration test additionally needs `caddforge-docking` installed.
Tests requiring missing external dependencies are explicitly skipped. Source-tree
and installed-wheel tests both pass; release validation uses the installed wheel.

## Limits

The direct neighbor scan avoids optional BH-tree code with conflicting licence
notices. It takes approximately 11 s versus 4 s for the original default grid
on the validation machine with four threads. This affects AD4 grid generation;
current default CADDForge receptor preparation is not slowed. GPU docking was
not run because no functioning NVIDIA driver is available. Other AutoGrid
features outside the Uni-Dock Tools AD4 grid path are not covered by these tests.

The Python implementation remains Apache-2.0; the AutoGrid source/binary and
parameter file retain GPLv2-or-later terms. See `NOTICE` and the source README.
No release has been uploaded or tagged. The initial commit contains the
maintained metadata, release guards, package-specific CI checks, and workflow. Current CADDForge requirements
still refer to the original pinned Git source, pending publication.

## Release automation validation

The maintained source and issue URLs are declared in project metadata and
verified in the wheel. The GitHub workflow separates building, installed-wheel
testing, and OIDC publication. Release guards reject mismatched, developmental,
and local-version tags; only matching pushed public release tags may publish.
Local validation exercises these guards, the package-specific CI test commands,
source/archive provenance checks, and strict distribution metadata checks.
GitHub runner matrix executions and actual PyPI publishing require the initial
push and the account-side Trusted Publisher configuration; they cannot be
validated by the local checks alone.

The installed-wheel GitHub CI selection passes locally: **20 passed** (three
exact-map comparisons, one ligand-topology test, seven release-version guards,
five portability guards, and four installed-native-source/CLI checks). All 87
maps still match exactly. The supplied AutoGrid source also builds successfully
with the system GCC compiler; that validation build is not shipped. The wheel's
auditwheel minimum is manylinux 2.24, compatible with its conservative 2.28 tag.

Both workflow files pass actionlint 1.7.12. Both rebuilt artifacts pass strict
Twine checks, runtime/source provenance verification, maintained-URL metadata
checks, and the matching initial release-tag check.
