---
name: answer-comments-from-real-output
description: A result written in a code comment (or solution text) must be copied from real R/Mathematica output, never typed from memory or by hand; run the page through tools/check_r.py or tools/check_mathematica.py after editing it
version: 1.0
author: Claude + Chaz
license: MIT
metadata:
  date_learned: 2026-11-30
  context: Brain Gains audit and answer-verification pass, PRs #32-#60
  trigger: Running the Class 42 solution code through the Mathematica kernel exposed four wrong answers students could see
  session: m119-site answer verification
---

# Lesson: Answers in Comments Come From Real Output

## What Happened

Solution blocks on this site show code with the answer typed into a comment, e.g. `(* E[X²] = 31.25 *)` or `# Approximately 99.59%`. Nobody had run most of that code. When it was run (2026-11-30), it exposed wrong answers that students could see:

- **Class 42:** Var = 6.25 (really 12.5), P(X≤2) = 58/225 (really 56/225), 95th percentile = 2.32 (really 11.65), P(−3<X<3) = 0.38 (really 0.36).
- **Class 12 "Using a model":** 4 of 5 answers wrong. One of them, "f₃ = 90% at 2046 hours", came from a `uniroot` call that actually errors, because f₃ never drops below 100.
- **Class 11:** the uniroot comment said 12.64 (really 10.787). The ACT answers on the Class 42 page and in `common-errors.qmd` were also off.
- **Code that never ran:** `NSolve[NIntegrate[...]]` in three places, `p(7)` on a vector, `f(4)` before `f` existed, blank coefficient templates inside solutions.

The same mistake happened while writing the fixes. Typed comments disagreed with R's actual output three times: 440.88953 vs 440.88946, −2.1215000 vs −2.1215004, and a `==` check that is `FALSE` because of rounding (the fix was `all.equal`). A decimal also went into a comment that the code never printed. Each was caught only because the code was run before merging.

## The Rule

**A number in a code comment or a solution is copied from output, never typed.** If you can't run the code, don't write the result.

- Compute first, in the real tool: `Rscript`, or the Mathematica kernel at `/Applications/Mathematica.app/Contents/MacOS/WolframKernel` (the bare `wolframscript` points at an unactivated app).
- Paste the printed value into the comment exactly. For a decimal stated in prose, add a line that prints it, like `N[...]`, so the checker can match it.
- Run the page's code **in page order**, the way a student does. Later blocks reuse names (`f`, `x`, `sol`) from earlier ones, and many bugs only show up that way.

## How to Apply It

After editing any code block or its answer comments:

```
uv run python tools/check_mathematica.py site/class/class-NN.qmd
uv run python tools/check_r.py site/class/class-NN.qmd
```

- An **ERROR** (failing code) blocks the merge: fix it.
- A **WARNING** about a comment number means a stated value isn't in the output. Read it: either the comment is wrong, or it's arithmetic or prose (e.g. `37.5 - 25 = 12.5`) and can stay.
- A block that is **meant** to fail, such as a BAD example, a fill-in template, or "you will get an error", gets a hidden marker on the line above its fence. Mark it rather than "fixing" it:
  - Mathematica: `<!-- check-mathematica: skip -->` or `<!-- check-mathematica: allow Msg::tag -->`
  - R: `<!-- check-r: skip -->` or `<!-- check-r: expect-error -->`

## Why It Matters

A wrong answer key does more damage than a missing one. A student who gets 12.5 and sees 6.25 decides they're wrong. The comment looks authoritative, and nothing on the page signals that it was never checked.

## Aligns With

- **Genchi Gembutsu (go and see):** run the code; don't trust the comment.
- **Jidoka (stop on defect):** a checker error blocks the merge.
- **Poka-yoke (mistake-proofing):** the two checkers make "typed, never run" detectable instead of relying on care.
- [comprehensive-scan-first](comprehensive-scan-first.md): once one wrong answer turned up, the whole site was checked, not just the reported page.

## Success Criteria

This lesson is learned when:
- Every new solution's comments match a fresh run of its code.
- Both checkers report 0 errors on every page touched by a PR, and the PR says so.
- No student-facing answer has to be corrected after the fact for a value that running the code would have caught.
