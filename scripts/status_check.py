#!/usr/bin/env python3
"""Apply the status rule (METHOD.md, revised 2026-10-06)
to every record and write status-<as-of>.md.

The rule, measured on the main development branch:

  dead        last commit > 24 months ago
  dormant     last commit 6–24 months ago
  maintained  last commit < 6 months ago AND
                (commits in >= 3 of the last 4 completed calendar quarters
                 OR a versioned release with release notes / changelog entry
                    in the last 12 months)
  sporadic    last commit < 6 months ago, but neither condition holds

Commits by dependency/CI bots (dependabot, renovate, github-actions,
pre-commit-ci, any "[bot]" account) do not count; AI-assisted commits merged by
a maintainer do. Bare tags and automated rolling builds are not releases.

Commit histories are fetched as full commit-only clones (`--filter=tree:0`, no
file contents) into a cache directory, so a re-run is cheap. The script refuses
to fetch into anything in the cache that is not its own bare clone (a symlink
to a working repository, say). Release dates are not
fetched: "release with notes" needs a human to check the notes exist, so they
live in RELEASES below, taken from the records (compare them with snapshot.py
before trusting a re-run long after the records' retrieval dates).

Usage:  python3 scripts/status_check.py --cache <dir> [--as-of YYYY-MM-DD]
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

# id -> (clone URL, main development branch). The branch is the one the
# record measured; mirrors are named where the record's URL is not a git remote.
REPOS: dict[str, tuple[str, str]] = {
    "angelscript": ("https://github.com/anjo76/angelscript", "master"),
    "chaiscript": ("https://github.com/ChaiScript/ChaiScript", "develop"),
    "cpython": ("https://github.com/python/cpython", "main"),
    "daslang": ("https://github.com/GaijinEntertainment/daScript", "master"),
    "duktape": ("https://github.com/svaarala/duktape", "master"),
    "gravity": ("https://github.com/marcobambini/gravity", "master"),
    "jerryscript": ("https://github.com/jerryscript-project/jerryscript", "master"),
    "jinx": ("https://github.com/JamesBoer/Jinx", "development"),
    "libriscv": ("https://github.com/libriscv/libriscv", "master"),
    "lua": ("https://github.com/lua/lua", "master"),
    "luabridge3": ("https://github.com/kunitoki/LuaBridge3", "master"),
    "luajit": ("https://github.com/LuaJIT/LuaJIT", "v2.1"),  # official mirror of luajit.org/git
    "luau": ("https://github.com/luau-lang/luau", "master"),
    "nanobind": ("https://github.com/wjakob/nanobind", "master"),
    "pocketpy": ("https://github.com/pocketpy/pocketpy", "main"),
    "pybind11": ("https://github.com/pybind/pybind11", "master"),
    "quickjs": ("https://github.com/bellard/quickjs", "master"),
    "quirrel": ("https://github.com/GaijinEntertainment/quirrel", "master"),  # own record since 2026-10-09
    "sol2": ("https://github.com/ThePhD/sol2", "develop"),
    "squirrel": ("https://github.com/albertodemichelis/squirrel", "master"),
    "teascript": ("https://github.com/Florian-Thake/TeaScript-Cpp-Library", "main"),
    "wasmtime": ("https://github.com/bytecodealliance/wasmtime", "main"),
    "wren": ("https://github.com/wren-lang/wren", "main"),
}

# id -> (date of the latest versioned release WITH release notes or a changelog
# entry, what it was). None = no such release. Source: the record's
# latest_release field, compared with the release feeds on 2026-12-26.
RELEASES: dict[str, tuple[str, str] | None] = {
    "angelscript": ("2026-11-10", "2.39.0"),
    "chaiscript": ("2018-05-29", "v6.1.0 (since then only the automated `wasm-latest` prerelease)"),
    "cpython": ("2026-12-08", "3.15.3"),
    "daslang": ("2026-10-31", "0.6.5"),
    "duktape": ("2022-02-19", "2.7.0"),
    "gravity": ("2026-10-11", "0.9.9"),
    "jerryscript": ("2024-12-18", "v3.0.0"),
    "jinx": None,  # v1.3.11 (2026-08-09) is a bare tag: no GitHub Release, changelog not updated
    "libriscv": ("2026-12-25", "v1.23"),
    "lua": ("2026-08-03", "5.5.1"),
    "luabridge3": ("2026-11-23", "3.0-rc16"),
    "luajit": None,  # rolling by policy: no releases at all
    "luau": ("2026-12-18", "0.751 (weekly)"),
    "nanobind": ("2026-09-18", "v3.1.0"),
    "pocketpy": ("2026-12-12", "v2.2.1"),
    "pybind11": ("2026-08-06", "v3.1.0"),
    "quickjs": ("2026-06-04", "2026-06-04"),
    "quirrel": None,  # versions in the source (squirrel.h); last tag v4.6.0 2023-04-21, no release notes since
    "sol2": ("2025-02-25", "v3.5.0"),
    "squirrel": ("2022-02-10", "3.2"),
    "teascript": ("2026-12-12", "0.17.2"),
    "wasmtime": ("2026-12-22", "v52.0.1"),
    "wren": ("2021-04-08", "0.4.0"),
}

BOT_RE = re.compile(r"\[bot\]|dependabot|renovate|github-actions|pre-commit-ci", re.I)


def add_months(d: dt.date, n: int) -> dt.date:
    y, m = divmod(d.month - 1 + n, 12)
    y += d.year
    m += 1
    last = [31, 29 if (y % 4 == 0 and (y % 100 or y % 400 == 0)) else 28,
            31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1]
    return dt.date(y, m, min(d.day, last))


def last_quarters(as_of: dt.date, n: int = 4) -> list[tuple[int, int]]:
    """The n most recent *completed* calendar quarters before as_of, oldest first."""
    y, q = as_of.year, (as_of.month - 1) // 3 + 1
    out = []
    for _ in range(n):
        q -= 1
        if q == 0:
            y, q = y - 1, 4
        out.append((y, q))
    return out[::-1]


def fetch(cache: Path, rid: str, url: str, branch: str) -> Path:
    # Full history, commits only. Not --shallow-since: on 2026-10-06 it silently
    # dropped 5 of ChaiScript's 60 commits of 2026 (merged side branches).
    repo = cache / f"{rid}.git"
    if repo.is_symlink() or (repo.exists() and not (repo / "HEAD").is_file()):
        sys.exit(f"{repo} is not a bare clone made by this script — refusing to fetch into it")
    if repo.exists():
        subprocess.run(["git", "-C", str(repo), "fetch", "-q", "--filter=tree:0", "origin",
                        f"+{branch}:{branch}"], check=True)
        return repo
    subprocess.run(["git", "clone", "-q", "--bare", "--filter=tree:0", "--single-branch",
                    "--branch", branch, url, str(repo)], check=True)
    return repo


def commits(repo: Path, branch: str) -> list[dt.date]:
    out = subprocess.run(["git", "-C", str(repo), "log", "--format=%cs%x09%an%x09%ae", branch],
                         capture_output=True, text=True, check=True).stdout
    days = []
    for ln in out.splitlines():
        day, name, mail = ln.split("\t")
        if not BOT_RE.search(name + " " + mail):
            days.append(dt.date.fromisoformat(day))
    return days


def classify(days: list[dt.date], release: tuple[str, str] | None, as_of: dt.date) -> dict:
    last = max(days)
    quarters = last_quarters(as_of)
    per_q = {yq: 0 for yq in quarters}
    for d in days:
        yq = (d.year, (d.month - 1) // 3 + 1)
        if yq in per_q:
            per_q[yq] += 1
    active = sum(1 for v in per_q.values() if v)
    rel_ok = release is not None and dt.date.fromisoformat(release[0]) > add_months(as_of, -12)
    if last <= add_months(as_of, -24):
        label = "dead"
    elif last <= add_months(as_of, -6):
        label = "dormant"
    elif active >= 3 or rel_ok:
        label = "maintained"
    else:
        label = "sporadic"
    nxt = ""
    if label in ("maintained", "sporadic"):
        nxt = f"dormant from {add_months(last, 6)} without a new commit"
    elif label == "dormant":
        nxt = f"dead from {add_months(last, 24)} without a new commit"
    return {"label": label, "last": last, "age": (as_of - last).days, "per_q": per_q,
            "active": active, "rel_ok": rel_ok, "next": nxt,
            "basis": ("quarters" if active >= 3 else "release" if rel_ok else "")
            if label == "maintained" else ""}


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--cache", required=True, type=Path,
                    help="directory for the commit-only clones (keep it out of the repo)")
    ap.add_argument("--as-of", type=dt.date.fromisoformat, default=dt.date.today())
    ap.add_argument("--only", nargs="*", help="record ids to check (default: all)")
    a = ap.parse_args(argv)
    a.cache.mkdir(parents=True, exist_ok=True)
    quarters = last_quarters(a.as_of)
    qname = [f"Q{q} {y}" for y, q in quarters]

    rows = []
    for rid, (url, branch) in sorted(REPOS.items()):
        if a.only and rid not in a.only:
            continue
        print(f"  {rid} …", file=sys.stderr)
        repo = fetch(a.cache, rid, url, branch)
        res = classify(commits(repo, branch), RELEASES.get(rid), a.as_of)
        rows.append((rid, url, branch, res))

    lines = [f"# Status check — as of {a.as_of}", "",
             f"Generated by `scripts/status_check.py --as-of {a.as_of}`. "
             "Do not edit by hand; re-run the script. The rule is in the script's docstring "
             "and in METHOD.md (revised 2026-10-06).", "",
             f"Quarters counted: {', '.join(qname)} (the last four completed calendar quarters). "
             "Commit dates are committer dates on the branch named; dependency/CI bot commits "
             "excluded. *Release* = the latest versioned release with notes, from the record — "
             "not re-fetched here.", "",
             "| Entry | Status | Basis | Last commit | Age (days) | "
             + " | ".join(qname) + " | Active quarters | Latest release with notes | Next change |",
             "|" + "---|" * (8 + len(qname))]
    for rid, url, branch, r in rows:
        rel = RELEASES.get(rid)
        reltxt = f"{rel[1]} ({rel[0]})" if rel else "none"
        lines.append(f"| {rid} | **{r['label']}** | {r['basis'] or '—'} | {r['last']} | {r['age']} | "
                     + " | ".join(str(r["per_q"][q]) for q in quarters)
                     + f" | {r['active']}/4 | {reltxt}{' ✓' if r['rel_ok'] else ''} | {r['next'] or '—'} |")
    lines += ["", "Branches and remotes:", ""]
    lines += [f"- {rid}: `{url}` @ `{branch}`" for rid, url, branch, _ in rows]
    lines += ["", "```status-data",
              "id\tlabel\tbasis\tlast_commit\tage_days\tactive_quarters\tnext"]
    lines += [f"{rid}\t{r['label']}\t{r['basis']}\t{r['last']}\t{r['age']}\t{r['active']}\t{r['next']}"
              for rid, _, _, r in rows]
    lines += ["```", ""]
    out = HERE / f"status-{a.as_of}.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {out.relative_to(HERE.parent.parent)}", file=sys.stderr)
    for rid, _, _, r in rows:
        print(f"{rid:12} {r['label']:10} {r['basis']:9} last {r['last']} "
              f"q={[r['per_q'][q] for q in quarters]} {r['next']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
