# Pull request standard

Applies to every repository under `biglazygrog`, whoever opens the PR: a person or an AI agent. The aim is that a
reviewer knows, before reading a line, what kind of change this is, how big it is, whether it touches the main code,
and how much of it a person has actually checked.

Three pieces enforce it:
- `PULL_REQUEST_TEMPLATE.md` (in this repo) is the default description for every repo without its own template.
- The **pr-standard** check (`.github/workflows/pr-standard.yml`) runs on every PR. It measures the diff, labels the
  PR by size and impact, posts a summary comment, and fails when a rule below is broken.
- The **pr-standard** Claude skill (`skill/pr-standard/SKILL.md`, copied into each repo's `.claude/skills`) is how AI
  agents write and review PRs to this standard.

## 1. One PR, one type

Title: `type: what changes`, in plain words, e.g. `fix: missing weeks dropped from the rolling beta`. Optional scope:
`feat(edgar): ...`. Add `!` after the type when the PR changes existing outputs or model behaviour (`fix!: ...`).

Pick the type by the first question that answers yes:

| Ask, in this order | Type | Main code may change? |
|---|---|---|
| Does it correct behaviour or results that were wrong (a bug, a wrong number, a crash)? | `fix` | Yes |
| Does it add something new a user can run or read: a model, factor, test of the model, output, script, option? | `feat` | Yes |
| Does it change the structure of code without changing any output (same numbers, same files)? | `refactor` | Yes, outputs must be identical |
| Does it only add or change automated tests? | `test` | No |
| Does it only change documentation (README, docs/, comments in .md, logs of research)? | `docs` | No, and no other files |
| Does it only add or refresh input data (workbooks, CSV, pulls), with no code change? | `data` | No |
| Is it upkeep of the repo itself: dependencies, environment, CI, tooling, formatting, .gitignore? | `chore` | No |

Rules that follow from the table, and that the check enforces:
- `chore`, `data` and `test` PRs must not touch main code. If they do, the PR is really a `fix`, `feat` or
  `refactor`, or it must be split.
- `docs` PRs touch documentation only.
- A PR that does two of these (a fix and a feature, a refactor and a fix) is split into two PRs. The one exception: a
  `fix` or `feat` includes its own tests and its own documentation.
- A `refactor` must show the outputs did not move (how it was checked: the comparison that was run).

**Breaking (`!`)** is separate from the type: tick it, and add `!` to the title, whenever a user of the outputs will see
something different (a number, a sheet, a chart, a file name, a default). The box and the `!` must agree.

## 2. Size: how much code is added

The check counts lines added and deleted, by category:

| Category | What it covers |
|---|---|
| Main code | Code in `src/` (or, in a repo without `src/`, code outside the folders below). This is the code the model runs. |
| Scripts | Code in `scripts/`, `research/`, `notebooks/`, `tools/`, `examples/` |
| Tests | `tests/`, `test_*.py`, `*_test.py`, `conftest.py` |
| Config | `config/`, and `.yaml`, `.toml`, `.ini`, `.cfg`, `.json` files inside `src/` (model settings and inputs). Tool settings at the repo root (`poetry.toml`, `ruff.toml`) count as Other |
| Dependencies | `pyproject.toml`, `environment.yml`, `requirements*.txt` and lock files (lock files are listed but their lines not counted) |
| Docs | `.md`, `.rst`, `.tex`, `.txt`, `.bib`, `docs/` |
| Data | `data/` and data files (`.csv`, `.xlsx`, `.parquet`, `.pkl`, ...) |
| CI | `.github/` |

The size label comes from **main code plus scripts** (lines added + deleted, tests excluded):

| Label | Lines | Expectation |
|---|---|---|
| `size/XS` | up to 10 | |
| `size/S` | 11 to 50 | |
| `size/M` | 51 to 200 | |
| `size/L` | 201 to 500 | Reviewer reads it in more than one sitting |
| `size/XL` | over 500 | Split it, or say in "What and why" why it cannot be split |

## 3. Impact on main code

The check sets an impact level from the diff:

- `impact/none`: main code, config and dependencies untouched.
- `impact/minor`: main code changed by fewer than 50 lines, no main-code file deleted or renamed, config and
  dependencies untouched.
- `impact/material`: any of
  - 50 or more lines of main code added or deleted;
  - a main-code file deleted or renamed;
  - config changed (model settings or inputs);
  - dependencies changed (package versions can move results);
  - the PR is marked breaking (`!`).

The "Impact on main code" section of the description says which modules and functions change and what a user of the
outputs will see differently. "None" is only allowed when main code and config are untouched. For a material PR, it
explains why each material change is needed.

## 4. Tests

Every change in behaviour comes with a test that would fail without it. If main code changes by more than 10 lines and
no test file changes, the description must contain a line `No new tests because: <reason>`.

## 5. AI involvement

Tick exactly one:
- **None**: written by a person.
- **Assisted**: a person wrote it with AI suggestions and read every line before opening the PR.
- **Agent-written**: an AI agent wrote most of it. Below the box, say what a person checked line by line and what was
  checked only by tests or not at all.

This is not a judgement on AI code. It tells the reviewer where to spend their attention.

## 6. Review

- Nobody merges their own material PR without a second read: a person, or a review agent run with the pr-standard
  skill, whose findings are answered in the PR.
- Agent-written PRs get a person's review of every main-code line before merge. Exception: a repository may let agents
  merge PRs for a task the owner approved in writing beforehand, if its rules require all of: passing tests on GitHub, a
  review of every line by a separate agent on the exact commit merged, and a merge command that refuses otherwise.
  Changes to rules, permissions or checks are never covered by the exception.
- The reviewer checks the claims, not only the code: rerun the tests, check the type matches the diff, check a
  `refactor` really leaves the outputs unchanged, and check the "How it was checked" numbers.
- Repo-specific checks (for example a package self-check, template round-trips, registered tests committed before a
  run) are listed in each repo's README and named in "How it was checked".

## What the check fails on

1. Title not `type: description` with a type from section 1.
2. A required section left empty: What and why, Type, Impact on main code, Tests, How it was checked, AI involvement.
3. Not exactly one type ticked, or the ticked type differs from the title.
4. Breaking box and `!` in the title disagree.
5. Not exactly one AI involvement box ticked; or Agent-written with nothing said about what a person checked.
6. The diff contradicts the type (section 1 rules).
7. Main code changed by more than 10 lines with no test change and no `No new tests because:` line.
8. Impact section says "None" while main code or config changed; or a material PR with an impact section under 40
   characters.

It warns (does not fail) on `size/XL`, on a dependency spec changed without its lock file, and on every `refactor`
(reminding the reviewer to confirm outputs are identical).
