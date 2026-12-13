<!-- Rules: https://github.com/biglazygrog/.github/blob/main/PR_GUIDE.md
Title: `type: what changes`, e.g. `fix: missing weeks dropped from the rolling beta`. Add ! after the type if the PR
changes existing outputs or model behaviour (`fix!: ...`). The pr-standard check measures the diff, labels size and
impact, and fails if a section below is left empty or contradicts the diff. -->

## What and why
<!-- What changes, in plain words, and the reason. Link the issue, request or register entry. -->


## Type
<!-- Tick exactly one; it must match the title. Definitions: PR_GUIDE.md section 1. -->
- [ ] fix: corrects behaviour or results that were wrong
- [ ] feat: adds something new to run or read (model, factor, test of the model, output, script, option)
- [ ] refactor: restructures code; outputs identical (say below how that was confirmed)
- [ ] test: adds or changes automated tests only; no main code
- [ ] docs: documentation only; no other files
- [ ] data: adds or refreshes input data only; no code
- [ ] chore: dependencies, environment, CI, tooling; no main code

- [ ] **Breaking (!)**: a user of the outputs will see something different (numbers, sheets, charts, files, defaults)

## Impact on main code
<!-- Which modules and functions change, and what a user of the outputs will see differently. Write "None" only if
main code and config are untouched. If the check labels this impact/material, say why each material change is needed. -->


## Tests
<!-- Tests added or changed, and what each one would catch. If main code changed without a test, write:
No new tests because: <reason> -->


## How it was checked
<!-- Commands run and their result (e.g. `poetry run pytest`: 18 passed), outputs compared, numbers that moved,
repo-specific checks from the README. -->


## AI involvement
<!-- Tick exactly one. -->
- [ ] None: written by a person
- [ ] Assisted: a person wrote it with AI suggestions and read every line
- [ ] Agent-written: an AI agent wrote most of it
<!-- If agent-written: what did a person check line by line, and what was checked only by tests or not at all? -->


## Research (only if a registered test or result is involved)
- Register entry and commit:
- Research log entry:
- Result in one line:
