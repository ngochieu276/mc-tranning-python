from pathlib import Path
import sys

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
TESTS_DIR = Path(__file__).resolve().parent / "test"


def get_test_files() -> list[str]:
    if str(PROJECT_ROOT) not in sys.path:
        sys.path.insert(0, str(PROJECT_ROOT))

    return [
        str(test_file)
        for test_file in sorted(TESTS_DIR.glob("*.py"))
        if not test_file.name.startswith("_")
    ]


def main() -> int:
    test_files = get_test_files()
    return pytest.main(["-vv", *test_files])


if __name__ == "__main__":
    raise SystemExit(main())
