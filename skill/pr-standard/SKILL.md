---
name: pr-standard
description: How to write, check and review a pull request in any biglazygrog repository. Use whenever opening, writing, updating or reviewing a PR, choosing a commit or PR type (fix, feat, refactor, test, docs, data, chore), or preparing work on a branch for review. Applies to every agent (Claude, Codex, Copilot, Cursor, Gemini or other) and to people.
---

# PR standard: procedure for agents

This file is plain Markdown so any agent can follow it. Claude loads it as a skill; other agents reach it through
`AGENTS.md` at the repo root. The canonical rules are in
https://github.com/biglazygrog/.github/blob/main/PR_GUIDE.md, and the **pr-standard** GitHub check enforces them on
every PR, whoever opened it. If this file and PR_GUIDE.md disagree, PR_GUIDE.md wins.

PRs here are often written with AI agents, and code quality must not drop because of it. Your job is to make the PR easy to
review honestly: small, one kind of change, every claim checked, and a plain statement of what an agent wrote.

## 1. Before you write code: one PR, one type

Pick the type by the first question that answers yes:

| Ask, in this order | Type | Main code may change? |
|---|---|---|
| Does it correct behaviour or results that were wrong? | `fix` | Yes |
| Does it add something new to run or read (model, factor, test of the model, output, script, option)? | `feat` | Yes |
| Does it restructure code without changing any output? | `refactor` | Yes, outputs identical |
| Does it only add or change automated tests? | `test` | No |
| Does it only change documentation? | `docs` | No, and no other files |
| Does it only add or refresh input data, with no code change? | `data` | No |
| Is it upkeep: dependencies, environment, CI, tooling, formatting? | `chore` | No |

- If the work spans two types, make two branches and two PRs. A `fix` or `feat` may include its own tests and docs.
- Breaking (`!` after the type, and the Breaking box) whenever a user of the outputs will see something different.
- Main code is `src/` (or, without `src/`, code outside tests, scripts, docs). Scripts are `scripts/`, `research/`,
  `notebooks/`, `tools/`, `examples/`.
- Branch name: `type/short-topic`, e.g. `fix/missing-weeks`.

## 2. While writing code

- Change only what the task needs. No drive-by renames, reformatting or "while I was here" fixes: they go in their
  own PR.
- Every change in behaviour gets a test that fails without it. Run the full test suite, not just the new test.
- No dead code, commented-out code, debugging prints, hard-coded paths, or secrets.
- Do not duplicate logic that exists elsewhere in the repo; search before writing a helper.
- Update the README or docs the change makes wrong, in the same PR.
- Follow repo rules in README, CLAUDE.md or AGENTS.md (for example: registered tests are committed before a run;
  research results go in the research log).
- Keep it under 500 lines of main code and scripts. If it grows past that, stop and split.

## 3. Before opening the PR: measure and self-review

Run the same check GitHub runs, locally. It needs only Python and git:

```
curl -sL https://raw.githubusercontent.com/biglazygrog/.github/main/scripts/pr_check.py -o "$TMPDIR/pr_check.py"
python "$TMPDIR/pr_check.py" --base origin/main --head HEAD --title "type: what changes" --body-file pr_body.md
```

(Use any temporary folder; write `pr_body.md` outside the repo.) It prints the size, impact and every failed rule.
Fix all failures before opening the PR.

Then read your own diff top to bottom (`git diff origin/main...HEAD`) as a reviewer would, and ask:
- Does every changed line serve the stated purpose?
- Does the type match the diff?
- Would a reviewer understand each main-code change from the description alone?
- Did any output move? If so, is the PR marked breaking and are the moved numbers in "How it was checked"?

## 4. Writing the description

Use the template (it loads automatically on GitHub; source:
https://github.com/biglazygrog/.github/blob/main/PULL_REQUEST_TEMPLATE.md). Every section is required:

- **What and why**: plain words, the reason, and a link to the request or register entry.
- **Type**: tick exactly one, matching the title; tick Breaking only with `!` in the title.
- **Impact on main code**: modules and functions changed, and what a user of the outputs sees differently. "None"
  only if main code and config are untouched. If the check says `impact/material`, explain why each material change
  is needed.
- **Tests**: what was added and what each test catches; or `No new tests because: <reason>`.
- **How it was checked**: the exact commands and their results (e.g. `poetry run pytest`: 18 passed), outputs
  compared, numbers that moved, repo-specific checks.
- **AI involvement**: if you are an agent and wrote most of the change, tick **Agent-written**, and state below it
  what a person has checked line by line and what was checked only by tests or not at all. Never tick None or
  Assisted on a person's behalf; if you do not know what they checked, say "not yet reviewed by a person".

Report results faithfully: failing tests, skipped checks and things you could not verify are stated, not left out.

## 5. Reviewing a PR (as an agent or a person)

Read the whole diff, then the description, then verify:

1. **Type and scope**: the type matches the diff (section 1); nothing unrelated is included; it is not two PRs in one.
2. **Claims**: rerun the tests and the commands in "How it was checked"; for a `refactor`, confirm outputs are
   identical; for a breaking change, confirm the moved numbers.
3. **Correctness**: edge cases, missing data, off-by-one dates, look-ahead (data used before it was available),
   silent behaviour changes, error handling that hides failures.
4. **Quality**: duplicated logic, dead code, unclear names, magic numbers without a note, functions doing two jobs,
   tests that do not actually assert the behaviour.
5. **Size and impact**: for `impact/material`, every material change is justified; for `size/XL`, the PR should
   have been split, or says why not.
6. **AI involvement**: for agent-written PRs, every main-code line gets a person's read before merge.

Report each finding with file and line, what is wrong, and a concrete case where it fails. Separate must-fix from
suggestions. Do not approve your own PR, and do not merge a material PR without a second reviewer.
