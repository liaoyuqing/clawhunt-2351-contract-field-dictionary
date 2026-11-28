"""Replace machine-specific absolute paths in the evidence logs with placeholders."""

from __future__ import annotations

import os
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
CHECK_DIR = ROOT / "docs" / "checks"
TARGETS = ("pytest.log", "build.log", "junit.xml")


def placeholders() -> list[tuple[str, str]]:
    home = os.environ.get("USERPROFILE") or os.environ.get("HOME") or ""
    pairs = [(str(ROOT).replace("\\", "\\"), "<repo-root>")]
    pairs.append((str(ROOT), "<repo-root>"))
    if home:
        pairs.append((home.replace("\\", "\\"), "<home>"))
        pairs.append((home, "<home>"))
    return pairs


def scrub(text: str) -> str:
    for needle, repl in placeholders():
        if needle:
            text = text.replace(needle, repl)
    # any remaining Windows absolute path is machine-specific
    text = re.sub(r"[A-Za-z]:\\[^\s\"\']*", "<local-path>", text)
    return text


def main() -> int:
    changed = 0
    for name in TARGETS:
        path = CHECK_DIR / name
        if not path.exists():
            continue
        original = path.read_text(encoding="utf-8", errors="replace")
        cleaned = scrub(original)
        if cleaned != original:
            path.write_text(cleaned, encoding="utf-8")
            changed += 1
    print(f"sanitized {changed} file(s) in docs/checks")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
