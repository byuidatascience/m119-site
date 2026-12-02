#!/usr/bin/env python3
"""Find math on the rendered site that MathJax cannot display.

Loads each page's rendered HTML (site/_site/...) in headless Chrome, lets
MathJax typeset it, and reports, per page:
  UNDEFINED  an unknown command, e.g. \\fracc or a missing custom macro.
             MathJax shows it to students as red text.
  SYNTAX     a formula MathJax could not parse (e.g. an unbalanced brace),
             left on the page as raw TeX.
Each is reported with the formula's TeX and, where it can be found, the
line in the .qmd.

This checks rendered output, so render first (`cd site && quarto render`, or
`quarto render <page>` for one page). A page whose .qmd is newer than its
HTML is reported as STALE rather than checked. MathJax loads from a CDN, so
this needs a network connection; a page where MathJax did not run is
reported as NO-MATHJAX instead of passing.

It does not catch typos that render without an error, such as `{partial`
(shows the word "partial") or a wrong exponent. See .claude/knowledge/quarto.md.

Exit code is 1 if anything is reported, 0 otherwise.

Needs Google Chrome or Chromium. Set CHROME=/path/to/chrome if it is not in
the usual place.

Run:  uv run python tools/check_mathjax.py                       # whole site
      uv run python tools/check_mathjax.py site/class/class-27.qmd
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

from bs4 import BeautifulSoup

REPO = Path(__file__).resolve().parent.parent
SITE = REPO / "site"
OUT = SITE / "_site"
SKIP_DIRS = {"_site", "assets", "m119-docs", ".quarto", "_freeze"}


def find_chrome() -> str | None:
    candidates = [
        os.environ.get("CHROME"),
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        shutil.which("google-chrome"),
        shutil.which("chromium"),
        shutil.which("chromium-browser"),
    ]
    return next((c for c in candidates if c and Path(c).exists()), None)


def source_line(qmd: Path, needle: str) -> int | None:
    """First .qmd line containing needle (a macro name or a slice of the formula)."""
    needle = needle.strip()
    if not needle:
        return None
    for n, line in enumerate(qmd.read_text().split("\n"), 1):
        if needle in line:
            return n
    return None


def check_page(chrome: str, qmd: Path, html: Path) -> tuple[list[str], int]:
    """Return (problems, number of formulas) for one rendered page."""
    original = [s.get_text() for s in BeautifulSoup(html.read_text(), "html.parser").find_all("span", class_="math")]
    if not original:
        return [], 0
    dom = subprocess.run(
        [chrome, "--headless=new", "--disable-gpu", "--virtual-time-budget=15000", "--dump-dom", html.as_uri()],
        capture_output=True, text=True, timeout=180,
    ).stdout
    spans = BeautifulSoup(dom, "html.parser").find_all("span", class_="math")
    if not any(s.find("mjx-container") for s in spans):
        return ["NO-MATHJAX  MathJax did not run on this page (offline, or the page failed to load)"], len(original)
    problems = []
    same_order = len(spans) == len(original)
    for i, span in enumerate(spans):
        tex = original[i] if same_order else span.get_text()
        body = " ".join(tex.split())
        container = span.find("mjx-container")
        if container is None:
            core = body.strip("\\()[] ")[:30]
            ln = source_line(qmd, core)
            problems.append(f"SYNTAX     {'line ' + str(ln) + ': ' if ln else ''}{body[:150]}")
            continue
        for red in container.find_all("mtext", attrs={"mathcolor": "red"}):
            name = red.get_text()
            ln = source_line(qmd, name)
            problems.append(f"UNDEFINED  {'line ' + str(ln) + ': ' if ln else ''}{name} in {body[:120]}")
    return problems, len(original)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("pages", nargs="*", type=Path, help="qmd files (default: every page under site/)")
    args = ap.parse_args()
    chrome = find_chrome()
    if not chrome:
        sys.exit("Chrome/Chromium not found. Install Google Chrome, or set CHROME=/path/to/chrome.")
    pages = args.pages or sorted(p for p in SITE.rglob("*.qmd") if not SKIP_DIRS & set(p.relative_to(SITE).parts))
    total = checked = 0
    for p in pages:
        qmd = p.resolve()
        rel = os.path.relpath(qmd, REPO)
        if not qmd.read_text().strip() or "$" not in qmd.read_text():
            continue  # no math on the page
        html = OUT / qmd.relative_to(SITE).with_suffix(".html")
        if not html.exists():
            print(f"{rel}: STALE  no rendered HTML; run `quarto render` in site/ first")
            total += 1
            continue
        if html.stat().st_mtime < qmd.stat().st_mtime:
            print(f"{rel}: STALE  the .qmd is newer than its HTML; re-render it first")
            total += 1
            continue
        problems, n = check_page(chrome, qmd, html)
        if n == 0:
            continue
        checked += 1
        total += len(problems)
        print(f"{rel}  ({n} formulas): " + ("ok" if not problems else f"{len(problems)} problem(s)"))
        for prob in problems:
            print(f"  {prob}")
    print(f"\n{checked} pages with math checked, {total} problem(s)")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
