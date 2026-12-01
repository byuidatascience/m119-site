# Quarto authoring & layout gotchas

**When to read:** editing `.qmd` content (math, lists, tables) or the Quarto
site config (`_quarto.yml`, `styles.css`) for navigation/layout. Companion to
`converter.md` (conversion pipeline) and `publishing.md` (CI/deploy).

## Inline math: no whitespace next to the `$`

`$ X $` — a space right after the opening `$` or before the closing `$` — does
**not** render as math. Pandoc emits it as literal `$` text. Always write `$X$`.

- Verified: `$ [a, b] $` renders as literal "`$ [a, b] $`" in the HTML; `$[a, b]$`
  renders as math.
- Hits answer keys hardest. To find them, walk a `$`-tokenizer (alternate
  in/out of math on each `$`, skip `$$…$$`); a plain regex false-positives on
  prose like `$x$ … $y$`.
- 173 instances were fixed across 24 class pages on 2026-05-18.

## Horizontal rules: use `***` or `---`, never `----`

A line of **4+ dashes** (`----`) is parsed as a single-column pipe-table
separator and **swallows everything below it into a table** until the next
`---`. In class-15 a `----` between two discussion blocks ate Group Meeting,
the Activity headers, and the entire second Discussion section. Use `***` (or
3-dash `---`) for a thematic break.

## ATX headers don't survive inside raw HTML blocks

A Markdown `#`/`##`/`###` header inside a raw HTML block (most commonly
`<details>…</details>`) breaks the block — Pandoc closes the HTML wrapper
immediately and renders the heading + everything after it as a *new* section
outside the block. Symptom: a `<details>` dropdown shows up **empty** (just the
`<summary>` chrome), and the content lands as standalone sections below it.

Seen in class-24:43 — `### Applying Partial Derivatives to Loglikelihood`
inside the "Click to expand the material used in the videos above" dropdown.
The whole body of the dropdown rendered outside, leaving the dropdown empty.

Fix: don't use ATX headers inside a `<details>`. Use bold paragraphs
(`**Section title**`) or an inline HTML heading (`<h4>Section title</h4>`).
Or replace the whole `<details>` with a Quarto callout
(`::: {.callout-note collapse="true"}` … `:::`) which IS markdown-native and
handles nested headings cleanly.

R/Python `#` comments inside fenced ```r``` / ```{r}``` code blocks are fine —
Pandoc doesn't parse code-block contents as Markdown, so the `#` stays as a
comment character. (An audit pass on 2026-06-02 flagged 46 candidates; 45 were
this false-positive class.)

## ATX headers need a blank line before them

A line of `#`/`##`/`###`/… immediately after a prose paragraph (no blank line
between) gets absorbed into that paragraph as inline text — the header
disappears and you see `#### Section title prose continues…` run together. Add
a blank line before every `#`-style header. Seen on 6 class-page headers
(class-23 ×2, class-25, class-33, class-43b, class-45) in the 2026-05-29 sweep.
The same rule applies to lists (next section) and to anchors followed by
headings (`<a id="…"></a>` immediately above `##` — converter.md gotcha #1).

## Lists need a blank line, a real parent, and content on the marker line

- `- ` / `1. ` immediately after a prose paragraph collapses into the
  paragraph → put a blank line before the first marker.
- Bullets/numbers indented 4 spaces with **no parent list item** render as an
  indented **code block** (raw `$…$`, no math) or as run-on inline text.
  Either dedent to column 0 or give them a real parent. Seen twice:
  class-16 "Introduction to Linearization" (ran on) and the class-20
  Linearization answer key (rendered as a literal code block).
- For lettered sub-answers use a real nested list (`a.`/`b.`/`c.` under a
  numbered parent), not 4-space-indented `1.` with no parent.
- **Empty marker** — `2.` (or `1.`) on its own line with content on the
  *next* line is parsed as an empty list item, and the content becomes a
  separate paragraph (not list-item content). Put the content on the marker
  line: `2. Use the information about …`. Seen in class-22 chain-rule
  exercise (questions 2 and 3 had empty `2.` / `3.` markers).

### Bullet lists: keep them, just give them a blank line

Bullet lists are fine wherever they fit the content (properties, options,
steps with no order). The defect is only the missing blank line: a `- ` list
right under its lead-in line (`If $a>0$ … then`, `**Probabilities:**`,
`*Method 1*`) renders as one run-on paragraph, e.g. "…any real number, then
- aᵐ·aⁿ = aᵐ⁺ⁿ - …". **Fix it by adding the blank line, never by turning the
bullets into a numbered list or prose.**

- If the bullets are indented 4 spaces under a column-0 sentence with no
  parent list, also move them to column 0. A blank line alone turns them
  into a code block.
- A bold label that ends a block (`**Create and render …**`) right under a
  bullet becomes part of that bullet. Give the label a blank line too.
- Audit (lists, bullet or numbered, glued to the line above):
  ````bash
  awk 'FNR==1{f=0;c=0;p=""} /^[[:space:]]*```/{f=!f;p=$0;next} f{next}
       /<!--/&&!/-->/{c=1} c{if(/-->/)c=0;p=$0;next}
       ($0~/^([-*+]|[0-9]+\.)[[:space:]]/||$0~/^    [-*+][[:space:]]/) && p!="" &&
       p!~/^([[:space:]]|#|\||<|:|[-*+][[:space:]]|[0-9]+\.[[:space:]]|-->)/ {print FILENAME":"FNR": "$0}
       {p=$0}' site/*.qmd site/*/*.qmd
  ````
  It's a broad net, so check every hit in the rendered page. A hit whose
  line above is itself the lazy continuation of a list item (e.g. a
  `$$…$$` line inside an item) renders correctly; leave it.
- Fixed: 1 home-page checklist (PR #75), 5 lists on definition pages
  (#76), 27 on class pages (#77), on 2026-12-01.

## Code chunks inside a list item: indent to the item's text column

An executable chunk (```` ```{r} ````) nested in a list item must be indented
to the column where the item's **text** starts: 3 spaces under `1. `, 2 under
`- `. knitr wraps each chunk in `::: {.cell}` / `::: {.cell-output-display}`
fences at the chunk's indentation, and Pandoc won't read a div fence indented
past that column. At 4 spaces under `1. ` the fences render as **literal text**
(`::: {.cell}` above the code, `::: {.cell-output-display} … :::` around the
plot). The code and plot still show, so it's easy to miss.

- Symptom in the render log: `WARNING (…/main.lua…) The following string was
  found in the document: :::`, once per fence.
- The `:::` only exists in knitr's output, not the `.qmd`. Grepping the source
  finds nothing; look in `_freeze/<page>/execute-results/html.json` (the
  `markdown` field) or the rendered HTML (`grep '<p>:::'`).
- Verified with plain Pandoc: indent 4 → text, indent 3 (`1.`) / 2 (`-`) →
  `<div class="cell">`. Fixed in `projects/probability.qmd` Exercise 1 on
  2026-12-01 (PR #64).

## Numbered items separated by `<details>` blocks ("all 1." bug)

Pandoc's auto-numbering with repeated `1.` works **only within a contiguous
list**. If items are separated by `<details>…</details>` blocks (very common for
answer/solution dropdowns), each `1.` starts a fresh single-item ordered list
— and in many themes the marker chrome on a one-item list is dropped, so the
items appear numberless or all as "1.".

**Always write Brain Gains / question sections with explicit numbering**
(`1.`, `2.`, `3.`, …), not repeated `1.`. With explicit numbers Pandoc emits
`<ol start="N">` on each fragment, so the browser renders the correct sequence
across the `<details>` interruptions.

Audit pattern (top-level `1.` markers per section):
```bash
# rough heuristic; manually verify it's the broken pattern, not separate lists
grep -nE '^1\.' site/class/*.qmd
```
Swept 19 class-pages' Brain Gains sections on 2026-05-29; ~120 items
renumbered. The same bug class also affects Group Meeting / Discussion /
Preparation sections across many class files — those weren't part of that
sweep.

`<details>` isn't the only breaker: **any column-0 block** between items — a
code fence, a table, a `-` bullet list — ends the list the same way (class-36's
five steps each separated by an R block all showed "1."). A second sweep on
2026-12-01 (PR #72) fixed 11 more pages. A restart after an introductory
paragraph that begins a new exercise set is fine; leave those.

## Lettered sub-parts: all parts in one list, never `a.` then `1.`

Converter artifact: part (a) came out as a raw HTML `<ol type="a">` with one
`<li>`, and parts (b), (c), … stayed as a Markdown `1.` list after it, so
students saw `1.` → `a.` → `1.` `2.` → `2.` → `a.` … Put **every** part in the
same lettered list:

```html
2. Let $X$ represent …
<ol type="a">
  <li>Draw the function.</li>
  <li>Find the area under $g$.</li>
  <li>Compute $P(X\leq 3)$.</li>
</ol>
```

- Inline Markdown works inside a one-line `<li>` (math, links, bold), and the
  `<ol>` nests under the question, so the outer numbering continues.
- **Block content does not:** a code fence or blank-line paragraph inside a raw
  `<li>` empties the `<li>` and spills the content outside the list. For parts
  that contain code or display math (typically answer keys), use a native
  Pandoc lettered list indented to the parent item's text column:
  ````markdown
  2.
     a. Here is one way to draw it in R.

        ```r
        plot(x, g(x), type = "l")
        ```

     b. The area is $A = 11$.
  ````
- Keep the answer key's lettering in step with the question's.
- Audit: the artifact is a lettered list whose next non-blank line is `1.`
  (prints nothing when clean; found all 17 converter-style cases before PR #72):
  ```bash
  awk '/^<ol type="[aA]">/{inl=1} inl && /^<\/ol>/{inl=0; chk=1; next}
       chk && NF{ if ($0 ~ /^1\.[ \t]/) print FILENAME":"FNR": "$0; chk=0 }' site/class/*.qmd
  ```
  It can't catch the variant where the later parts were numbered explicitly
  (class-35 Brain Gains had `a.` then `3.`–`8.`): a lettered list followed by
  the next question's `3.` is normal, so that one needs a human eye.
  Fixed in 18 places across classes 1, 35, 40, 43, 43b on 2026-12-01 (PR #72).

## Trailing-period sweeps in LaTeX: exclude `\left.` and `\right.`

Stripping a trailing `.` from inside display math (`$$X.$$` → `$$X$$`) is a
common stylistic cleanup, but **the period that appears after `\left` or
`\right` is LaTeX syntax, not punctuation.** `\left.` and `\right.` mean
"no left/right delimiter on this end" — used inside `\left ... \right`
pairs when one side is open or non-symmetric. Removing those periods
produces broken LaTeX that may silently fail or render incorrectly.

Concretely, on a class page with a one-sided `cases`:

```latex
$$\left\{
\begin{array}{ll}
... \\
...
\end{array}
\right.$$        <-- the `.` after `\right` is REQUIRED
```

A naive sweep targeting `\.\$\$` at line-end will strip the period from
`\right.` and break the math. Guard the sweep:

```python
# Skip the line if it ends with '\left.$$' or '\right.$$'
if re.search(r'\\(?:left|right)\.\$\$\s*$', line):
    continue
```

Incident: a 2026-06-08 trailing-period sweep stripped `\right.` periods in
15 spots across class-27/28/30, requiring a follow-up commit to restore
them. The audit script (`grep -rn 'right\$\$'`) makes the damage easy to
spot retroactively.

## Run-on equation chains → align on `=`

Inline or single-line display math with 3+ `=` (`$$X = Y = Z = W$$`) reads as a
run-on. Convert to an aligned block:

```
$$
\begin{aligned}
X &= Y \\
  &= Z \\
  &= W
\end{aligned}
$$
```

When auditing, beware false positives: `=` inside subscripts (`\sum_{i=1}`) and
fractions inflate a naive `=` count. Only **top-level** `=` form a real chain.
Parameter lists like `$a=1, b=2, c=3$` are not chains — leave them inline.
(Inventory of remaining inline chains: `handoffs/2026-05-18_latex_pattern_B_deferred.md`.)

## Page navigation (prev/next) requires a sidebar

- Quarto has **no native header/top arrows.** The only built-in sequential
  navigation is `page-navigation: true`, which renders prev/next links at the
  **page bottom** and derives their order from the **sidebar `contents`**.
- Scope a sidebar to a section by listing only those pages in its `contents`;
  pages not listed render with no sidebar.
- To keep prev/next **without showing the list**: leave the sidebar defined
  (it supplies the order) but hide it. Use `style: floating`, not `docked` — a
  docked sidebar reserves a content column (hiding it leaves a left gap), while
  a floating sidebar sits in the left margin so content stays centered like a
  no-sidebar page. Then in `styles.css`:
  ```css
  #quarto-sidebar { display: none !important; }
  .quarto-sidebar-toggle { display: none !important; }
  ```
  This is how class pages get bottom "Class N−1 / Class N+1" buttons with no
  visible class index (see `_quarto.yml` sidebar `Class Sessions`).

## Code block syntax for copy buttons

**Use simple language identifiers, not Pandoc attributes, to enable copy buttons.**

For code blocks that should have copy-to-clipboard buttons (like R and Mathematica), use the simple syntax:

```
```r
# R code here
```
```

```
```mathematica
(* Mathematica code here *)
```
```

**DO NOT use** Pandoc attribute syntax like ````{.mathematica}` or ````{.r}`. While this is valid Pandoc/Quarto syntax, it **does not enable the copy button icon** that students need.

### History of this gotcha

On 2026-07-02, commit `251caa8` added `mathematica` language identifiers to 13 unlabeled code blocks in class-39, specifically to enable copy buttons. The commit message explicitly stated: "Add 'mathematica' language identifier to 13 unlabeled code blocks... enabling copy buttons."

On 2026-07-06, an incorrect fix changed all Mathematica blocks from ````mathematica` to ````{.mathematica}` across classes 36-40 (47 blocks total). This broke the copy buttons. The error was caught and reverted in the same session after user feedback.

### Verification

To check for blocks with wrong syntax:
```bash
# Find Pandoc attribute syntax (wrong)
grep -r '```{\.mathematica}' site/class/

# Find simple syntax (correct)
grep -r '```mathematica' site/class/
```

Both syntaxes are valid Pandoc/Quarto, but only the simple syntax enables the copy button UI feature.

## Build / render caveats

- **`site/_site/` is build output** — gitignored. CI re-renders from source and
  deploys to `gh-pages`; never commit or hand-edit `_site/`.
- **A local render deletes committed figure images.** Rendering a project page
  with R chunks (a full `quarto render`, or just `quarto render
  projects/probability.qmd`) removes the tracked PNGs under
  `site/projects/<page>_files/figure-html/`; a full render showed 88 as `D` in
  `git status`. Restore them with `git checkout -- site/projects` before
  committing, and stage only the files you meant to change (`git add <file>`,
  never `git add -A` after a render).
- A single-file `quarto render path/to/page.qmd` does **not** fully re-apply
  project-level `_quarto.yml` layout changes (e.g. sidebar `style`). Run a full
  `quarto render` after editing `_quarto.yml`.
- Always render via the project (`cd site && quarto render`), not standalone —
  the custom MathJax macros come from `_quarto.yml`'s `include-in-header` and
  won't resolve otherwise. Current macros:
  - `\ds` → `\displaystyle`
  - `\diff{f}{x}` → `\frac{df}{dx}`
  - `\pd{f}{x}{n}` → `\frac{\partial^{n} f}{\partial x^{n}}` (empty `n` =
    first-order partial; `2` = second-order; etc.)
  If a class page uses a backslash-command that renders as literal text and
  breaks the surrounding math (everything switches to a serif/text font),
  the macro is undefined — add it to the macro list rather than expanding
  every usage by hand.
- `freeze: auto` caches code execution; if a referenced asset changed but the
  render looks stale, clear the relevant `_freeze/` entry.
