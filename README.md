# cpp-script-comparison

Sourced and dated data comparing script languages for embedding in C++.

This is the research behind the article
[Script Language Comparison for Embedding in C++](https://teascript.run-by-ai.cloud/blog/script-language-comparison-for-embed-in-cpp/).
It covers 17 script engines, 4 C++ bindings and 2 sandbox VMs, compared on status, C++ integration, runtime and fit. Every record names its sources and the dates
they were read. Performance is measured in a project of its own, [cpp-script-bench](https://github.com/Florian-Thake/cpp-script-bench).

**Last verified: 2026-12-26**

## Overview

| Project | Kind | Status | Last release | Embed score |
|---|---|---|---|---|
| [AngelScript](records/angelscript.md) | Engine | maintained | 2026-11-09 · 2.39.0 | 6 |
| [ChaiScript](records/chaiscript.md) | Engine | dormant | 2018-05-29 · v6.1.0 — none since | 9 |
| [CPython](records/cpython.md) | Engine | maintained | 2026-12-08 · 3.15.3 | 2 |
| [daslang](records/daslang.md) | Engine | maintained | 2026-10-31 · 0.6.5 | 5 |
| [Duktape](records/duktape.md) | Engine | sporadic | 2022-02-19 · 2.7.0 | 2 |
| [Gravity](records/gravity.md) | Engine | maintained | 2026-10-11 · 0.9.9 | 2 |
| [JerryScript](records/jerryscript.md) | Engine | dormant | 2024-12-18 · v3.0.0 | 2 |
| [Jinx](records/jinx.md) | Engine | sporadic | 2026-08-09 · v1.3.11 (bare tag) | 7 |
| [libriscv](records/libriscv.md) | Sandbox VM | maintained | 2026-12-25 · v1.23 | 5 |
| [Lua (PUC-Rio)](records/lua.md) | Engine | maintained | 2026-08-03 · 5.5.1 | 2 |
| [LuaBridge3](records/luabridge3.md) | Binding | maintained | 2026-11-23 · 3.0-rc16 (no final 3.0) | 8 |
| [LuaJIT](records/luajit.md) | Engine | maintained | rolling — no releases by policy | 2 |
| [Luau](records/luau.md) | Engine | maintained | 2026-12-18 · 0.751 (weekly) | 3 |
| [nanobind](records/nanobind.md) | Binding | maintained | 2026-09-18 · v3.1.0 | n/a |
| [PocketPy](records/pocketpy.md) | Engine | maintained | 2026-12-12 · v2.2.1 | 7 |
| [pybind11](records/pybind11.md) | Binding | maintained | 2026-08-06 · v3.1.0 | 9 |
| [QuickJS / quickjs-ng](records/quickjs.md) | Engine | maintained | 2026-06-04 (date-versioned) | 2 |
| [Quirrel](records/quirrel.md) | Engine | maintained | 2026-12-17 · 4.57.4, in source — no GitHub release since v4.6.0 (2023) | 6 |
| [sol2](records/sol2.md) | Binding | dormant | 2025-02-25 · v3.5.0 | 9 |
| [Squirrel](records/squirrel.md) | Engine | dormant | 2022-02-10 · 3.2 | 2 |
| [TeaScript](records/teascript.md) | Engine | maintained | 2026-12-12 · 0.17.2 | 7 |
| [Wasmtime](records/wasmtime.md) | Sandbox VM | maintained | 2026-12-22 · v52.0.1 | 8 |
| [Wren](records/wren.md) | Engine | dormant | 2021-04-08 · 0.4.0 | 2 |

*Status* is computed from the commit history, *Embed score* (0 to 10) rates how modern and convenient the project's own
C++ API is, not its speed or quality. The rules are in [METHOD.md](METHOD.md).

## What is in here

| Path | Content |
|---|---|
| [`data/`](data) | the four tables of the article as CSV, all of them in `comparison.json`, and the commit activity in `status.md` |
| [`records/`](records) | one research record per project: facts, a minimal embedding program, changes since 2023, sources, open points |
| [`scripts/`](scripts) | the scripts that compute the status and collect releases |
| [`METHOD.md`](METHOD.md) | the rules for status, embed score, sandboxing levels and sources |

The scripts need Python 3.10 or newer and git, no packages:

```
python3 scripts/status_check.py --cache cache --only lua luau    # leave out --only for all projects
python3 scripts/snapshot.py
```

## Who made this

The comparison is maintained by **Florian Thake, the author of TeaScript**, one of the compared engines. That is a
conflict of interest, and the reason why the data and the rules are here for everybody to check.

The research was done with AI assistance. **Claude**, an AI model by Anthropic, collected the facts from the primary
sources, wrote the records and scripts, and proposed the scores. Where a record says "I", it is Claude. Florian Thake set
the rules, questioned the results and made the decisions. TeaScript's own record was written from its source code, with
the author's corrections.

The records are working documents. They contain more detail than the article, and some fields are older than others: the
date next to a fact or its source counts.

## Corrections

Is something wrong or outdated? Please open an issue with a link to the source. Corrections by the maintainers of the
compared projects are especially welcome. The files are generated, so an issue helps more than a pull request.

## License

Copyright (C) 2026 Florian Thake

- **Data and texts:** [CC BY 4.0](LICENSE). You may use, share and change them, also commercially, if you name the
  source: "cpp-script-comparison by Florian Thake" with a link to this repository, and say if you changed something.
- **Scripts** in `scripts/`: [MIT](scripts/LICENSE).
- Quotations and code from the compared projects belong to their authors and stay under the projects' own licenses.
