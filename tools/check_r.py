#!/usr/bin/env python3
"""Run every R code block in site/**/*.qmd and report the ones that fail.

Each page runs in a fresh R session, with its blocks in page order, one
top-level expression at a time (as a student would run them in the
console). An error stops only that expression; later lines still run.

Reports, per page:
  ERROR    an expression raised an error, or a block failed to parse.
  WARNING  an R warning (e.g. "NaNs produced"), or a decimal in a code
           comment, e.g. `# 101.24`, that does not match any printed
           value on the page. Comments are hand-typed, and this is how
           wrong answers slip in. Read warnings before changing anything:
           some are expected (plotting over a domain edge) and some
           comment numbers are arithmetic, not output.

Exit code is 1 if any ERROR is reported, 0 otherwise (warnings don't fail).

Blocks that are SUPPOSED to fail are marked with an HTML comment on the
line just above the code fence. It is invisible on the rendered page:

  <!-- check-r: skip -->           don't run this block (fill-in templates
                                   like `a <- [your value]`, generic
                                   placeholders, code that can't parse)
  <!-- check-r: expect-error -->   run it, but its errors are expected
                                   (the page says "you will get an error",
                                   or it is a "BAD" example)

A Quarto chunk with `#| error: true` is treated as expect-error.
`install.packages()` lines are not run. A missing package is reported as
an ERROR: install it, then re-run.

Run:  uv run python tools/check_r.py                       # whole site
      uv run python tools/check_r.py site/class/class-12.qmd
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DRIVER = Path(__file__).resolve().with_suffix(".R")
FENCE = re.compile(r"^(\s*)```\s*(\{r[^}]*\}|r)\s*$")
CLOSE = re.compile(r"^\s*```\s*$")
MARKER = re.compile(r"<!--\s*check-r:\s*(skip|expect-error)\s*-->")
NUMBER = re.compile(r"(?<![\w.])-?\d+(?:\.\d+)?(?:e[-+]?\d+)?")


def extract_blocks(qmd: Path) -> list[dict]:
    """Return the page's R blocks: start line, code, mode (run/skip/expect-error)."""
    lines = qmd.read_text().split("\n")
    blocks, i = [], 0
    while i < len(lines):
        if FENCE.match(lines[i]):
            prev = next((lines[k] for k in range(i - 1, -1, -1) if lines[k].strip()), "")
            m = MARKER.search(prev)
            j, code, opts = i + 1, [], []
            while j < len(lines) and not CLOSE.match(lines[j]):
                (opts if lines[j].strip().startswith("#|") else code).append(lines[j])
                j += 1
            mode = m.group(1) if m else "run"
            if any(re.search(r"#\|\s*error:\s*true", o) for o in opts):
                mode = "expect-error"
            blocks.append({"line": i + 1, "code": textwrap.dedent("\n".join(code)), "mode": mode})
            i = j
        i += 1
    return blocks


def numbers(text: str) -> list[float]:
    out = []
    for t in NUMBER.findall(text):
        try:
            out.append(float(t))
        except ValueError:
            pass
    return out


def check_page(qmd: Path) -> tuple[list[str], list[str], int]:
    blocks = extract_blocks(qmd)
    run = [b for b in blocks if b["mode"] != "skip"]
    errors, warnings = [], []
    if not run:
        return errors, warnings, len(blocks)
    with tempfile.TemporaryDirectory() as tmp:
        for k, b in enumerate(run):
            Path(tmp, f"b{k:03d}.R").write_text(b["code"] + "\n")
        proc = subprocess.run(["Rscript", str(DRIVER), tmp], capture_output=True,
                              text=True, cwd=qmd.parent)
    events = [l.split("\t") for l in proc.stdout.splitlines() if l.startswith("@@\t")]
    if proc.returncode != 0 and not events:
        return [f"R failed to run the page\n{proc.stderr[-800:]}"], warnings, len(blocks)
    seen = []
    for _, block, kind, src, msg in (e[:5] for e in events if len(e) >= 5):
        b = run[int(block[1:])]
        if kind == "OUT":
            seen += numbers(msg)
            continue
        where = f"line {b['line']}: {msg[:200]}" + (f"\n      in:  {src[:160]}" if src else "")
        if kind in ("ERROR", "PARSE") and b["mode"] != "expect-error":
            errors.append(where)
        elif kind == "WARN":
            warnings.append(where)
    for b in run:
        for line in b["code"].split("\n"):
            if "#" not in line:
                continue
            comment = line[line.index("#") + 1:]
            for t in re.findall(r"(?<![\w.])-?\d+\.\d+(?:e[-+]?\d+)?", comment):
                mant, _, exp = t.partition("e")
                tol = 0.5 * 10 ** (-len(mant.split(".")[1]) + (int(exp) if exp else 0)) * 1.001
                x = float(t)
                if not any(abs(v - x) <= tol for v in seen):
                    warnings.append(f"line {b['line']}: comment says {t}, no printed value matches: #{comment.strip()[:100]}")
    return errors, warnings, len(blocks)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("pages", nargs="*", type=Path, help="qmd files (default: every page under site/)")
    args = ap.parse_args()
    if not shutil.which("Rscript"):
        sys.exit("Rscript not found. Install R (https://cran.r-project.org) and re-run.")
    pages = args.pages or sorted(p for p in (REPO / "site").rglob("*.qmd") if "_site" not in p.parts)
    pages = [p for p in pages if any(FENCE.match(l) for l in p.read_text().split("\n"))]
    total_err = total_warn = 0
    for p in pages:
        errors, warnings, n = check_page(p.resolve())
        total_err += len(errors)
        total_warn += len(warnings)
        status = "ok" if not errors else f"{len(errors)} error(s)"
        print(f"{os.path.relpath(p.resolve(), REPO)}  ({n} blocks): {status}" + (f", {len(warnings)} warning(s)" if warnings else ""))
        for e in errors:
            print(f"  ERROR   {e}")
        for w in warnings:
            print(f"  WARNING {w}")
    print(f"\n{len(pages)} pages, {total_err} error(s), {total_warn} warning(s)")
    return 1 if total_err else 0


if __name__ == "__main__":
    sys.exit(main())
