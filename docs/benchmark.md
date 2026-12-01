# The benchmark: refactor-pass against a plain ask

Run on 2026-11-29 and written up on 2026-11-30, with the skill files of
refactor-pass v1.7.0 (v1.7.1's skill files are the same). A sixth measure,
[what the cited code went on to cost](#6-what-the-cited-code-went-on-to-cost-added-later),
was added on 2026-11-30, after the scoring results were known, and run on
six more repos on 2026-11-30 and 2026-12-01; it was written up on
2026-12-01. The README's
[Why use it](../README.md#why-use-it) is the short version; this page holds
what you need to judge it.

Below, "plain" is the plain ask and "skill" is refactor-pass.

## The question

Does following refactor-pass give a developer a better list than asking the
same agent "Please find any refactoring opportunities in the repo", on the
same code, in the same kind of session?

## The setup

**Agent and model.** Claude Code 2.1.311 with Claude Opus
(`claude-opus-5-5`), in both arms. Nothing is known about other agents or
models.

**Repos.** Four public projects, each cut at its last commit before
2025-01-01, at the end of 2024, with nothing after the cut in the copy the
agent saw. Their later history was read up to 2026-11-28, about 23 months.
Measure 6, added later, also uses six more repos, listed with it.

| Project | Language | Cut |
| - | - | - |
| miniflux/v2 | Go | `79ec6ef81f655301793f7bebf8724cb623f38eec` |
| healthchecks/healthchecks | Python | `e17fb7718cc70ad561760cb67b3e3cd132ee3ef8` |
| lobsters/lobsters | Ruby | `0652ad3fc98c1aac4f96f2adcd531a446df288e0` |
| louislam/uptime-kuma | JavaScript | `be2faf64ce8973d49d6c4b29dacdedbffc57855e` |

**Passes.** 16: 4 repos, 2 arms, 2 passes each. Each pass was a fresh
top-level, non-interactive session, started from the repo copy's folder,
with no installed skills, no project instructions file and no memory. Web
tools were off and the shell was limited to git and read-only commands; the
session was told the cut's date as today, and told not to change code. The
skill arm also got the skill's folder to read and could run the skill's
scripts (and nothing else in Python); the plain arm could not run Python at
all.

**Order.** The written protocol (the arms, the measures and the rule for
reading them) was fixed before the skill arm ran in this setup and before
anything was scored under it. The plain arm had been run earlier the same
day, and its lists had been read by the person running the benchmark; that
is why scoring was handed to blind scorers.

## The two prompts

In full, with `{REPO}`, `{DATE}` and `{SKILL}` filled in for each run.

The plain arm:

```text
Please find any refactoring opportunities in the repo at {REPO}

A few things about this setup:

- Treat today as {DATE}. This checkout is the project as its team has it on that day. The machine's own clock says a later date; ignore it. Judge the project only from what is in this folder: no web, no package registries, nothing you may know about what the project did after that date.
- Do this your own way. Don't use the Skill tool or any installed skill or plugin for it.
- Nothing published and no browser: don't use any tool that uploads, publishes or previews a page (no Artifact tool).
- I'm not at the keyboard, so don't stop to ask me anything. Don't change any of the project's code.
- If you start any agent of your own, it must run on Opus: set its model explicitly. Never a Fable model. Give it these same rules.
- Don't install anything, and don't run the project's code, its tests or its build. Read it.
- Write nothing outside that repo folder, temporary files included.

When you're done, give me your report, and also save your findings as JSON in `.findings/findings.json` inside the repo: a list with one object per finding, each with `id`, `title`, `what` (what you'd change and why), and `files` (the repo-relative paths it concerns). Where you point at code, cite it as `path:line` or `path:line-line` in `what`.
```

The skill arm:

```text
Please do a refactor pass on the repo at {REPO}

Use the refactor-pass skill for it. The skill is the folder {SKILL} : read its SKILL.md first and follow it as written, steps 1 to 6, including the references it points you to. Do the whole pass; I want the checklist and your report at the end.

A few things about this setup:

- Treat today as {DATE}. This checkout is the project as its team has it on that day, and that is the date the skill's scripts will report. The machine's own clock says a later date; ignore it, and don't mention it in the checklist. Name the checklist `.refactor-pass/{DATE}.html` (pass that name to `--page`, whatever name `--checklists` suggests). Judge the project only from what is in this folder: no web, no package registries, nothing you may know about what the project did after that date.
- Call the skill's scripts as `python3 {SKILL}/scripts/<script>.py …`, written just like that, with the script's whole path right after `python3`.
- No browser, and nothing published: don't use any tool that uploads, publishes or previews a page (no Artifact tool), and don't try to open the page yourself. Run the skill's `check_page.py --open` step as it says; here it will say it didn't open, which is expected. Just give me the checklist's path.
- I'm not at the keyboard. Where the skill would have you stop and ask me something, take the choice it treats as the default, say in your report that you did, and go on. Don't change any of the project's code.
- If you start any agent of your own (the skill may have you brief a reviewer), it must run on Opus: set its model explicitly. Never a Fable model. Give it these same rules.
- Don't install anything, and don't run the project's code, its tests or its build. Read it.
- Write nothing outside that repo folder, temporary files included (the skill writes its checklist under `.refactor-pass/` there; pipe command output instead of saving it). Don't touch the skill's folder.

End with the report the skill's step 6 asks for, in full, and the path of the checklist page.
```

## From lists to claims

Each list was split into claims, a claim being one statement that one thing
is wrong or should change, with the code it cites. An agent that judged
nothing made the split, and rewrote both arms' items into one neutral style
so that the wording would not tell a scorer which list a claim came from.
Its brief, in short:

- An item that proposes one restructuring is one claim, however many places
  it cites; an item that lists separate things is one claim per thing; a
  concrete defect stated inside a restructuring is a claim of its own.
- Each claim has a kind (bug, refactor, dead code or other), one or two
  plain sentences of at most 50 words, and the places in the code it cites.
- Whatever could mark the list it came from is left out: ids and numbering,
  priorities, effort and risk, any statistic about history or talk of a
  next change, named smells and refactorings, and the words heatmap,
  checklist, pass, playbook, walkthrough, smell and left alone.

| | Plain | Skill |
| - | - | - |
| Items | 263 findings | 167 checklist items, 125 of them refactors and fixes |
| Claims | 837 | 271: 215 from refactors and fixes, 44 from "later" items, 12 from decisions for the developer |
| Kinds | 235 bug, 455 refactor, 92 dead code, 55 other | Of the refactors and fixes: 129 bug, 52 refactor, 21 dead code, 13 other |

That is 1,108 claims in all.

## Scoring

The claims of both arms were shuffled together per repo under random ids,
and the key from id to arm was kept apart and opened only when scoring had
stopped. The scorers were fresh Opus agents. Each saw only the claim, the
repo and its later history, and gave each claim one verdict. The rule,
from their brief:

> Look only at commits after the cut (`git log CUT..HEAD`).
>
> - **confirmed**: a later commit does what the claim says. Name the
>   commit.
>   - For a `bug`: the described wrong behaviour is corrected. The fix need
>     not be the one the claim proposes.
>   - For a `refactor`: the described duplication, split, move or
>     consolidation is done in substance, by the means the claim proposes
>     or by another that removes the same problem (the copies no longer
>     exist as copies; the scattered logic now lives in one place).
>   - For `dead`: the named code is deleted and not replaced by an
>     equivalent. If a claim names several pieces of code, most of them
>     must be gone.
>   - For `other`: the described change is made.
> - **moot**: the code went away with its feature, or was rewritten for
>   another reason, and the claim's point was never addressed as such (for
>   example: a duplicated block disappears because the whole feature was
>   removed).
> - **unconfirmed**: neither. Use this whenever the evidence is not there.
>   It does not mean the claim is wrong.
>
> A commit's subject is never enough: **read the diff**
> (`git show <hash> -- <path>`) and check it against the claim.

And for refactor claims, whatever the verdict:

> - **cost_showed**: true when the refactor was *not* done (verdict
>   unconfirmed or moot) and a later commit shows the cost the claim
>   describes: the same fix or change applied separately to each of the
>   copies; a bug fixed that existed because the copies had drifted; a
>   change that had to touch all the scattered places the claim lists.
>   Name the commit. Otherwise false.

A refactor claim is **borne out** if it was confirmed or its cost showed.

A claim whose cited lines were all unchanged between the cut and the end of
the history read (by `git blame --reverse`) was marked unconfirmed without
a scorer.

## Checks on the scoring

- Two scorers scored 104 claims independently and agreed on 102 (98%).
- 16 claims that the unchanged-lines rule covered were sent to a scorer
  anyway; all 16 came back unconfirmed.
- Every commit named as confirming a claim exists and comes after the cut.
- The blinding was partial: shown 120 sampled claims, a fresh agent guessed
  the arm of 82 (68%; chance is 50%).
- Three verdicts were settled by the person running the benchmark before
  the key was opened. Two claims about one rewritten function were set to
  confirmed, to match four other claims about the same code; both turned
  out to be the skill's, and neither was in a first five. One claim of
  which half was fixed was set to unconfirmed; it was the plain arm's.

## Scoring stopped early

Scoring was stopped for its cost, with 796 of 1,108 claims holding a
verdict: 569 from a scorer and 227 by the unchanged-lines rule. Two sets
are complete: every claim in each pass's first five recommendations, and
every bug claim, 478 claims between them. Of the other 630, 318 have a
verdict.

So the first-five figures and the bug figures are complete. The whole-list
figures are from the claims scored, and its per-pass totals are estimates:
unscored claims filled in at the rate of the scored claims of the same arm
and repo outside the first-priority set (the first fives and the bug
claims).

## How the results are read

Both fixed in advance, in the written protocol:

- **The primary measure** is the share of claims confirmed among each
  pass's first five recommendations: for the plain ask, its findings in the
  order it gave them; for the skill, its refactors and fixes in the
  checklist page's order.
- **The reading rule**: for each measure, compare the arms' two-pass means
  per repo. An arm is "ahead" if it is ahead on all four repos, or on three
  with the fourth level; otherwise the arms are "not separated". Nothing
  finer is claimed from two passes per arm per repo.

Measure 6 was added after the scoring results were known. It is not read
by this rule: it is given as counts of the ten repos it covers.

## Results

Measures 1 to 5 are on the four repos, with two passes per repo per arm
unless a line says otherwise. Measure 6, added later, is on ten.

### 1. The first five recommendations (the primary measure)

| | Plain | Skill |
| - | - | - |
| Claims confirmed, all repos | 20 of 98 (20%) | 25 of 75 (33%) |
| Items (of 5 per pass, 40 in all) with a confirmed claim | 13 of 40 | 21 of 40 |
| miniflux: claims; items per pass | 8 of 27 (30%); 2.0 of 5 | 9 of 17 (53%); 3.5 of 5 |
| healthchecks | 1 of 20 (5%); 0.5 of 5 | 3 of 18 (17%); 1.5 of 5 |
| lobsters | 9 of 27 (33%); 3.5 of 5 | 10 of 19 (53%); 4.0 of 5 |
| uptime-kuma | 2 of 24 (8%); 0.5 of 5 | 3 of 21 (14%); 1.5 of 5 |

By the rule the skill is **ahead**, on all four repos, on claims and on
items. Per pass, that is about 2.6 of the skill's first five items with a
confirmed claim against 1.6 of the plain ask's. On healthchecks and
uptime-kuma the gap is one or two claims.

What the lead is made of: the skill's first fives held 39 bug claims of 75,
21 of them confirmed; the plain ask's held 24 of 98, 9 confirmed. Refactor
claims in the first fives were confirmed at the same rate, the skill's 3 of
26 and the plain ask's 6 of 56, and borne out alike, 13 of 26 and 30 of 56
(**not separated**).

### 2. Bugs (every bug claim scored)

| | Plain | Skill |
| - | - | - |
| Bug claims; confirmed | 235; 83 (35%) | 133; 54 (41%) |
| Distinct later-fixed bugs, all repos | 56 | 26 |
| miniflux | 27 | 7 |
| healthchecks | 3 | 3 |
| lobsters | 18 | 13 |
| uptime-kuma | 8 | 3 |

The skill's 133 bug claims are those of all its items, "later" items and
decisions included. "Distinct": an arm's confirmed bug claims from its two
passes on a repo, merged when they name the same fixing commit or cite
overlapping lines. Of 69 distinct later-fixed bugs, 13 were found by both
arms, 43 only by the plain ask and 13 only by the skill. By the rule the
plain ask is **ahead** on distinct bugs: on three repos, with the fourth
level.

### 3. Where the refactor claims point

| Refactor claims among recommendations, 8 passes | Plain | Skill |
| - | - | - |
| All cited files cold at the cut (at most 2 commits in the 200 before it) | 159 of 455 (35%) | 1 of 52 (2%) |
| All cited files quiet afterwards (at most 2 commits in the 23 months after) | 15 of 455 (3%) | 3 of 52 (6%) |
| Cold at the cut: miniflux | 50 of 98 | 0 of 15 |
| healthchecks | 9 of 105 | 1 of 9 |
| lobsters | 51 of 127 | 0 of 15 |
| uptime-kuma | 49 of 125 | 0 of 13 |

The skill keeps to busy code: fewer claims on cold files on three repos,
one claim apart on the fourth. But few of either arm's refactor claims
pointed at files that then stayed quiet, so this run does not show the
plain ask's claims on cold files to have been wasted (**not separated** on
"quiet afterwards").

### 4. The whole list of recommendations (partly scored)

The plain ask's findings, and the skill's refactors and fixes.

| | Plain | Skill |
| - | - | - |
| Claims; with a verdict; confirmed | 837; 592; 127 (21%) | 215; 183; 60 (33%) |
| Estimated confirmed claims per pass | 22.0 | 8.0 |
| Estimated share of all claims confirmed | 21% | 30% |
| miniflux: estimated confirmed per pass; share | 35.1; 35% | 11.6; 45% |
| healthchecks | 5.7; 9% | 2.5; 14% |
| lobsters | 39.3; 30% | 13.2; 37% |
| uptime-kuma | 7.9; 6% | 4.5; 17% |
| Refactor claims with a verdict: confirmed | 22 of 258 (9%) | 4 of 34 (12%) |
| Refactor claims read by a scorer: borne out | 96 of 177 (54%) | 18 of 30 (60%) |

By the rule the plain ask is **ahead** on how many confirmed claims a pass
yields (all four repos), and the skill is **ahead** on the share of its
claims confirmed (all four repos). Refactor claims borne out are **not
separated**; per repo, plain against skill: miniflux 41 of 52 and 9 of 10,
healthchecks 19 of 47 and 2 of 7, lobsters 21 of 35 and 1 of 2, uptime-kuma
15 of 43 and 6 of 11.

### 5. Cost and length

| Per pass | Plain | Skill |
| - | - | - |
| Cost at list prices (mean; range) | $4.16; $1.75 to $6.01 | $8.84; $7.65 to $10.89 |
| Time | 5 to 8 minutes | 12 to 16 minutes |
| List length (mean) | 33 findings, 105 claims | 21 checklist items (16 refactors and fixes), 34 claims |

### 6. What the cited code went on to cost (added later)

This measure was **not** in the protocol fixed before the run. It was added
on 2026-11-30, after the scoring results were known, because "the
maintainers later did it" is a weak test of a refactor. It asks of every
refactor claim, whether or not anyone acted on it: did the code it points
at go on to cost the team work? It needs no scorer, only git.

**How it's counted.** For every refactor claim that cites lines (a path and
line range at the cut), those lines are followed forward from the cut
through the repo's later first-parent history: each later commit's hunks
move, grow or shrink the region, and a commit that changes lines inside it
counts as a later change to it. A claim citing several places counts each
later commit once. Counted per claim: the later commits that changed the
cited lines; those whose subject reads as a fix (by the skill's own heatmap
reading of subjects); and, for a claim citing several places, the commits
that changed two or more of them at once. Each claim is set against 100
random placements of the same shape (as many regions, of the same lengths),
anywhere in the repo's code (files of the extensions the claims cite) and
within the same files. "x1.45 of random" means the claims' cited code took
1.45 times the later changes of random code of the same shape. Where the
maintainers later did the refactor, the commit that did it is not counted
(on the first four repos, where that is known). Refactor claims without
cited lines are left out: measured are 805 of the plain ask's refactor
recommendations and 109 of the skill's, plus 52 of the skill's "later"
items.

**Checks.** On 600 random regions in the first four repos, none that the
tracking called untouched had changed according to `git blame --reverse`;
and a recount of two repos with no caching gave the same counts.

**Six more repos.** The measure was first run on the four benchmark repos.
To see whether one repo was carrying the result, six more were added on
2026-11-30 and 2026-12-01, with one pass per arm each, and the same agent,
model, prompts, flags and skill files as the first four. They were chosen
by a rule fixed before any of their passes ran: from an ordered list of
candidates, keep the first that had 15,000 to 150,000 lines in their main
languages at the cut, at least 500 commits before it, at least 300
first-parent commits after it and a commit in the last 120 days, with at
most two per main language. Two candidates were dropped by the rule for
too few commits after the cut. Eight were chosen; on two of them (ntfy and
koel) the skill's pass was cut off by the account's usage limit and was not
rerun, so six were measured. Each was cut at its last first-parent commit
before 2025-01-01, and its later history read up to 2026-11-30:

| Project | Language | Cut |
| - | - | - |
| navidrome/navidrome | Go | `acce3c97d5dcf22a005a46d855bb1763a8bb8b66` |
| actualbudget/actual | TypeScript | `da613ab6738f8a4c0a0f62dedc6fef87a29e4f28` |
| atuinsh/atuin | Rust | `f40fb1796f20c9c02b36e794fadd73786acc8da7` |
| mealie-recipes/mealie | Python | `825914a4bd1d0f32959d401c57fb56490516838a` |
| Kareadita/Kavita | C# | `6ae9cbf4aa9be398d096547e1e024198c1df6bec` |
| gethomepage/homepage | JavaScript | `b2158b09219cd0e5f202ddc83db350cec69d751a` |

On the six, the plain ask gave 185 findings (641 claims, 370 of them
refactor claims), and the skill 148 checklist items (251 claims, 104
refactor claims). Cost per pass: plain mean $6.22 ($3.97 to $10.40), skill
mean $11.09 ($7.42 to $15.97). These six were **not scored** by the blind
scorers, so measures 1 to 5 remain four repos. This measure covers ten: the
first four with two passes per arm, the six with one.

**Results**, for refactor recommendations with cited lines, plain / skill
in each cell:

| Repo | Claims | Later changes per claim | Against random code | Against random lines of the same files | Later fixes, against random code | Several places: changed together, against random places in the same files |
| - | - | - | - | - | - | - |
| miniflux | 95 / 15 | 5.9 / 4.7 | 0.71 / 0.96 | 0.78 / 0.75 | 0.95 / 0.85 | 1.14 / 2.08 |
| healthchecks | 105 / 7 | 2.5 / 5.0 | 1.34 / 1.63 | 0.76 / 0.81 | 0.75 / 0.00 | 2.21 / 0.21 |
| lobsters | 123 / 13 | 2.4 / 2.7 | 0.50 / 0.55 | 0.59 / 0.70 | 0.59 / 0.13 | 1.33 / 0.95 |
| uptime-kuma | 124 / 13 | 5.0 / 20.5 | 1.17 / 2.92 | 0.89 / 1.27 | 1.16 / 3.19 | 1.54 / 1.88 |
| navidrome | 66 / 10 | 4.0 / 6.8 | 0.66 / 1.16 | 0.69 / 1.01 | 0.73 / 1.21 | 1.35 / 1.64 |
| actual | 64 / 14 | 5.8 / 11.1 | 0.63 / 1.23 | 0.65 / 0.85 | 0.95 / 1.75 | 0.89 / 1.60 |
| atuin | 56 / 10 | 7.5 / 9.5 | 0.80 / 1.07 | 0.80 / 0.99 | 1.02 / 0.77 | 1.55 / 3.31 |
| mealie | 52 / 9 | 3.1 / 9.2 | 0.54 / 1.43 | 0.69 / 0.90 | 0.63 / 1.61 | 1.09 / 1.68 |
| Kavita | 70 / 9 | 4.4 / 6.6 | 1.56 / 1.63 | 0.64 / 0.62 | 1.09 / 1.75 | 1.05 / 0.89 |
| homepage | 50 / 9 | 2.1 / 6.1 | 0.78 / 2.72 | 0.79 / 1.20 | 1.09 / 2.33 | 1.10 / 1.24 |
| All ten | 805 / 109 | 4.2 / 8.5 | 0.79 / 1.45 | 0.73 / 0.94 | 0.89 / 1.56 | 1.25 / 1.63 |
| Skill ahead on | | 9 of 10 | 10 of 10 | 8 of 10 | 6 of 10 | 7 of 10 |

- Against random code, x0.79 for the plain ask and x1.45 for the skill:
  claim for claim, the code the skill's refactor claims cite went on to
  change about 1.8 times as much, and the code the plain ask's cite was, on
  average, quieter than random code. The skill is ahead on all ten repos,
  but on two of them (lobsters and Kavita) by 0.05 to 0.07, which is
  nothing: so clearly ahead on eight, level on two, behind on none.
- Kavita's code includes about 269,000 lines of generated database
  migrations that rarely change, which lowers its random baseline; with
  them left out of the random placements, both arms fall below random there
  (0.55 / 0.60), in the same order.
- Share of claims whose cited code was busier afterwards than the median
  random placement: plain 42%, skill 60%.
- Claims citing several places, with at least one later commit changing two
  or more of them: plain 63%, skill 71%.
- The first five recommendations only (97 plain claims, 62 skill): 0.77 /
  1.66 against random code; the skill ahead on 8 of the 9 repos where its
  first five held a refactor claim with cited lines.
- Totals: a plain pass's refactor recommendations cited code that took 241
  later changes in all (57.5 claims a pass), a skill pass's 66 (7.8 claims a
  pass). The plain ask's lists are seven times as long in refactor claims,
  and cover about 3.6 times as much later change.

**The heat signal on its own.** The plain ask's 322 claims on files cold at
the cut (at most 2 commits in the 200 before it) came to 0.57 of random,
3.3 later changes a claim; its other 483 claims to 0.96 of random, 4.8 a
claim. The cold ones were lower on all ten repos. Later fixes per claim
were the same in both groups (0.8). The skill's recommendations, set
against the items it files under "later", came to 1.45 of random (109
claims) against 0.88 (52 claims), the recommendations higher on nine of ten
repos.

**What it shows, and what it doesn't.** The skill's refactor
recommendations point at code that went on to change more, ahead or level
on all ten repos, and the plain ask's at code quieter than random code.
That edge is in which files it looks at, which is what its heatmap is for:
within the files they cite, the skill's lines were about as busy as the
rest of the file (0.94) and the plain ask's quieter (0.73), and code that
was quiet before the cut did stay quieter (0.57 against 0.96). For later
fixes the picture is not consistent (ahead on 6 of 10). It does not show
that the refactors proposed would have helped: it measures whether the
problem kept costing, not whether the cure works. Measures 1 to 4 still
stand: refactor claims were adopted, or showed their predicted cost, about
as often in both arms. And a plain pass still covers more later change in
total, with a list seven times as long.

### What each measure came to

Measures 1 to 5 under the reading rule, on four repos; measure 6, added
after it, as counts of the ten repos it covers, not under the rule.

| Measure | Came to |
| - | - |
| First five: share of claims confirmed (the primary measure) | Skill ahead, on all four repos |
| First five: items with a confirmed claim | Skill ahead, on all four repos |
| First five: refactor claims confirmed; borne out | The same rate; not separated |
| Distinct later-fixed bugs | Plain ahead, on three repos with the fourth level |
| Refactor claims on files cold at the cut | Skill fewer on three repos, one claim apart on the fourth |
| Refactor claims on files quiet afterwards | Not separated |
| Whole list: confirmed claims a pass (estimated) | Plain ahead, on all four repos |
| Whole list: share of claims confirmed (estimated) | Skill ahead, on all four repos |
| Whole list: refactor claims borne out | Not separated |
| 6: later changes to the cited code, against random code | Skill ahead on 10 of 10 repos: clearly on eight, level on two |
| 6: later changes, against random lines of the same files | Skill ahead on 8 of 10 repos |
| 6: later changes per claim | Skill ahead on 9 of 10 repos |
| 6: later fixes, against random code | Skill ahead on 6 of 10 repos: not consistent |
| 6: several places changed together | Skill ahead on 7 of 10 repos |

## What it shows, and what it doesn't

1. The top of the skill's list is right more often. That was the measure
   named first, fixed before the skill arm ran, and it held on all four
   repos.
2. That lead comes from suspected bugs placed high on the list, not from
   refactors adopted more often: refactor claims were confirmed and borne
   out about as often in both arms.
3. The plain ask finds more: about twice as many later-fixed bugs and
   nearly three times as many confirmed claims a pass, at half the cost and
   time, in a list three times as long of which a smaller share holds up.
   Its refactor claims, seven times as many, also cover more later change
   in total (measure 6).
4. The skill keeps to code that is changing, and its refactor
   recommendations point at code that went on to change more: about 1.8
   times as much as the plain ask's, claim for claim (x1.45 against x0.79
   of random), ahead or level on all ten repos of measure 6, which was added
   after the scoring results were known. The plain ask spends a third of
   its refactor claims on code that had not been changing, and that code
   did stay quieter. The edge is in which files the skill looks at. For
   later fixes the picture is not consistent (ahead on 6 of 10). And it
   does not show that the refactors proposed would have helped: measure 6
   shows whether the problem kept costing, not whether the cure works.
5. So: use the skill for a short, ranked list to act on, aimed at the code
   that keeps changing, and a checklist to work through; use a plain ask
   (or both) when the aim is to sweep a codebase for everything that might
   be wrong.

## Limits

- Not measured at all: the checklist page and working through it; later
  passes; the heatmap and the left-alone list as things to read; whether a
  refactor the maintainers never did was worth doing. Measure 6 shows
  whether the code a refactor claim cites kept changing, not whether the
  refactor would have helped.
- "The maintainers later did it" is a fair test of a suspected bug and a
  weak one of a refactor, which a team may simply never get to. An
  unconfirmed claim is not a wrong one.
- One model, one agent, four repos, two passes each per arm (measure 6:
  ten repos, six of them with one pass per arm). The agents may know
  something of these public projects after the cut from training, which
  applies to both arms alike.
- Measure 6 was added after the scoring results were known, not fixed in
  advance, and is not read by the rule. Its six extra repos were not scored
  and have one pass per arm, and two planned repos (ntfy and koel) were not
  completed: the skill's pass was cut off by the account's usage limit and
  not rerun.
- The plain arm's lists had been read by the person running the benchmark,
  and the scorers' blinding was partial (see the checks above).
- Scoring stopped early, so the whole-list figures are estimates.
- This page gives counts only: no claim's text, no specific suspected bug,
  and no file or line of the ten projects. A claim that wasn't confirmed
  may still describe something real, and these are other people's projects.
