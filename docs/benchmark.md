# The benchmark: refactor-pass against a plain ask

Run on 2026-11-29 and written up on 2026-11-30, with the skill files of
refactor-pass v1.7.0 (v1.7.1's skill files are the same). The README's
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

## Results

Two passes per repo per arm, unless a line says otherwise.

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

### What each measure came to under the rule

| Measure | Under the rule |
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

## What it shows, and what it doesn't

1. The top of the skill's list is right more often. That was the measure
   named first, fixed before the skill arm ran, and it held on all four
   repos.
2. That lead comes from suspected bugs placed high on the list, not from
   better refactors: refactor claims were confirmed and borne out about as
   often in both arms.
3. The plain ask finds more: about twice as many later-fixed bugs and
   nearly three times as many confirmed claims a pass, at half the cost and
   time, in a list three times as long of which a smaller share holds up.
4. The skill keeps to code that is changing; the plain ask spends a third
   of its refactor claims on code that had not been changing.
5. So: use the skill for a short, ranked list to act on and a checklist to
   work through; use a plain ask (or both) when the aim is to sweep a
   codebase for everything that might be wrong.

## Limits

- Not measured at all: the checklist page and working through it; later
  passes; the heatmap and the left-alone list as things to read; whether a
  refactor the maintainers never did was worth doing.
- "The maintainers later did it" is a fair test of a suspected bug and a
  weak one of a refactor, which a team may simply never get to. An
  unconfirmed claim is not a wrong one.
- One model, one agent, four repos, two passes each per arm. The agents may
  know something of these public projects after the cut from training,
  which applies to both arms alike.
- The plain arm's lists had been read by the person running the benchmark,
  and the scorers' blinding was partial (see the checks above).
- Scoring stopped early, so the whole-list figures are estimates.
- This page gives counts only: no claim's text, no specific suspected bug,
  and no file or line of the four projects. A claim that wasn't confirmed
  may still describe something real, and these are other people's projects.
