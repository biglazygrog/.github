"""pr-standard check (rules: PR_GUIDE.md). Measures a PR's diff by category, sets size and impact, and checks the title
and description against the standard. Standard library only.

In GitHub Actions (the pr-standard workflow):
    python pr_check.py --github
Locally, before opening a PR (any agent or person):
    python pr_check.py --base origin/main --head HEAD --title "fix: ..." --body-file body.md
Exit code 1 when a rule fails.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import PurePosixPath

TYPES = ["fix", "feat", "refactor", "test", "docs", "data", "chore"]
TITLE_RE = re.compile(r"^(?P<type>[a-z]+)(\([^)]+\))?(?P<bang>!)?: \S.{4,}$")
NO_MAIN_CODE = {"test", "docs", "data", "chore"}

CODE_EXT = {".py", ".pyx", ".ipynb", ".js", ".ts", ".tsx", ".r", ".sql", ".sh", ".ps1", ".bat", ".jl", ".c", ".h",
            ".cpp", ".rs", ".go", ".java", ".m", ".do", ".vba", ".bas"}
DOC_EXT = {".md", ".rst", ".tex", ".txt", ".bib"}
DATA_EXT = {".csv", ".tsv", ".xlsx", ".xlsm", ".xls", ".parquet", ".pkl", ".pickle", ".feather", ".h5", ".hdf5",
            ".zip", ".gz", ".dta", ".sav", ".npy", ".npz"}
CONFIG_EXT = {".yaml", ".yml", ".toml", ".ini", ".cfg", ".json"}
DEPS_SPEC = {"pyproject.toml", "environment.yml", "environment.yaml", "setup.py", "setup.cfg", "Pipfile",
             "package.json"}
LOCK_FILES = {"poetry.lock", "uv.lock", "Pipfile.lock", "package-lock.json", "yarn.lock", "pnpm-lock.yaml"}
SCRIPT_DIRS = {"scripts", "research", "notebooks", "tools", "examples"}
CATEGORIES = ["main", "scripts", "tests", "config", "deps", "docs", "data", "ci", "other"]
LABEL = {"main": "Main code", "scripts": "Scripts", "tests": "Tests", "config": "Config", "deps": "Dependencies",
         "docs": "Docs", "data": "Data", "ci": "CI", "other": "Other"}
SIZES = [(10, "XS"), (50, "S"), (200, "M"), (500, "L")]
MATERIAL_LINES, TEST_TRIGGER_LINES, MIN_IMPACT_CHARS = 50, 10, 40
MARKER = "<!-- pr-standard -->"


# ----------------------------------------------------------------------------------------------------------- diff
def git(*args: str) -> str:
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True, encoding="utf-8").stdout


def has_src(ref: str) -> bool:
    return bool(git("ls-tree", "-d", "--name-only", ref, "src").strip())


def categorise(path: str, src_layout: bool) -> str:
    p = PurePosixPath(path)
    parts, name, ext = p.parts, p.name, p.suffix.lower()
    if parts[0] == ".github":
        return "ci"
    if name in LOCK_FILES or name in DEPS_SPEC or name.startswith("requirements") and ext == ".txt":
        return "deps"
    is_code = ext in CODE_EXT
    if is_code and ({"tests", "test"} & set(parts[:-1]) or name.startswith("test_") or name.endswith("_test.py")
                    or name == "conftest.py"):
        return "tests"
    if parts[0] == "data" or ext in DATA_EXT:
        return "data"
    if parts[0] == "docs" or ext in DOC_EXT:
        return "docs"
    if parts[0] == "config" or (ext in CONFIG_EXT and parts[0] == "src"):
        return "config"                      # model settings; root tool files (poetry.toml, ruff.toml) are "other"
    if is_code:
        if parts[0] in SCRIPT_DIRS:
            return "scripts"
        if src_layout:
            return "main" if parts[0] == "src" else "scripts"
        return "main"
    return "other"


def diff_stats(base: str, head: str) -> dict:
    """Per category: files, lines added and deleted (lock files: files only), plus deleted/renamed main-code files."""
    rng = f"{base}...{head}"
    src_layout = has_src(head)
    stats = {c: {"files": 0, "added": 0, "deleted": 0} for c in CATEGORIES}
    files = []
    tok = git("diff", "--numstat", "-z", "-M", rng).split("\0")
    i = 0
    while i < len(tok):
        if not tok[i]:
            i += 1
            continue
        a, d, path = tok[i].split("\t", 2)
        if path == "":                       # rename: old and new path follow
            path = tok[i + 2]
            i += 3
        else:
            i += 1
        cat = categorise(path, src_layout)
        binary = a == "-"
        counted = not binary and PurePosixPath(path).name not in LOCK_FILES
        s = stats[cat]
        s["files"] += 1
        if counted:
            s["added"] += int(a)
            s["deleted"] += int(d)
        files.append({"path": path, "cat": cat, "binary": binary})
    removed = []
    tok = git("diff", "--name-status", "-z", "-M", rng).split("\0")
    i = 0
    while i < len(tok):
        st = tok[i]
        if not st:
            i += 1
            continue
        if st[0] in "RC":
            old, i = tok[i + 1], i + 3
            if categorise(old, src_layout) == "main" and st[0] == "R":
                removed.append(f"{old} (renamed)")
        else:
            path, i = tok[i + 1], i + 2
            if st[0] == "D" and categorise(path, src_layout) == "main":
                removed.append(f"{path} (deleted)")
    return {"stats": stats, "files": files, "removed_main": removed, "src_layout": src_layout}


def lines(s: dict) -> int:
    return s["added"] + s["deleted"]


def size_label(n: int) -> str:
    return next((lab for cap, lab in SIZES if n <= cap), "XL")


# ----------------------------------------------------------------------------------------------------------- body
def sections(body: str) -> dict[str, str]:
    body = re.sub(r"<!--.*?-->", "", body or "", flags=re.S)
    out, cur = {}, None
    for line in body.splitlines():
        m = re.match(r"^##\s+(.+?)\s*$", line)
        if m:
            cur = m.group(1).lower()
            out[cur] = ""
        elif cur is not None:
            out[cur] += line + "\n"
    return {k: v.strip() for k, v in out.items()}


def find(secs: dict[str, str], prefix: str) -> str | None:
    return next((v for k, v in secs.items() if k.startswith(prefix)), None)


def ticked(text: str) -> list[str]:
    return [m.group(1).strip() for m in re.finditer(r"^\s*[-*]\s*\[[xX]\]\s*(.+)$", text or "", flags=re.M)]


def unticked_text(text: str) -> str:
    """Section text without checkbox lines (what the author wrote around the boxes)."""
    return "\n".join(l for l in (text or "").splitlines() if not re.match(r"^\s*[-*]\s*\[[ xX]\]", l)).strip()


# ----------------------------------------------------------------------------------------------------------- rules
def evaluate(title: str, body: str, d: dict) -> dict:
    st = d["stats"]
    fails, warns = [], []
    main_n, code_n = lines(st["main"]), lines(st["main"]) + lines(st["scripts"])
    main_touched = st["main"]["files"] > 0
    config_touched = st["config"]["files"] > 0
    deps_spec = [f["path"] for f in d["files"] if f["cat"] == "deps" and PurePosixPath(f["path"]).name not in LOCK_FILES]
    deps_lock = [f["path"] for f in d["files"] if PurePosixPath(f["path"]).name in LOCK_FILES]

    # title
    m = TITLE_RE.match(title.strip())
    ttype, bang = (m.group("type"), bool(m.group("bang"))) if m else (None, False)
    if not m or ttype not in TYPES:
        fails.append(f"Title must be `type: description` with type one of {', '.join(TYPES)} "
                     f"(got `{title.strip()}`).")
        ttype = ttype if ttype in TYPES else None

    # sections
    secs = sections(body)
    req = {"what and why": "What and why", "type": "Type", "impact on main code": "Impact on main code",
           "tests": "Tests", "how it was checked": "How it was checked", "ai involvement": "AI involvement"}
    for key, name in req.items():
        if not find(secs, key):
            fails.append(f"Section **{name}** is missing or empty.")

    # type boxes
    tsec = find(secs, "type") or ""
    boxes = ticked(tsec)
    types_ticked = [t for t in TYPES if any(re.match(rf"^\**{t}\b", b, flags=re.I) for b in boxes)]
    breaking_box = any(re.match(r"^\**\s*breaking", b, flags=re.I) for b in boxes)
    if len(types_ticked) != 1:
        fails.append(f"Tick exactly one type (ticked: {', '.join(types_ticked) or 'none'}).")
    elif ttype and types_ticked[0] != ttype:
        fails.append(f"Ticked type `{types_ticked[0]}` differs from the title type `{ttype}`.")
    if breaking_box != bang:
        fails.append("Breaking box and `!` in the title must agree "
                     f"(box {'ticked' if breaking_box else 'not ticked'}, title {'has' if bang else 'has no'} `!`).")
    ptype = ttype or (types_ticked[0] if len(types_ticked) == 1 else None)

    # AI involvement
    asec = find(secs, "ai involvement") or ""
    ai = [b for b in ticked(asec) if re.match(r"^\**(none|assisted|agent)", b, flags=re.I)]
    if len(ai) != 1:
        fails.append("Tick exactly one AI involvement box.")
    elif ai[0].lower().lstrip("*").startswith("agent") and len(unticked_text(asec)) < 20:
        fails.append("Agent-written: say below the box what a person checked line by line, and what was checked "
                     "only by tests or not at all.")
    ai_level = ai[0].split(":")[0].strip("* ") if len(ai) == 1 else "not stated"

    # impact
    reasons = []
    if main_n >= MATERIAL_LINES:
        reasons.append(f"{main_n} lines of main code changed (>= {MATERIAL_LINES})")
    if d["removed_main"]:
        reasons.append("main-code files removed or renamed: " + ", ".join(d["removed_main"]))
    if config_touched:
        reasons.append("config changed: " + ", ".join(f["path"] for f in d["files"] if f["cat"] == "config"))
    if deps_spec or deps_lock:
        reasons.append("dependencies changed: " + ", ".join(deps_spec + deps_lock))
    if bang or breaking_box:
        reasons.append("marked breaking")
    impact = "material" if reasons else ("minor" if main_touched else "none")
    isec = find(secs, "impact on main code") or ""
    if (main_touched or config_touched) and re.match(r"^(none|n/?a)\b", isec, flags=re.I):
        fails.append("Impact section says None, but main code or config changed.")
    if impact == "material" and isec and len(isec) < MIN_IMPACT_CHARS:
        fails.append(f"Material impact: explain in **Impact on main code** why each material change is needed "
                     f"(at least {MIN_IMPACT_CHARS} characters).")

    # type vs diff
    if ptype in NO_MAIN_CODE and main_touched:
        fails.append(f"`{ptype}` PRs must not change main code ({st['main']['files']} main-code files changed). "
                     "Use fix, feat or refactor, or split the PR.")
    if ptype == "docs":
        other = [f["path"] for f in d["files"] if f["cat"] != "docs"]
        if other:
            fails.append("`docs` PRs change documentation only; also changed: " + ", ".join(other[:8]))
    if ptype == "data" and lines(st["scripts"]) > 0:
        fails.append("`data` PRs must not change code; scripts changed. Use chore, fix or feat, or split the PR.")
    if ptype == "refactor":
        warns.append("Refactor: reviewer, confirm the outputs are identical (see How it was checked).")
    if ptype in ("fix", "feat") and code_n == 0 and not config_touched:
        warns.append(f"`{ptype}` with no code or config change: check the type.")

    # tests
    if main_n > TEST_TRIGGER_LINES and st["tests"]["files"] == 0:
        if not re.search(r"No new tests because:\s*\S{3,}", re.sub(r"<!--.*?-->", "", body or "", flags=re.S)):
            fails.append(f"Main code changed by {main_n} lines with no test change: add tests, or write "
                         "`No new tests because: <reason>` in Tests.")

    # warnings
    size = size_label(code_n)
    if size == "XL":
        warns.append(f"size/XL ({code_n} lines of code): split it, or say in What and why why it cannot be split.")
    if deps_spec and not deps_lock and any(PurePosixPath(p).name == "pyproject.toml" for p in deps_spec):
        warns.append("pyproject.toml changed without a lock file change: is the lock file up to date?")
    if any(f["binary"] and f["cat"] == "data" for f in d["files"]):
        warns.append("Binary data files changed: their line counts are not measured.")

    return {"type": ptype, "breaking": bang or breaking_box, "size": size, "code_lines": code_n, "impact": impact,
            "reasons": reasons, "ai": ai_level, "fails": fails, "warns": warns}


def report(r: dict, d: dict) -> str:
    st = d["stats"]
    rows = "\n".join(f"| {LABEL[c]} | {s['files']} | +{s['added']} | -{s['deleted']} |"
                     for c, s in st.items() if s["files"])
    verdict = "FAIL" if r["fails"] else "PASS"
    out = [MARKER, f"### PR standard: {verdict}", "",
           f"**Type** `{r['type'] or '?'}`{' (breaking)' if r['breaking'] else ''} · "
           f"**Size** `size/{r['size']}` ({r['code_lines']} lines of main code and scripts) · "
           f"**Impact** `impact/{r['impact']}` · **AI involvement** {r['ai']}", "",
           "| Category | Files | Added | Deleted |", "|---|---|---|---|", rows or "| (no changes) | 0 | 0 | 0 |", ""]
    if r["reasons"]:
        out += ["**Why material:**"] + [f"- {x}" for x in r["reasons"]] + [""]
    if r["fails"]:
        out += ["**Must fix:**"] + [f"- {x}" for x in r["fails"]] + [""]
    if r["warns"]:
        out += ["**Check:**"] + [f"- {x}" for x in r["warns"]] + [""]
    out.append("Rules: [PR_GUIDE.md](https://github.com/biglazygrog/.github/blob/main/PR_GUIDE.md). "
               "Main code is " + ("`src/`" if d["src_layout"] else "code outside tests, scripts and docs") +
               "; lock files are listed but not counted.")
    return "\n".join(out)


# ----------------------------------------------------------------------------------------------------------- GitHub
def api(method: str, url: str, token: str, data: dict | None = None):
    req = urllib.request.Request(url if url.startswith("http") else f"https://api.github.com{url}", method=method,
                                 data=json.dumps(data).encode() if data is not None else None,
                                 headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                                          "X-GitHub-Api-Version": "2022-11-28"})
    with urllib.request.urlopen(req) as resp:
        raw = resp.read()
        return json.loads(raw) if raw else None


def publish(r: dict, text: str) -> None:
    ev = json.load(open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8"))
    repo, num, token = os.environ["GITHUB_REPOSITORY"], ev["pull_request"]["number"], os.environ["GITHUB_TOKEN"]
    comments = api("GET", f"/repos/{repo}/issues/{num}/comments?per_page=100", token)
    mine = next((c for c in comments if MARKER in (c.get("body") or "")), None)
    if mine:
        api("PATCH", f"/repos/{repo}/issues/comments/{mine['id']}", token, {"body": text})
    else:
        api("POST", f"/repos/{repo}/issues/{num}/comments", token, {"body": text})
    want = {f"size/{r['size']}", f"impact/{r['impact']}"}
    current = {l["name"] for l in api("GET", f"/repos/{repo}/issues/{num}/labels", token)}
    for old in current - want:
        if old.startswith(("size/", "impact/")):
            api("DELETE", f"/repos/{repo}/issues/{num}/labels/{urllib.request.quote(old, safe='')}", token)
    if want - current:
        api("POST", f"/repos/{repo}/issues/{num}/labels", token, {"labels": sorted(want - current)})
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(text.replace(MARKER, "") + "\n")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--github", action="store_true", help="read the PR from the Actions event and publish results")
    ap.add_argument("--base", default="origin/main")
    ap.add_argument("--head", default="HEAD")
    ap.add_argument("--title", default="")
    ap.add_argument("--body-file")
    a = ap.parse_args()
    if a.github:
        ev = json.load(open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8"))["pull_request"]
        base, head, title, body = ev["base"]["sha"], ev["head"]["sha"], ev["title"], ev.get("body") or ""
    else:
        base, head, title = a.base, a.head, a.title
        body = open(a.body_file, encoding="utf-8").read() if a.body_file else ""
    d = diff_stats(base, head)
    r = evaluate(title, body, d)
    text = report(r, d)
    if a.github:
        publish(r, text)
    sys.stdout.reconfigure(encoding="utf-8")
    print(text)
    return 1 if r["fails"] else 0


if __name__ == "__main__":
    sys.exit(main())
