#!/usr/bin/env python3
"""Run every Mathematica code block in site/**/*.qmd through the local kernel.

Each page runs in a fresh kernel, with its blocks in page order, so a later
block can use what an earlier one defined (as it would for a student). For
every top-level expression it records the result and any messages.

Reports, per page:
  ERROR    an expression raised a message, failed, timed out, or came back
           unevaluated from a solver (Solve, NSolve, Integrate, ...).
  WARNING  a decimal in a code comment, e.g. (* E[X] = 31.25 *), that does
           not match any result on the page. Comments are hand-typed, and
           this is how wrong answers slip in. Some warnings are arithmetic
           written in the comment, so read them before changing anything.

Exit code is 1 if any ERROR is reported, 0 otherwise (warnings don't fail).

Blocks that are SUPPOSED to fail (a "BAD" example, a generic template) are
marked with an HTML comment on the line just above the code fence. It is
invisible on the rendered page:

  <!-- check-mathematica: skip -->                    don't run this block
  <!-- check-mathematica: allow Solve::inex -->       these messages are expected
                                                      (space-separated; other
                                                      messages still fail)

Needs a licensed Mathematica / Wolfram desktop install. The kernel is found
via $MATHEMATICA_KERNEL, else /Applications/{Mathematica,Wolfram}.app; an
unactivated kernel is skipped.

Run:  uv run python tools/check_mathematica.py                 # whole site
      uv run python tools/check_mathematica.py site/class/class-42.qmd
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DRIVER = Path(__file__).resolve().with_suffix(".wl")
KERNEL_CANDIDATES = [
    "/Applications/Mathematica.app/Contents/MacOS/WolframKernel",
    "/Applications/Wolfram.app/Contents/MacOS/WolframKernel",
]
# Messages that never mean the code is wrong.
ALWAYS_ALLOWED = {
    "General::stop",  # "further output of X will be suppressed"; X is reported on its own
    "Solve::ratnz",   # Solve converted decimals to exact numbers; the answer is fine
}
SOLVERS = {
    "Solve", "NSolve", "FindRoot", "Integrate", "NIntegrate", "DSolve", "Limit",
    "Maximize", "Minimize", "NMaximize", "NMinimize", "Reduce", "FindMaximum",
    "FindMinimum", "D", "Sum", "NSum",
}
FENCE = re.compile(r"^(\s*)```\s*\{?\.?(mathematica|wolfram)\b")
MARKER = re.compile(r"<!--\s*check-mathematica:\s*(skip|allow\s+[^>]*?)\s*-->")
NUMBER = re.compile(r"(?<![\w.])-?\d+(?:\.\d+)?(?:\*\^-?\d+)?(?:/\d+)?")


def find_kernel() -> str:
    candidates = [os.environ["MATHEMATICA_KERNEL"]] if "MATHEMATICA_KERNEL" in os.environ else KERNEL_CANDIDATES
    for k in candidates:
        if not Path(k).exists():
            continue
        try:
            probe = subprocess.run([k, "-noprompt", "-run", "Print[6*7]; Exit[]"],
                                   capture_output=True, text=True, timeout=120)
        except subprocess.TimeoutExpired:
            continue
        if "42" in probe.stdout and "activate" not in probe.stdout.lower():
            return k
    sys.exit("No activated Mathematica/Wolfram kernel found. Set MATHEMATICA_KERNEL "
             "to the path of a licensed WolframKernel.")


def extract_blocks(qmd: Path) -> list[dict]:
    """Return the page's Mathematica blocks: start line, code, marker."""
    lines = qmd.read_text().split("\n")
    blocks, i = [], 0
    while i < len(lines):
        if FENCE.match(lines[i]):
            prev = next((lines[j] for j in range(i - 1, -1, -1) if lines[j].strip()), "")
            m = MARKER.search(prev)
            j, code = i + 1, []
            while j < len(lines) and not re.match(r"^\s*```\s*$", lines[j]):
                if not lines[j].strip().startswith("#|"):
                    code.append(lines[j])
                j += 1
            skip = bool(m) and m.group(1) == "skip"
            allow = set(m.group(1).split()[1:]) if m and not skip else set()
            blocks.append({"line": i + 1, "code": textwrap.dedent("\n".join(code)),
                           "skip": skip, "allow": allow})
            i = j
        i += 1
    return blocks


def numbers(text: str) -> list[float]:
    out = []
    for t in NUMBER.findall(text):
        try:
            a, _, b = t.partition("/")
            out.append(float(a.replace("*^", "e")) / (float(b) if b else 1.0))
        except ValueError:
            pass
    return out


def check_page(kernel: str, qmd: Path, timeout: int) -> tuple[list[str], list[str], int]:
    blocks = extract_blocks(qmd)
    run = [b for b in blocks if not b["skip"]]
    errors, warnings = [], []
    if not run:
        return errors, warnings, len(blocks)
    with tempfile.TemporaryDirectory() as tmp:
        for k, b in enumerate(run):
            Path(tmp, f"b{k:03d}.wl").write_text(b["code"] + "\n")
        proc = subprocess.run([kernel, "-script", str(DRIVER), str(timeout), tmp],
                              capture_output=True, text=True)
        out = Path(tmp, "results.json")
        if not out.exists() or not out.read_text().strip():
            return [f"kernel produced no results\n{proc.stdout[-800:]}{proc.stderr[-800:]}"], warnings, len(blocks)
        results = json.loads(out.read_text())
    seen = []
    for r in results:
        b = run[int(r["block"][1:])]
        seen += numbers(r["result"])
        msgs = [m for m in r["msgs"] if m not in ALWAYS_ALLOWED | b["allow"]]
        failed = r["head"] in ("$Failed", "$TimedOut", "$Aborted") or r["result"] in ("$Failed", "$TimedOut")
        unevaluated = r["head"] in SOLVERS and not r["msgs"]
        if msgs or failed or unevaluated:
            why = ", ".join(msgs) or ("failed" if failed else "returned unevaluated")
            expr = r["input"].removeprefix("HoldComplete[").removesuffix("]")
            errors.append(f"line {b['line']}: {why}\n      in:  {expr[:200]}\n      out: {r['result'][:200]}")
    for b in run:
        for comment in re.findall(r"\(\*(.*?)\*\)", b["code"], re.S):
            for t in re.findall(r"(?<![\w.])-?\d+\.\d+", comment):
                tol = 0.5 * 10 ** -len(t.split(".")[1]) * 1.001
                x = float(t)
                if not any(abs(v - x) <= tol or abs(100 * v - x) <= tol for v in seen):
                    warnings.append(f"line {b['line']}: comment says {t}, no result matches: (*{comment.strip()[:100]}*)")
    return errors, warnings, len(blocks)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("pages", nargs="*", type=Path, help="qmd files (default: every page under site/)")
    ap.add_argument("--timeout", type=int, default=90, help="seconds per expression (default 90)")
    args = ap.parse_args()
    pages = args.pages or sorted(p for p in (REPO / "site").rglob("*.qmd") if "_site" not in p.parts)
    pages = [p for p in pages if any(FENCE.match(l) for l in p.read_text().split("\n"))]
    kernel = find_kernel()
    print(f"kernel: {kernel}\n")
    total_err = total_warn = 0
    for p in pages:
        errors, warnings, n = check_page(kernel, p.resolve(), args.timeout)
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
