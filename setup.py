"""Package a platform-specific executable and its complete corresponding source."""
from __future__ import annotations

from pathlib import Path

from setuptools import setup
from setuptools.dist import Distribution
from setuptools.command.bdist_wheel import bdist_wheel


class BinaryDistribution(Distribution):
    """Install Python modules and the native executable into platform libraries."""

    def has_ext_modules(self) -> bool:
        return True


class PlatformWheel(bdist_wheel):
    def finalize_options(self) -> None:
        super().finalize_options()
        self.root_is_pure = False

    def get_tag(self) -> tuple[str, str, str]:
        return "py3", "none", "manylinux_2_28_x86_64"


vendor = Path("vendor/autogrid")
data_files = {}
for path in sorted(vendor.rglob("*")):
    if path.is_file() and "__pycache__" not in path.parts:
        relative = path.parent.relative_to(vendor)
        target = (Path("share/caddforge-unidock-tools/autogrid") / relative).as_posix()
        data_files.setdefault(target, []).append(path.as_posix())

setup(distclass=BinaryDistribution, cmdclass={"bdist_wheel": PlatformWheel},
      data_files=list(data_files.items()))
