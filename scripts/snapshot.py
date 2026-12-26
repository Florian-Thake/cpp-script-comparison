#!/usr/bin/env python3
"""Collect the fast-changing facts of every compared project, without a model.

For each
project it fetches the release feed, the star count and the vcpkg / Conan
versions, and writes snapshots/<date>.json. Compared
with the previous snapshot it prints which projects need a closer look.

Everything fetched is untrusted. Only values that match a strict pattern
(version, ISO date, integer) are kept; no text of a page, a release title or a
README is ever stored or printed. So nothing written on a project page can reach
the model through this script.

Commit activity and the status label are status_check.py's job; run it after
updating its RELEASES from this snapshot.

It also watches the community list of embeddable script languages: the diff names
repositories that are new on it. `--candidate owner/repo …` prints the same
checked facts for a possible new entry.

Usage:  python3 scripts/snapshot.py [--diff-only | --candidate owner/repo …]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "snapshots"
sys.path.insert(0, str(HERE))
from status_check import REPOS  # noqa: E402

# Watched beside the 23 records: named in the article's prose or in a record.
EXTRA = {
    "quickjs-ng": "quickjs-ng/quickjs", "pluto": "PlutoLang/Pluto", "luabridge2": "vinniefalco/LuaBridge",
    "extism-cpp": "extism/cpp-sdk", "wasm3": "wasm3/wasm3", "wamr": "bytecodealliance/wasm-micro-runtime",
    "wasmer": "wasmerio/wasmer", "cling": "root-project/cling", "bolt": "Beariish/bolt", "mruby": "mruby/mruby",
    "janet": "janet-lang/janet", "umka": "vtereshkov/umka-lang", "berry": "berry-lang/berry",
    "chibi-scheme": "ashinn/chibi-scheme", "toy": "Ratstail91/Toy",
}
VCPKG = {k: k for k in ("angelscript", "chaiscript", "duktape", "jerryscript", "jinx", "lua", "luabridge3", "luajit",
                        "luau", "nanobind", "pocketpy", "pybind11", "quickjs-ng", "sol2", "squirrel", "wren", "teascript")}
CONAN = {k: k for k in ("angelscript", "chaiscript", "duktape", "jerryscript", "lua", "luau", "luajit", "nanobind",
                        "pybind11", "quickjs", "sol2", "squirrel", "teascript")}

VERSION = re.compile(r"(?<![\w.])v?(\d{1,4}(?:[.-]\d{1,5}){1,3}(?:[-.]?(?:rc|alpha|beta|a|b)[.-]?\d{0,3})?)(?![\w])", re.I)
DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
PRE = re.compile(r"rc|alpha|beta|\da\d|\db\d", re.I)


def get(url: str) -> str | None:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; release-check)"})
    for attempt in (1, 2):
        try:
            with urllib.request.urlopen(req, timeout=25) as r:
                return r.read(3_000_000).decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return ""                       # a real answer: not there
        except OSError:
            pass
        time.sleep(3 * attempt)
    return None                                 # no answer: keep it apart from "not there"


def releases(slug: str) -> list[dict] | None:
    """The newest releases as {version, date, pre}; a title without a version is dropped."""
    feed = get(f"https://github.com/{slug}/releases.atom")
    if feed is None:
        return None
    out = []
    for entry in re.findall(r"<entry>(.*?)</entry>", feed, re.S)[:10]:
        tag = re.search(r'/releases/tag/([^"<]{1,80})"', entry)
        day = re.search(r"<updated>(\d{4}-\d{2}-\d{2})", entry)
        m = VERSION.search((tag.group(1) if tag else "").replace("%2B", "+").split("/")[-1])
        if m and day and DAY.match(day.group(1)):
            out.append({"version": m.group(1), "date": day.group(1), "pre": bool(PRE.search(m.group(1)))})
    return out


def stars(slug: str) -> int | None:
    m = re.search(r'"stargazerCount":(\d{1,8})\b', get(f"https://github.com/{slug}") or "")
    return int(m.group(1)) if m else None


def vcpkg(port: str) -> str | None:
    text = get(f"https://raw.githubusercontent.com/microsoft/vcpkg/master/ports/{port}/vcpkg.json")
    if text is None:
        return None
    m = re.search(r'"version(?:-semver|-date|-string)?"\s*:\s*"([0-9A-Za-z.+-]{1,40})"', text)
    return m.group(1) if m else "none"


def conan(recipe: str) -> str | None:
    text = get(f"https://raw.githubusercontent.com/conan-io/conan-center-index/master/recipes/{recipe}/config.yml")
    if text is None:
        return None
    found = re.findall(r'^\s+"?([0-9][0-9A-Za-z.+-]{0,39})"?:\s*$', text, re.M)
    # the recipe's versions are not always listed newest first
    return max(found, key=lambda v: [int(x) for x in re.findall(r"\d+", v)]) if found else "none"


COMMUNITY_LIST = "https://raw.githubusercontent.com/dbohdan/embedded-scripting-languages/master/README.md"
SLUG = re.compile(r"github\.com/([A-Za-z0-9-]{1,39}/[A-Za-z0-9._-]{1,60})")


def community_list() -> list[str] | None:
    text = get(COMMUNITY_LIST)
    return sorted({m.rstrip(".") for m in SLUG.findall(text)}) if text else None


def last_commit(slug: str) -> str | None:
    m = re.search(r"<entry>.*?<updated>(\d{4}-\d{2}-\d{2})", get(f"https://github.com/{slug}/commits.atom") or "", re.S)
    return m.group(1) if m else None


def candidate(slug: str) -> str:
    if not SLUG.fullmatch("github.com/" + slug):
        return "not a repository name"
    rel = [r for r in releases(slug) or [] if not r["pre"]]
    return (f"{slug}: last commit {last_commit(slug)}, stars {stars(slug)}, "
            + (f"latest release {rel[0]['version']} ({rel[0]['date']})" if rel else "no versioned release"))


def collect() -> dict:
    slugs = {rid: re.sub(r"^https://github\.com/", "", url) for rid, (url, _b) in REPOS.items()} | EXTRA
    data = {}
    for rid, slug in sorted(slugs.items()):
        print(f"  {rid} …", file=sys.stderr)
        row = {"repo": slug, "releases": releases(slug), "stars": stars(slug)}
        if rid in VCPKG:
            row["vcpkg"] = vcpkg(VCPKG[rid])
        if rid in CONAN:
            row["conan"] = conan(CONAN[rid])
        data[rid] = row
        time.sleep(1)
    data["_community_list"] = community_list()
    return data


def diff(old: dict, new: dict) -> list[str]:
    """One line per project and changed field. Stars alone never ask for a look."""
    lines = []
    for slug in sorted(set(new.get("_community_list") or []) - set(old.get("_community_list") or [])):
        if old.get("_community_list"):
            lines.append(f"community list: new entry https://github.com/{slug}")
    for rid, n in new.items():
        if rid.startswith("_"):
            continue
        o = old.get(rid)
        if o is None:
            lines.append(f"{rid}: new in the watch list")
            continue
        if n["releases"] is None:
            lines.append(f"{rid}: release feed not reachable, keep the old values")
        else:
            seen = {(r["version"], r["date"]) for r in o.get("releases") or []}
            for r in reversed([r for r in n["releases"] if (r["version"], r["date"]) not in seen]):
                kind = "pre-release" if r["pre"] else "RELEASE"
                lines.append(f"{rid}: {kind} {r['version']} ({r['date']}) "
                             f"https://github.com/{n['repo']}/releases")
        for f in ("vcpkg", "conan"):
            if n.get(f) and o.get(f) and n[f] != o[f]:
                lines.append(f"{rid}: {f} {o[f]} -> {n[f]}")
        if n["repo"] != o["repo"]:
            lines.append(f"{rid}: repository moved {o['repo']} -> {n['repo']}")
    return lines


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--diff-only", action="store_true", help="compare the two newest snapshots, fetch nothing")
    ap.add_argument("--candidate", nargs="+", metavar="owner/repo")
    a = ap.parse_args()
    if a.candidate:
        print("\n".join(candidate(c) for c in a.candidate))
        return 0
    OUT.mkdir(exist_ok=True)
    if not a.diff_only:
        path = OUT / f"{dt.date.today()}.json"
        path.write_text(json.dumps(collect(), indent=1, sort_keys=True) + "\n", encoding="utf-8")
        print(f"wrote {path.relative_to(HERE.parent.parent)}")
    files = sorted(OUT.glob("????-??-??.json"))
    if len(files) < 2:
        print("first snapshot: nothing to compare with")
        return 0
    old, new = (json.loads(f.read_text(encoding="utf-8")) for f in files[-2:])
    print(f"changes {files[-2].stem} -> {files[-1].stem}")
    lines = diff(old, new)
    print("\n".join(lines) if lines else "none")
    return 0


if __name__ == "__main__":
    sys.exit(main())
