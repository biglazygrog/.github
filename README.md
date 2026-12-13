# biglazygrog/.github

Account-wide defaults for every `biglazygrog` repository.

| File | Role |
|---|---|
| `PR_GUIDE.md` | The pull request standard: types, size, impact on main code, tests, AI involvement, review |
| `PULL_REQUEST_TEMPLATE.md` | Default PR description for every repo that has no template of its own |
| `.github/workflows/pr-standard.yml` | Reusable check: measures the diff, labels size and impact, comments, fails on broken rules |
| `scripts/pr_check.py` | The check itself (standard-library Python); runs locally too |
| `callers/pr-standard.yml` | Copy to `.github/workflows/pr-standard.yml` in a repo to switch the check on |
| `skill/pr-standard/SKILL.md` | Procedure for agents writing and reviewing PRs (source of each repo's copy) |
| `callers/AGENTS.md` | Snippet each repo's `AGENTS.md` carries, so non-Claude agents find the procedure |

## Adding a repo

1. Copy `callers/pr-standard.yml` to `<repo>/.github/workflows/pr-standard.yml`.
2. Copy `skill/pr-standard/SKILL.md` to `<repo>/.claude/skills/pr-standard/SKILL.md`.
3. Add the section in `callers/AGENTS.md` to `<repo>/AGENTS.md` (create it if missing).
4. Delete any `<repo>/.github/pull_request_template.md`, since a repo's own template overrides the default here.

## Changing the standard

Change `PR_GUIDE.md` first, then the template, the check and the skill to match, in one PR here. Then copy the skill
to each repo. The check always runs from `main` here, so a change to it applies to every repo at once.

## Run the check locally

```
python scripts/pr_check.py --base origin/main --head HEAD --title "fix: ..." --body-file body.md
```
