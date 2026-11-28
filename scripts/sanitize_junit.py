"""Strip machine-identifying attributes from the pytest JUnit report."""

from __future__ import annotations

import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
JUNIT = ROOT / "docs" / "checks" / "junit.xml"
ATTRS = ("hostname", "timestamp")


def main() -> int:
    if not JUNIT.exists():
        print("junit.xml not found, nothing to sanitize")
        return 0
    text = JUNIT.read_text(encoding="utf-8")
    for attr in ATTRS:
        text = re.sub(rf'\s{attr}="[^"]*"', "", text)
    text = re.sub(r"\s(file|line)=\"[^\"]*\"", "", text)
    JUNIT.write_text(text, encoding="utf-8")
    removed = ", ".join(ATTRS)
    print(f"sanitized {JUNIT.name}: removed {removed} and local paths")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
