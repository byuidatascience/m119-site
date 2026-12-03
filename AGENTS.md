---
name: m119-site-agents
description: AGENTS.md for the m119-site repo — published Quarto course site for Math 119 (BYU-Idaho). Agent loop, working style, knowledge index, handoff-doc recognition, and learning-loop rules.
version: "0.1"
author: chaz-clark
license: MIT
metadata:
  repo: m119-site
  spec-source: Make-AI-Agents/make_AGENTS
---

# m119-site

<!-- canvas-toolbox:grading-protocol-pointer -->

## ⚠️ Using canvas-toolbox — constitution + skills

This course uses **canvas-toolbox**. Its always-on rules — FERPA discipline, the
Canvas-write safety doctrine + the `grade_guardian` hook, and behavioral principles —
live in **`canvas-toolbox/AGENTS.md`** (the constitution). Read it. Mode-specific
procedure lives in **operating-mode skills** under `.claude/skills/`: `grading`,
`course-build`, `audit`, `accommodations`, `ferpa-deid`, `title-iv`, `voicing`,
`improve`. Load the skill that matches your task.

**Grading is HG-5 — the instructor decides.** AI grading is decision support, not
autonomy: grade → **show the feedback in chat** → `grader_push.py --mark-reviewed --yes`
→ `--update --yes`. `--yes` is honored (no terminal — never send faculty to a shell), but
the `grade_guardian` hook fires an in-chat **permission pop-up** at BOTH the review and
the grade update (#264/#265): the instructor clicks to approve — an agent cannot skip it or
self-attest. When a gate blocks you, get the human — never stack `--force`/`--regrade`
to route around it, and never hand-write a Canvas write (the `grade_guardian` hook
blocks that at create/edit/run).

**The Canvas token may not be in `.env` — that is normal, not a misconfiguration.**
Credentials resolve in this order: environment variable → this repo's `.env` →
**`~/.canvas/config`** (one file, all courses — Canvas expires tokens every 29 days,
so it is rotated in ONE place). A `.env` with no `CANVAS_API_TOKEN` is the *expected*
state on a multi-course machine. **Never conclude "token missing" by reading `.env`,
and never add a token back into it** — a real value there shadows the global file and
silently reinstates the stale-copy problem the consolidation removed. To check whether
Canvas is reachable, run
`uv run --project canvas-toolbox python canvas-toolbox/lib/tools/cb_update.py` and read
its `token check:` line; don't inspect files. (`--project` matters: a bare `uv run`
from the course root can miss the toolkit's `python-dotenv`, never read `.env`, and
report `no-dotenv`/`no-token` for a token that is fine.)
- `valid` — works.
- `REJECTED` — Canvas answered and refused the token. Most often it just needs
  **accepting** in Canvas → Account → Settings — it is listed as active the whole time
  it doesn't work.
- `unreachable` — the request never reached Canvas (offline, DNS, timeout, or a
  sandbox with network disabled). **This is NOT a token problem** — don't tell the
  instructor to replace the token. On Codex for Windows the default permission
  profile has no network; see
  `canvas-toolbox/lib/agents/knowledge/learned/2026-10-27_codex-windows-network-and-uv-cache.md`.

**Writing an ad-hoc script or running a course-local `tools/*.py`?** Load credentials
the way the toolkit does — do NOT read `.env` yourself and do NOT assume `os.environ`
is already populated:

```python
import sys; sys.path.insert(0, "canvas-toolbox/lib/tools")
from _env_loader import load_env; load_env()   # env → .env → ~/.canvas/config
```

From a shell, `source ~/.canvas/config` also works (the file uses `export`).
`env | grep CANVAS` showing only `CANVAS_BASE_URL`/`CANVAS_COURSE_ID` is normal — the
token is not exported into your session and its absence there proves nothing.

**Updating the toolkit — run ONE command, don't improvise git.** When the instructor
says any of these (all mean the same thing):
"update cb", "git pull cb", "pull cb", "update canvas-toolbox", "pull canvas-toolbox",
"update the toolkit", "refresh cb", "upgrade canvas-toolbox", "sync the toolkit",
"get the latest cb" — run exactly:
`uv run --project canvas-toolbox python canvas-toolbox/lib/tools/cb_update.py --pull --apply`. That pulls the
**vendored** toolkit in the right place and activates skills + heals this pointer. Do
**NOT** `cd` into a repo and `git pull` by hand — that pulls the wrong repo (the
course folder's own git repository, or the toolkit dev clone) instead of *this* course's vendored copy.

<!-- /canvas-toolbox:grading-protocol-pointer -->


Published Quarto course site for **Math 119 — Applied Calculus for Data Analysis** at BYU-Idaho. Renders to `site/_site/` and is deployed to GitHub Pages.

## Project Purpose

**This is**:
- The student-facing course website for Math 119 (BYU-Idaho).
- A Quarto site (`site/_quarto.yml`) whose content lives in `.qmd` files under `site/class/`, `site/flex/`, `site/definitions/`, plus `site/index.qmd` and `site/schedule.qmd`.
- The publish/delivery side of the m119 pipeline. Content is produced upstream (PMWiki + converter scripts in the sibling `m119-master` repo) and lands here as rendered Quarto pages.
- Deployed via GitHub Actions (`.github/workflows/publish.yml`); the `daily_update.yml` workflow refreshes the "today" pointer (`site/_today.qmd`) for the front page.

**This is NOT**:
- The source/authoring side. PMWiki sync, RMarkdown→Quarto conversion, and schedule generation live in `m119-master` — do not run those tools from here.
- A Canvas LMS integration. Canvas course content (assignments, quizzes, modules) is managed elsewhere; this repo is the public web companion only.
- A Python application. The `pyproject.toml`/`uv.lock` are scaffold residue from the upstream canvas-toolbox drop. The one **exception** is `tools/generate_schedule.py`, which is actively load-bearing (invoked daily by `.github/workflows/daily_update.yml` to refresh `site/_today.qmd`). Its canonical authoring lives upstream in m119-master per the schedule-ownership rule below — the copy here is a mirror, and edits made here should be back-propagated upstream. The active surface is `site/` plus that one script plus `.github/workflows/`.
- A place for student PII or gradebook data.

**Audience**:
- Math 119 students (consumers of the published site).
- The instructor (Chaz) editing class/flex/definition pages locally and pushing.
- LLM agents helping with content edits, Quarto config tweaks, or diagnosing render/publish issues.

## Structure

```
m119-site/
├── site/                              # The Quarto site — the active surface of this repo
│   ├── _quarto.yml                    # Site config: title, navbar, theme, MathJax, freeze
│   ├── index.qmd                      # Front page (includes _today.qmd)
│   ├── _today.qmd                     # Auto-generated "today" pointer (do not hand-edit)
│   ├── schedule.qmd                   # Full week-by-week schedule table
│   ├── schedule_full.json             # Structured schedule data
│   ├── styles.css                     # Site CSS
│   ├── class/                         # class-1.qmd ... class-46.qmd (+ class-43b.qmd)
│   ├── flex/                          # flex-1.qmd ... flex-6.qmd
│   ├── definitions/                   # ~16 definition pages (ConditionalProbability, Logarithm, ...)
│   ├── assets/
│   │   ├── docs/                      # PDFs (derivative rules, second-derivative test, ...)
│   │   └── uploads/                   # Class/, Main/, Prep/, Schedule/ — images and media
│   └── _site/                         # Rendered HTML output (gitignored, regenerated by Quarto)
├── .github/workflows/
│   ├── publish.yml                    # Quarto render + GitHub Pages deploy
│   └── daily_update.yml               # Refresh _today.qmd pointer (runs tools/generate_schedule.py)
├── tools/
│   └── generate_schedule.py           # Live schedule generator; mirror of upstream m119-master copy
├── knowledge/                         # Discipline files (this AGENTS.md points here)
│   ├── behavioral_discipline.md
│   └── behavioral_discipline.json
├── handoffs/                          # In-tree handoff documents (per handoff repo CONVENTION v0.1)
├── .claude/knowledge/                 # Project-specific knowledge files (load on demand; see Knowledge Index)
├── schedule_config.yml                # Schedule input consumed by tools/generate_schedule.py (mirror of m119-master)
├── schedule_visual.md                 # Rendered schedule preview
├── pyproject.toml / uv.lock           # Python env spec (dependencies trimmed; canvas-toolbox residue cleaned)
└── README.md                          # Project README — points readers at FACULTY.md for content edits
                                       #    and at this AGENTS.md for non-trivial work / agent context.
```

Note: `gh-issues-agent/`, `handoff/`, `canvas-toolbox/`, and `course_ref/` may appear at the root as untracked sibling clones (the `.gitignore` lists them). They are NOT part of m119-site — they're separate repos cloned alongside for convenience. When in doubt about a top-level directory, check whether it's tracked by git before treating it as part of this repo. The previous canvas-toolbox-derived `tools/` (15 unused scripts: `canvas_sync.py`, `pmwiki_to_quarto.py`, `course_mirror.py`, `after_class_*.py`, etc.) and `agents/` (20 v3.1 agent files) directories were removed in the cleanup that landed alongside the AGENTS.md adoption — see git history if you need to recover one.

## Working Style

This project follows the behavioral discipline defined in `knowledge/behavioral_discipline.md` (co-located in this repo at the canonical path). **Read that file before doing non-trivial work in this repo.**

The four no-override principles — **P-001 Read Before Claiming, P-003 Stop on Defect, P-007 Pull Don't Push, P-010 Respect Intent** — apply unconditionally; the other six (P-002, P-004, P-005, P-006, P-008, P-009) have documented override conditions in the discipline file.

**Project-specific rules**:
- **Quarto, not Jupyter, not RMarkdown.** Pages are `.qmd`. Quarto is the renderer. Don't introduce alternative formats here.
- **`_today.qmd` is auto-generated.** Do not hand-edit it — it's regenerated by the `daily_update.yml` workflow (and originally by `tools/generate_schedule.py` in the m119-master pipeline). Hand edits will be overwritten.
- **`site/_site/` is build output.** Do not commit it; do not hand-edit it. Let Quarto regenerate it.
- **Schedule ownership lives upstream.** `schedule.qmd`, `schedule_config.yml`, `schedule_full.json`, and `_today.qmd` are produced by the m119-master pipeline; `tools/generate_schedule.py` here is a mirror copy that CI runs daily. The intended workflow: edit the schedule config in m119-master, sync downstream. If you edit `schedule_config.yml` or `tools/generate_schedule.py` here directly (because m119-master isn't open in front of you), **back-propagate the change to m119-master afterwards** so the two don't drift.
- **No Sunday due dates.** BYU-Idaho hard rule — applies to anything date-bearing on this site (schedule entries, assignment references, "next class" pointers). If you see one, flag it.
- **For content edits, point faculty at [FACULTY.md](FACULTY.md); for non-trivial work, point at this AGENTS.md.** The root `README.md` is now a thin pointer to both — don't expand it into a project explainer.
- **Render locally before pushing.** `cd site && quarto render` to validate. CI also renders, but catching errors locally is cheaper than red CI runs.

## Handoff document recognition

This repo participates in the cross-repo `handoff` convention (canonical spec: [`handoff/CONVENTION.md`](https://github.com/chaz-clark/handoff/blob/main/CONVENTION.md)). When operating in this repo, treat the following file patterns as **handoff documents** — structured artifacts with a lifecycle, NOT prose conversation:

| Path pattern | What it is |
|---|---|
| `handoffs/HANDOFF_<topic>.md` | Outgoing `request`-direction handoff (canonical copy; dropped into producer's root after authoring) |
| `handoffs/<YYYY-MM-DD>_<topic>.md` | Incoming `deliver`-direction handoff (canonical consumer record) |
| `<CONSUMER>_HANDOFF_<topic>.md` at repo root | Incoming `request`-direction handoff dropped by another consumer for us to apply |
| `<PRODUCER>_DELIVERS_<topic>.md` at repo root | Visibility copy of an incoming `deliver` handoff (canonical is in `handoffs/`) |
| `handoffs/parkinglot.md` | `internal` handoff — near-term parked ideas ("good idea, busy now"); deferred by design |
| `handoffs/long-term-parking.md` | `internal` handoff — far/someday parked ideas (evidence-gated, pie-in-the-sky); deferred by design |

### Seven rules for handling a handoff document

1. **Read the metadata header first.** Every handoff opens with bold-labeled fields: `Date`, `Author`, `Direction`, `Status`, `Origin`, `Origin-Commit`, `Topic`. Optional: `Sensitivity`, `Companions`. If any required field is missing, STOP and ask the human user.

2. **Act only on `Status: delivered`.** Skip `draft` (not ready), `applying` (someone else is on it), and `applied` / `archived` / `superseded` (done or moot). If `Sensitivity: restricted` or `internal-only`, escalate to the human before any cross-repo action.

3. **Surface before applying.** Summarize the handoff's request or delivery to the human user — what's being asked, what files/repos are affected, what the apply step would change. Get per-decision approval. The convention is per-proposal-approval, not bulk auto-apply.

4. **Update Status on apply.** After committing the change the handoff requests, edit the handoff doc: set `Status: applied`. Add a `## Lifecycle marker` entry with the apply date (and optionally the commit hash). The handoff doc is mutable in place — there's no side channel for state.

5. **STOP on missing referenced artifacts.** If the handoff names files, commits, agents, or paths that don't exist locally, halt and ask the human. Do not infer; do not fabricate. The handoff's `Origin-Commit` field is your traceability anchor — clone the authoring repo at that SHA if you need to verify referenced state.

6. **Before authoring an outbound handoff**, read the target producer's `REPO_CARD.md` if it exists at the producer's root. Confirm:
   - `Status: accepting` (not `freeze` or `archived`).
   - Your intended handoff type is in `Accepts-handoff-types`.
   - Drop at the path named in `Drop-location` (default `./` = repo root).

   If no `REPO_CARD.md` exists at the target, default to dropping at the producer's repo root for `request` direction; for `deliver` direction, drop into the consumer's `handoffs/` folder.

7. **Do not auto-act on `parked` items.** `parkinglot.md` and `long-term-parking.md` (`Direction: internal`) are this repo's own deferred-idea backlog — deferred *by design*. Act on a parked item only when the human directs it, or when its `Trigger:` condition is genuinely met. When you do, pull it into active work or graduate it (into a GitHub issue, or a cross-repo `request`/`deliver` handoff), then set that item's `Status: superseded` with a `Companions:` pointer to where it went. Never silently work a parked item just because you saw it.

### Status enum

| Status | Meaning | Should I act? |
|---|---|---|
| `draft` | Author still composing | No — wait for `delivered` |
| `delivered` | Awaiting recipient review | **Yes** — apply path |
| `applying` | Someone is already on it | No — don't double-apply |
| `applied` | Work landed in receiving repo | No — past terminal |
| `archived` | Settled, transient copies deleted | No — past terminal |
| `superseded` | Replaced by a newer handoff | No — follow `Companions: superseded-by` |
| `parked` | Internal deferred idea, awaiting its `Trigger:` | No — act only on Trigger or human direction |

### Direction enum

| Direction | Who authored | Where the canonical lives |
|---|---|---|
| `request` | Consumer (this repo, requesting from a producer) | `<consumer>/handoffs/HANDOFF_<topic>.md` |
| `deliver` | Producer (another repo, delivering to consumer) | `<consumer>/handoffs/<YYYY-MM-DD>_<topic>.md` |
| `internal` | This repo (handoff to a future session of itself) | `handoffs/parkinglot.md`, `handoffs/long-term-parking.md` |

Canonical source for these rules: `handoff/AGENTS_snippet.md` (refresh both when `handoff/CONVENTION.md` versions up).

## Toyota Quality Loop

Every task must complete the quality loop: **Prevent → Detect → Verify**.

### 1. Genchi Gembutsu (現地現物) - Go and See

**Don't assume, verify with real data:**
- Test with REAL user data, not synthetic fixtures
- When uncertain about format, examine actual files
- Verify in real environment, don't trust docs alone
- Read actual code before claiming understanding

**Behavioral trigger**: When you say "probably" or "should" → STOP and verify

### 2. Jidoka (自働化) - Built-in Quality / Stop on Defect

**Build quality in, stop when defect detected:**
- Write tests WITH code, not after
- Red tests block progress - fix immediately, don't defer
- Validation runs automatically (not manual step)
- Can't merge/export with errors (blocked by design)

**Behavioral trigger**: When you want to say "we'll fix this later" → STOP and fix now

**Aligns with**: P-003 Stop on Defect

### 3. Poka-yoke (ポカヨケ) - Mistake-Proofing

**Design so mistakes can't happen:**
- Automate validation (no manual steps)
- Use pre-commit hooks to catch errors
- Type hints catch errors at write-time
- Block operations that would create defects

**Behavioral trigger**: When manual verification required → Design it out

---

**The Quality Loop in action:**

When you find a defect:
1. **Fix it** (Jidoka - stop and correct)
2. **Verify the fix** (Genchi Gembutsu - test with real data)
3. **Prevent recurrence** (Poka-yoke - add automated check)

## Learning loop

Session insight → durable knowledge.

- **Capture trigger.** When an interaction surfaces a non-obvious fact, a recurring trap, or a validated approach that future sessions should not have to rediscover, the operator (or agent, on confirmation) writes a small Markdown file to `knowledge/learned/`.
- **File shape.** Each file carries agentskills.io frontmatter (`name`, `description`, `version`, `author`, `license`, `metadata`). Body is the lesson itself — what was learned, why, how to apply it.
- **Promotion rule.** When a file in `knowledge/learned/` has been referenced twice, promote it to a first-class file under `knowledge/`. Promotion is a deliberate act, not automatic — confirm with the operator.
- **Boundary.** `knowledge/learned/` is for *this repo's* lessons. Cross-repo lessons go through the handoff convention, not this lane.

## Active Context

_Last updated: 2026-12-03_

- **Current term (2026-09-14 to 2026-12-16).** Per `site/_today.qmd` on 2026-12-03: Class 43 is today, Class 44 is Friday Dec 4. Students are in Project 3 (continuous random variables, probability distributions).
- **Rendering-defect sweep (2026-12-01, PRs #63-#84).** Fixed what students saw broken on every page group: list numbering (all-1s restarts, `a.` then `1.` sub-parts), lists and headings swallowed by a missing blank line, math showing as raw `$` text, LaTeX typos, unlabeled code blocks, and literal `:::` from a mis-indented R chunk. Each pattern and its audit command is in `.claude/knowledge/quarto.md`; after editing math, render the page and run `tools/check_mathjax.py` (new in #84). Also: the home page has a Tips section (#63); `projects/RCommands.qmd` now renders as a page instead of downloading as raw source (#68); `assets/docs/example_project.html` is a 2021 R Markdown export that loads its own `assets/docs/site_libs/` and `styles.css` (restored in #71), separate from Quarto's `_site/site_libs/`.
- **No "." at the end of a formula (instructor rule, 2026-12-02).** Applies to a formula standing alone as a list item or line, and to the end of display math (`…x.$$`, `\end{cases}.$$`). A period that ends a prose sentence after inline math stays, and `\left.`/`\right.` are LaTeX syntax, never punctuation. #90 removed 74 such periods. Also #89: a list indented 4 spaces after a blank line under a paragraph or code block renders as a code block (`.claude/knowledge/quarto.md`, "Lists need a blank line, a real parent…"); move it to column 0, or nest it under the bullet it belongs to.
- **`class-43b.qmd` ("43B") is out of the class sequence (#92, 2026-12-03).** It's a shorter variant of Day 43, converted from PMWiki's `Class.43b` (`ae7ccf8`). The schedule and `_today.qmd` never use it, but it sat between Class 43 and 44 in the `_quarto.yml` sidebar list, which drives the page-bottom prev/next buttons, so Class 43's "next" went to 43B. It still renders and is reachable by URL. (m119-master has no sidebar or prev/next, so nothing to change there.)
- **`publish.yml` runs only on `main`, with no PR checks**, so the deploy after merging is the first real test of a workflow, package, or render change. Watch that run (`gh run watch`) and check the live page.
- **Answer-verification pass (2026-11-30, PRs #32-#60).** Running every code block exposed wrong answers that students could see, almost all in hand-typed result comments, e.g. Class 42 Var 6.25 (really 12.5) and the Class 12 "Using a model" answers (4 of 5 wrong). Fixed those; filled every Brain Gains gap (Classes 9-46, including steps for Class 18 and a worked example for the open-ended Class 38 #11) and the Class 41 Group Meeting with solutions plus R/Mathematica code, so every Brain Gains problem now has a solution; made every R and Mathematica block on the site run (except marked intentional failures). **Rule this established:** a result in a code comment is copied from real output, never typed; after editing any code block, run `tools/check_mathematica.py` and/or `tools/check_r.py` on that page (see Existing Tooling for the `<!-- check-mathematica: ... -->` / `<!-- check-r: ... -->` markers for blocks meant to fail). Full lesson: `knowledge/learned/answer-comments-from-real-output.md`.
- **Local environment for the checkers.** The activated kernel is `/Applications/Mathematica.app/Contents/MacOS/WolframKernel` (14.0). The bare `wolframscript` command points at `/Applications/Wolfram.app` (14.2), which is **not** activated, so call the kernel path directly. R needs `data4led` and `data4soils` (GitHub, `byuidatascience/`) plus `pander` and `mosaicData` (CRAN); all four are installed on this machine.
- **Spin-off repo: `chaz-clark/mathematica-cells`** (private, created 2026-11-30, cloned at `../mathematica-cells`). A VS Code/Positron extension for running Mathematica cells with output in `.qmd` (later `.ipynb`), using the student's local licensed kernel. Its README now calls the project **Kernelcell**, in early development in its own sessions; see that repo's `AGENTS.md` and `docs/research.md`.
- **Repo housekeeping (2026-11-30, PRs #55-#57).** Committed the canvas-toolbox pointer block in this file and its `grade_guardian` hook in `.claude/settings.json` (the hook no-ops when `canvas-toolbox/` is absent), plus `GLOSSARY-MAP.md`. `.gitignore` now covers the local `.claude/skills/<mode>` and `.claude/CLAUDE.md` symlinks and `site/_freeze/` (Quarto's render cache; never tracked, CI renders without it).
- **Left open:** the checkers can't run in CI (R and Mathematica need locally installed software; `check_mathjax.py` needs Chrome and a network connection). Which repo is the source of truth for `site/` content is undecided now that the two have drifted (see the m119-master bullet). On hold (2026-12-03): the instructor's note says to find +C with Mathematica's `AllAntiderivatives` on Class 43, but no such function exists (not built in; the Wolfram Function Repository says "could not be found"). The verified alternative, `DSolve[F'[x] == f, F[x], x]` (gives `... + C[1]`; add `F[0] == 0` to solve for C), waits until the instructor checks the note.
- **Comprehensive Mathematica fix (2026-07-12):** After fixing classes 42-43 reactively, did comprehensive scan and fixed 21 MORE unlabeled Mathematica blocks across classes 32, 38, 41, 43b, 46. **Key lesson learned:** When you find a PATTERN of errors (second occurrence of same issue type), STOP reactive mode and do comprehensive scan immediately. One systematic fix beats multiple reactive commits. Documented in `knowledge/learned/comprehensive-scan-first.md`.
- **Recent content fixes (2026-07-07):** Fixed Mathematica code block syntax across classes 36-40 (47 blocks total). Changed from `{.mathematica}` Pandoc attribute syntax to simple `mathematica` language identifier to enable copy-to-clipboard buttons. Documented the syntax gotcha in `.claude/knowledge/quarto.md` to prevent future regressions. Added solution dropdowns with Mathematica code examples to Class 40 group activity questions.
- **Schedule regeneration (2026-07-06):** Regenerated `site/_today.qmd` for current date after noticing home page showed "no class today" — the pointer hadn't shifted from Sunday to Monday. Daily update workflow in `.github/workflows/daily_update.yml` handles this automatically, but manual regeneration was needed for immediate fix.
- **Sibling repo: `m119-master`** (cloned at `../m119-master`). The source/authoring side: PMWiki sync, RMarkdown→Quarto conversion, schedule generation. Its `site/` has drifted from this repo's in both directions: this repo has answer keys, five pages (Common Errors, Quick Reference, Topic Index, R Commands, the Rectangles project) and sweeps it never got, and it has its own edits (e.g. classes 5, 7, 8). To port a fix upstream, apply the change to its own text (recompute numbering in its context) rather than copying files, and work in a `git worktree` off `origin/main`, since the local clone carries uncommitted changes. To bring that clone's `main` up to date after a merge: if the merge touches a file it has uncommitted edits to (e.g. its own `AGENTS.md`), a plain pull is refused, so `git stash`, `git pull --ff-only`, `git stash pop`; otherwise `git pull --ff-only` is enough. Either way, confirm `git status --porcelain` lists the same entries as before. As of 2026-12-02 it has this repo's fixes through #90 plus its own math spacing, numbering, class-24 dropdown, class-5, `\pd` macro and lists-as-code fixes (m119-master PRs #19-#28), and it no longer tracks `site/_site/` (#21). Schedule config or generation-script edits made here still get back-propagated (schedule-ownership rule above).
- **Behavioral discipline refreshed (2026-07-07):** Updated `knowledge/behavioral_discipline.{md,json}` snapshots from commit `8ed376d` (2026-05-13) to `33b6322` (2026-06-17). Substantive changes include: new "Communication register" section, P-008 "trunk-always-works" Standard Work extension (commit + push as one operation), "Structural non-default applicability" mechanisms (applies_to, _qc_checks_na, override_decisions), and new BD-QC-008 (Learning loop), BD-QC-009 (agentskills.io frontmatter) checks.
- **AGENTS.md adopted 2026-05-14** (see [handoffs/2026-05-13_AGENTS_md_v3.6_create.md](handoffs/2026-05-13_AGENTS_md_v3.6_create.md)).

## Existing Tooling

| Tool | Purpose | When to use |
|---|---|---|
| `quarto render` (in `site/`) | Build the site locally to `site/_site/` | Before pushing content edits; to preview before CI |
| `quarto preview` (in `site/`) | Live-reload preview server | While editing `.qmd` files |
| `.github/workflows/publish.yml` | CI render + GitHub Pages deploy | Triggered automatically; do not run by hand |
| `.github/workflows/daily_update.yml` | Refresh `_today.qmd` pointer | Triggered automatically (daily); regenerates the front-page "today" line |
| `tools/check_links.py` | Find every link in `site/**/*.qmd`, check external ones over HTTP and internal ones against the filesystem, report broken ones | Periodically, or after a content migration/URL change; run manually (`uv run python tools/check_links.py`), not wired into CI |
| `tools/check_mathematica.py` | Run every Mathematica block in `site/**/*.qmd` through the local licensed kernel (fresh kernel per page, blocks in page order); report messages, failures, unevaluated solvers, and decimals in answer comments that no result matches. A block meant to fail gets `<!-- check-mathematica: skip -->` or `<!-- check-mathematica: allow Msg::tag -->` on the line above its fence | After editing any Mathematica block or its answer comments (`uv run python tools/check_mathematica.py [pages]`); needs Mathematica installed, so not in CI |
| `tools/check_r.py` | Run every R block in `site/**/*.qmd` (fresh R session per page, blocks in page order, one expression at a time like a student's console); report errors and parse failures, plus R warnings and decimals in `#` comments that no printed value matches. A block meant to fail gets `<!-- check-r: expect-error -->` on the line above its fence; a fill-in template gets `<!-- check-r: skip -->` | After editing any R block or its answer comments (`uv run python tools/check_r.py [pages]`); needs R plus the course packages (`data4led`, `data4soils`, `pander`, `mosaicData`), so not in CI |
| `tools/check_mathjax.py` | Load each page's rendered HTML (`site/_site/`) in headless Chrome, let MathJax typeset it, and report formulas it can't display: unknown commands (shown to students in red) and syntax errors such as an unbalanced brace (left as raw TeX), with the TeX and its `.qmd` line. Reports STALE for a page whose `.qmd` is newer than its HTML, and NO-MATHJAX if MathJax didn't load. Doesn't catch typos that render cleanly (`{partial`, a wrong exponent) | After editing math, once the page is rendered (`cd site && quarto render [page]`, then `uv run python tools/check_mathjax.py [pages]`); needs Google Chrome and a network connection (MathJax loads from a CDN), so not in CI |

Upstream tools (in the sibling **`m119-master`** repo, not here) — if a content or schedule problem traces upstream, switch to that repo:
- `pull_wiki.py` — SFTP sync of PMWiki source
- `tools/pmwiki_to_quarto.py` — PMWiki → Quarto conversion
- `tools/generate_schedule.py` — schedule + `_today.qmd` generator
- `tools/after_class_N.py` — per-class post-processing

## External System Lessons

**GitHub Pages publish (`.github/workflows/publish.yml`)**:
- *Behavior*: Quarto's `freeze: auto` caches rendered outputs. If a `.qmd` referencing an external resource (image, PDF, CSV) renders successfully once and the resource later changes, the cached render may not pick up the change.
- *Why it matters*: Students see stale content even though the `.qmd` source looks correct.
- *How to handle*: When changing referenced resources under `site/assets/`, delete the corresponding `_freeze/` subdirectory (if present) and let CI re-render. Alternatively, force a render by editing the `.qmd` to invalidate the freeze hash.

**MathJax in `_quarto.yml`**:
- *Behavior*: The site uses MathJax 3 from a CDN with custom macros (`\ds`, `\diff`). Pages that use these macros depend on the `include-in-header` script block in `_quarto.yml`.
- *Why it matters*: If a page is rendered standalone (outside the project) the macros won't resolve.
- *How to handle*: Always render via the project (`quarto render` in `site/`), not via `quarto render path/to/page.qmd` from elsewhere.

## Knowledge Index

Project-specific knowledge files live under `.claude/knowledge/`. Load on demand per the trigger column.

| Topic | File | When to load |
|---|---|---|
| Quarto authoring & layout gotchas (math `$`, tables, lists, code blocks, page-navigation, sidebar) | `.claude/knowledge/quarto.md` | When editing `.qmd` math/lists/tables/code or `_quarto.yml`/`styles.css` for nav/layout |
| RMarkdown→Quarto converter behavior | `.claude/knowledge/converter.md` | When touching upstream conversion scripts or diagnosing a class/flex page rendering bug |
| Canvas URL handling | `.claude/knowledge/urls-canvas.md` | When editing Canvas project links or planning URL reversal |
| Quarto page URLs | `.claude/knowledge/urls-qmds.md` | When editing links inside `site/class/*.qmd` or `site/flex/*.qmd` |
| GitHub Pages publish workflow | `.claude/knowledge/publishing.md` | When editing `.github/workflows/publish.yml` or Quarto site config |
| Syllabus / Canvas | `.claude/knowledge/syllabus.md` | When the Canvas syllabus comes up |

These files are mirrored from m119-master's `.claude/knowledge/` and may drift over time. If a knowledge file feels stale, check the upstream m119-master copy.
