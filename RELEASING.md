# Releasing caddforge-unidock-tools

Initial maintained version: `1.1.3`. The repository contains a source snapshot
and its release workflow; publication happens separately from the initial commit.

See `VALIDATION.md` for the preparation checks and known upstream limitations.

## Build and inspect

From this directory, use a dedicated environment:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip build twine tomli
python -m build
python -m twine check --strict dist/*
python scripts/verify_release.py .
```

`python -m build` creates an sdist and builds the wheel from that sdist, verifying
that the published sources can rebuild the wheel. The verification script
checks runtime file hashes against `UPSTREAM.json`, names, versions, licence
files, dependencies, and wheel platform metadata. All Python runtime files,
templates, and parameter data must remain byte-for-byte
identical to the pinned source. The explicitly recorded AutoGrid override must
match its supplied source/build provenance; its original upstream hash is retained.
Build outputs belong in `dist/` and are ignored by Git.

Install into a disposable environment to check imports and any supported CLI.
Do not install both upstream and renamed distributions into one environment;
they own the same import package and console script.

## Publish manually when approved

The GitHub workflow below supports tag-triggered publishing. Manual upload is
an alternative; do not publish the same version through both routes. Verify the
exact files
and candidate version, retain original authors/notices, and publish both the
wheel and its matching source distribution. Once publication is approved:

```bash
python -m twine upload dist/*
```

Use a scoped PyPI token through Twine's prompt or your approved credential
store; do not save credentials in this source directory. For subsequent
maintained releases, increment the normal patch version.
Reserve `.postN` for corrections that do not affect distributed software.
For new upstream revisions, update `UPSTREAM.json` from the actual
source, preserve licences, review dependency/data changes, and choose the next
version explicitly. Commit/tag only when requested.

After these distributions exist on PyPI, replace the Git URL requirements in
CADDForge QM and docking with tested named requirements and update the bundle's
component releases/pins and documentation together. Those requirements are
intentionally unchanged during this preparation.

## AutoGrid source and validation

See `vendor/autogrid/README.md` for the source revision, compatibility patch,
rebuilding instructions, platform requirements, and source installation location.
The source and offline build script are included in both artifacts; no downloads
or C++ compilation run during `pip install`.

Before replacing the executable, build it from the supplied source, run
`tests/test_caddforge_autogrid.py`, and compare all output maps against the
previous executable on the documented public receptor/GPF cases. Preserve the
historical binary's 0.01 Angstrom distance resolution, double-precision tables,
and collision handling. Never relax numerical assertions just to accept a build.
Run the relevant CADDForge docking tests using the installed wheel. Record
compiler/sysroot and output hashes in `vendor/autogrid/PROVENANCE.json` and the
explicit `UPSTREAM.json` runtime override. Verify ELF dependency/symbol requirements
before changing the manylinux platform tag, and exclude machine-specific RPATHs. Run `auditwheel show dist/*.whl` to verify platform compatibility; the
release binary statically links GCC libgomp under its Runtime Library Exception.
Preserve its full licence/exception/notice and library hash in build provenance.
Do not distribute the original executable or the omitted BH-tree implementation.

## GitHub CI and Trusted Publishing

`.github/workflows/release.yml` builds and verifies both distributions on every
branch push, pull request, and manual workflow run. It tests the built wheel,
then publishes the same tested artifacts only for a pushed `v*` tag whose version
matches `pyproject.toml`, `UPSTREAM.json`, and the wheel metadata. Branch pushes,
pull requests, and manual validation runs never publish.

Before pushing the first release tag:

1. Create the GitHub `pypi` environment. Restrict it to release tags and configure
   required reviewers if you want approval before an upload.
2. In PyPI's Trusted Publisher settings, register this pending project with:
   - PyPI project: `caddforge-unidock-tools`
   - GitHub owner: `idorsia`
   - Repository: `caddforge-unidock-tools`
   - Workflow filename: `release.yml`
   - Environment: `pypi`

3. Commit the reviewed sources, run the checks below, then create an annotated
   `v1.1.3` tag on the validated commit. Pushing that tag starts publication.
   Do not push a release tag until you intend to upload that version.

The publisher uses short-lived OIDC credentials and needs no `PYPI_API_TOKEN`.
Only the publishing job has `id-token: write`; it downloads the verified
artifacts without checking out or building repository code. The workflow itself
is included in the source archive. `.gitattributes` disables newline conversion
so the pinned source and fixture hashes survive checkout on every platform. Both wheel and source archive are uploaded.

```bash
python scripts/check_release.py . --tag v1.1.3
```

CI tests Python 3.10 and 3.12 on Linux x86-64. It runs all 87 exact AD4 map
comparisons, the ligand-topology test, installed-source/provenance and CLI checks,
and release-tag rejection tests. The build job compiles the supplied AutoGrid
source offline as a validation step and runs its version command. The wheel
continues to ship the tested committed executable, not that host-specific build.
The auditwheel compatibility guard rejects wheels that require a stricter
platform or external libraries than their manylinux tag permits. It uses
auditwheel 6.8.2 and fails closed if the report format changes.

AmberTools-dependent receptor preprocessing, the optional CADDForge integration,
and GPU docking are separate external integration checks; the standard GitHub
runner does not provide those engines. They are not silently claimed as CI coverage.

```bash
python -m pytest --import-mode=importlib tests/test_caddforge_autogrid.py -k all_ad4_maps -q
python -m pytest --import-mode=importlib tests/ut/ligprep/test_ligand_topo.py tests/test_release_guard.py tests/test_release_smoke.py -q
```
