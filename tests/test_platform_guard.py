"""Check rejection of misleading portability claims before publication."""
from pathlib import Path
import runpy

import pytest

CHECK_REPORT = runpy.run_path(str(Path(__file__).parents[1] / "scripts/check_platform.py"))["check_report"]
WHEEL = Path("example-1.2.3-py3-none-manylinux_2_28_x86_64.whl")


@pytest.mark.parametrize("platform", ["manylinux_2_24_x86_64", "manylinux_2_28_x86_64"])
def test_compatible_wheel(platform: str) -> None:
    CHECK_REPORT(WHEEL, f'example is consistent with the following platform tag:\n"{platform}".')


@pytest.mark.parametrize("platform", ["linux_x86_64", "manylinux_2_38_x86_64"])
def test_incompatible_wheel_is_rejected(platform: str) -> None:
    with pytest.raises(ValueError):
        CHECK_REPORT(WHEEL, f'example is consistent with the following platform tag: "{platform}".')


def test_unrecognized_report_fails_closed() -> None:
    with pytest.raises(ValueError):
        CHECK_REPORT(WHEEL, "Unrecognized audit output")
