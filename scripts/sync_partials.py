#!/usr/bin/env python3
"""
Sync shared HTML blocks (nav header, menu, footer) across every page.

Source of truth lives in partials/<name>.html. Every site/*.html and
site/posts/*.html file should wrap the matching block with HTML comment
markers, e.g.:

    <!-- partial:nav-header -->...<!-- /partial:nav-header -->

This script does two things:

1. If a page already has the markers, the contents between them are
   replaced with whatever is in partials/<name>.html.

2. If a page does NOT yet have the markers (legacy first run), the
   script regex-matches the legacy block and rewrites it with markers
   plus the partial content.

Idempotent: running it twice in a row produces no further changes.

Usage:
    python3 scripts/sync_partials.py              # apply changes
    python3 scripts/sync_partials.py --check      # exit 1 if drift
"""

from __future__ import annotations

import argparse
import re
import sys
import time
from pathlib import Path


def _read_text(path: Path) -> str:
    """Read with retry. Mounted folders sometimes return EAGAIN/EDEADLK briefly."""
    last_err: Exception | None = None
    for i in range(20):
        try:
            return path.read_text(encoding="utf-8")
        except OSError as e:  # Errno 35 on macOS FUSE mounts
            last_err = e
            time.sleep(0.25 * (1 + i * 0.1))
    assert last_err is not None
    raise last_err


def _write_text(path: Path, data: str) -> None:
    last_err: Exception | None = None
    for i in range(20):
        try:
            path.write_text(data, encoding="utf-8")
            return
        except OSError as e:
            last_err = e
            time.sleep(0.25 * (1 + i * 0.1))
    assert last_err is not None
    raise last_err

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
PARTIALS = ROOT / "partials"

# name -> regex that matches the legacy (unwrapped) block in a page.
# Each pattern uses DOTALL + non-greedy so it stops at the first close.
LEGACY_PATTERNS: dict[str, re.Pattern[str]] = {
    "nav-header": re.compile(r'<header class="nav">.*?</header>', re.DOTALL),
    "nav-menu": re.compile(
        r'<div class="menu" id="site-menu" data-menu>.*?<div class="menu-scrim" data-menu-scrim></div>',
        re.DOTALL,
    ),
    "footer": re.compile(r'<footer class="footer">.*?</footer>', re.DOTALL),
}

# Order matters: header before menu before footer (top-to-bottom in the doc).
PARTIAL_ORDER = ["nav-header", "nav-menu", "footer"]


def wrapped_pattern(name: str) -> re.Pattern[str]:
    return re.compile(
        rf"<!-- partial:{re.escape(name)} -->.*?<!-- /partial:{re.escape(name)} -->",
        re.DOTALL,
    )


def render(name: str, body: str) -> str:
    return f"<!-- partial:{name} -->{body}<!-- /partial:{name} -->"


def html_files() -> list[Path]:
    files = sorted(SITE.glob("*.html")) + sorted((SITE / "posts").glob("*.html"))
    return files


def load_partials() -> dict[str, str]:
    out: dict[str, str] = {}
    for name in PARTIAL_ORDER:
        path = PARTIALS / f"{name}.html"
        if not path.exists():
            sys.exit(f"missing partial: {path}")
        # Strip a single trailing newline so the wrapped block stays compact.
        out[name] = _read_text(path).rstrip("\n")
    return out


def sync_file(path: Path, partials: dict[str, str]) -> tuple[str, list[str]]:
    """Returns (new_text, list_of_actions_taken)."""
    text = _read_text(path)
    actions: list[str] = []

    for name in PARTIAL_ORDER:
        body = partials[name]
        replacement = render(name, body)

        wrapped = wrapped_pattern(name)
        if f"<!-- partial:{name} -->" in text or f"<!-- /partial:{name} -->" in text:
            if (text.count(f"<!-- partial:{name} -->") != 1
                    or text.count(f"<!-- /partial:{name} -->") != 1 or not wrapped.search(text)):
                sys.exit(f"{path.name}: broken or duplicate markers for {name}")
            new_text, n = wrapped.subn(lambda _: replacement, text, count=1)
            if n and new_text != text:
                actions.append(f"updated {name}")
            text = new_text
            continue

        # No markers yet. Try to wrap the legacy block.
        legacy = LEGACY_PATTERNS[name]
        m = legacy.search(text)
        if not m:
            sys.exit(f"{path.name}: missing {name} block")
        text = text[: m.start()] + replacement + text[m.end():]
        actions.append(f"wrapped {name}")

    return text, actions


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true",
                    help="Exit 1 if any file would change. No writes.")
    args = ap.parse_args()

    partials = load_partials()
    files = html_files()
    drift = False

    for path in files:
        original = _read_text(path)
        new_text, actions = sync_file(path, partials)
        rel = path.relative_to(ROOT)
        if new_text != original:
            drift = True
            if args.check:
                print(f"DRIFT  {rel}: {', '.join(actions)}")
            else:
                _write_text(path, new_text)
                print(f"WROTE  {rel}: {', '.join(actions)}")

    if args.check and drift:
        print("\nDrift detected. Run: python3 scripts/sync_partials.py")
        return 1
    if not drift and not args.check:
        print("All files in sync.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
