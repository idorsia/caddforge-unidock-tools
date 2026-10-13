"""Fail publication if auditwheel finds a stricter platform than the wheel claims."""
from __future__ import annotations

import argparse
from pathlib import Path
import re
import subprocess
import sys

from packaging.utils import parse_wheel_filename


def platform_version(tag: str) -> tuple[int, int]:
    match = re.fullmatch(r"manylinux_(\d+)_(\d+)_x86_64", tag)
    if match is None:
        raise ValueError(f"Unsupported portable platform: {tag}")
    return int(match[1]), int(match[2])


def check_report(wheel: Path, report: str) -> None:
    """Use auditwheel's overall policy, which includes external-library constraints."""
    _, _, _, tags = parse_wheel_filename(wheel.name)
    declared = {tag.platform for tag in tags}
    if len(declared) != 1:
        raise ValueError("Expected exactly one wheel platform")
    tag = declared.pop()
    match = re.search(r'is\s+consistent\s+with\s+the\s+following\s+platform\s+tag:\s*"([^"]+)"', report)
    if match is None:
        raise ValueError("Could not identify auditwheel's overall compatibility policy")
    if platform_version(match[1]) > platform_version(tag):
        raise ValueError(f"Wheel claims {tag}, but auditwheel requires {match[1]}")
    print(f"Verified {tag}; auditwheel minimum: {match[1]}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheel", type=Path)
    args = parser.parse_args()
    result = subprocess.run([sys.executable, "-m", "auditwheel", "show", str(args.wheel)],
                            check=True, capture_output=True, text=True)
    report = result.stdout + result.stderr
    print(report, end="")
    check_report(args.wheel, report)
