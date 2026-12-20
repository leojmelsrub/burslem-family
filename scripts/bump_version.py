#!/usr/bin/env python3
"""
Bump the cache-buster version across the site.

The version appears in three places that all need to move together:

  1. <link rel="stylesheet" href="/assets/style.css?v=N">  in every HTML file
  2. <script src="/assets/app.js?v=N">                     in every HTML file
  3. site/sw.js: CACHE_NAME = 'ss-site-vN'  AND  '/assets/...?v=N' entries

If any one of those drifts the service worker will hand out the wrong file or
keep stale assets, so they MUST stay in lock-step. This script reads the
current version from sw.js, increments it (or accepts an explicit number),
and rewrites all three.

Usage:
    python3 scripts/bump_version.py            # auto: current + 1
    python3 scripts/bump_version.py 200        # set explicit version
    python3 scripts/bump_version.py --show     # print current, no changes
"""

from __future__ import annotations

import argparse
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
SW = SITE / "sw.js"


def _read(path: Path) -> str:
    last_err: Exception | None = None
    for i in range(20):
        try:
            return path.read_text(encoding="utf-8")
        except OSError as e:
            last_err = e
            time.sleep(0.25 * (1 + i * 0.1))
    assert last_err is not None
    raise last_err


def _write(path: Path, data: str) -> None:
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


def current_version() -> int:
    """Read the current version from sw.js. That file is the single source of
    truth: every HTML file's ?v= must match its CACHE_NAME number."""
    text = _read(SW)
    m = re.search(r"ss-site-v(\d+)", text)
    if not m:
        sys.exit("could not find ss-site-vN in sw.js")
    return int(m.group(1))


def html_files() -> list[Path]:
    return sorted(SITE.glob("*.html")) + sorted((SITE / "posts").glob("*.html"))


def bump_html(path: Path, old: int, new: int) -> bool:
    text = _read(path)
    old_token = f"?v={old}"
    new_token = f"?v={new}"
    if old_token not in text:
        return False
    new_text = text.replace(old_token, new_token)
    if new_text == text:
        return False
    _write(path, new_text)
    return True


def bump_sw(old: int, new: int) -> bool:
    text = _read(SW)
    new_text = text.replace(f"ss-site-v{old}", f"ss-site-v{new}")
    new_text = new_text.replace(f"?v={old}", f"?v={new}")
    if new_text == text:
        return False
    _write(SW, new_text)
    return True


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("version", nargs="?", type=int,
                    help="Explicit new version. Default: current + 1.")
    ap.add_argument("--show", action="store_true",
                    help="Print current version and exit.")
    args = ap.parse_args()

    current = current_version()
    if args.show:
        print(f"current version: {current}")
        return 0

    new = args.version if args.version is not None else current + 1
    if new == current:
        print(f"already at v{current}, nothing to do.")
        return 0
    if new < current:
        print(f"WARNING: bumping DOWN from v{current} to v{new}")

    print(f"bumping v{current} -> v{new}")

    changed_html = 0
    for path in html_files():
        if bump_html(path, current, new):
            changed_html += 1
            print(f"  HTML  {path.relative_to(ROOT)}")

    if bump_sw(current, new):
        print(f"  SW    {SW.relative_to(ROOT)}")

    print(f"\nDone. Updated {changed_html} HTML files + sw.js.")
    print("Reminder: when deploying, the service worker will revalidate clients on next visit.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
