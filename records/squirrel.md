# Squirrel

**Status:** dormant (computed as of 2026-12-26) · **Embed score:** 2 · [Overview](../README.md) · [Method](../METHOD.md)

- **id:** squirrel
- **kind:** language
- **homepage:** http://www.squirrel-lang.org/
- **repo:** https://github.com/albertodemichelis/squirrel
- **license:** MIT
- **first_release:** 2003 (`0.1 pre-alpha` 2003-09-06; `1.0 stable` 2004-11-01, both per the in-repo `HISTORY`)
- **latest_release:** 3.2 (2022-02-10) — tagged `v3.2`; the site's Download page says "Released February 10, 2022". **A `3.3 stable` section exists at the top of `HISTORY` on `master` with no date and no tag** — 3.3 is in-tree but has never been released.
- **last_commit:** 2026-02-28
- **releases_last_24mo:** 0
- **status:** **dormant** — measured 2026-12-26 against the last commit on `master` (2026-02-28T02:20:55Z) = 301 days ≈ 10 months. The number that matters more is the *release* gap (3.2 is almost 4.9 years old).
- **community:** 1,075 stars · 197 forks (observed 2026-12-26) · 91 open issues (GitHub search API, 2026-09-08). **Both community sites advertised by the project are gone:** `forum.squirrel-lang.org` and `wiki.squirrel-lang.org` have **no DNS A record** as of 2026-12-26 (`getent hosts` → NXDOMAIN), while `www.squirrel-lang.org` resolves and serves fine. The homepage and the in-repo `README` still link to both. GitHub is the only surviving venue; the fork (below) is where the traffic went.

> **Status caveat, stated plainly.** The mechanical rule gives `dormant`, but the shape of the history matters more than the label. Commits on `master`, newest first: 2026-02-28, 2026-02-27, then a **476-day silence** back to 2024-11-08, then a cluster in Oct–Nov 2024, then 2024-07-31, 2024-01-25/22, 2023-08-08. The pattern is a single maintainer merging the occasional third-party bugfix PR once or twice a year — not development. The 2023 characterisation "possibly unmaintained" was **too harsh about the repo and too kind about the language**: the repo is not abandoned (two commits in 2026), but the *language* has not shipped a release since February 2022 and the last actual feature work in `HISTORY` is the unreleased 3.3 entry from November 2024.

## C++ integration
- **api_style:** pure-C — the VM and compiler are written in C++, but `include/squirrel.h` wraps the entire public API in `#ifdef __cplusplus extern "C" {` (line 29-30) and exposes it as ~200 `SQUIRREL_API` free functions over an explicit value stack (`sq_pushstring`, `sq_newslot`, `sq_call`, `sq_getinteger`, `sq_pop`). There is no official C++ wrapper of any kind in the repo.
- **cpp_standard_required:** none stated. The in-repo `README` lists MSVC 6.0 through 12.0, MinGW/Cygwin gcc 3.2 and Linux gcc 3.2.3–5.3.1 as confirmed compilers — i.e. the compatibility target is pre-C++11 and has not been restated since.
- **distribution:** lib — CMake builds `libsquirrel` + `libsqstdlib` (and optionally the `sq` interpreter). Not header-only; the sources are small enough to vendor (`squirrel/`, `sqstdlib/`, `include/`).
- **packaging:** CMake (ships `squirrel-config.cmake.in` and, since 2023-08-08, a generated `squirrel.pc` for pkg-config) · vcpkg port `squirrel` — but pinned at `"version-date": "2021-09-17"`, i.e. **older than the 3.2 release** · Conan Center recipe `squirrel` with versions `3.2` and `3.1`.
- **footprint:** publisher claim — "both compiler and virtual machine fit together in about 7k lines of C++ code and add only around 100kb-150kb the executable size" (squirrel-lang.org, Overview). *(vendor-reported, unverified — no build was performed.)*
- **embed_score:** **2** — a pure-C stack API where the host must push the root table, push the name, push a closure and call `sq_newslot` to register one function, and where even *compiling a script* requires the host to supply a character-at-a-time `SQLEXREADFUNC` reader callback (`sq_compile`); no RAII, no type deduction, no value conversion, no official C++ layer to hide any of it.
- **register_cpp_function:** Only a raw `SQInteger (*)(HSQUIRRELVM)`. Arguments arrive on the stack from index 1 (`this`) to n; you read them with `sq_getinteger`/`sq_getfloat`/…, push the result, and return the *number* of values returned (0 = void, 1 = one value, `SQ_ERROR` = throw). Registration is the four-call `sq_pushroottable` → `sq_pushstring` → `sq_newclosure` → `sq_newslot` dance, verbatim from the manual (§3.9).
- **register_cpp_class:** Manual and low-level. `sq_newclass` / `sq_setinstanceup` / `sq_getinstanceup` / `sq_settypetag` (added in 1.0 RC, per `HISTORY`); an instance carries an opaque userpointer you cast yourself, each method is a separately registered `SQFUNCTION`, and there is no overload resolution and no automatic member exposure. Optional per-parameter type checking exists via a typemask string (`sq_setparamscheck`), not via C++ types.
- **exceptions_across_boundary:** No C++ exception contract — the API is `extern "C"`. Script-side errors are Squirrel exceptions; a native function signals one by returning `SQ_ERROR` after `sq_throwerror(v, "...")`, and the host receives it through `sq_getlasterror` or the error handler installed with `sq_seterrorhandler`. Letting a C++ exception escape a `SQFUNCTION` into the VM is not covered by the documentation.
- **engine_thread_safety:** `sq_open()` returns an independent `HSQUIRRELVM` with no documented global state, so separate VMs in separate threads is the intended model. `sq_newthread(friendvm, …)` creates a *cooperative* Squirrel thread that **shares state with its friend VM** — those are coroutines, not OS threads, and `sq_move` transfers values between friend VMs. No locking is provided; a single VM is not concurrent. *(Not verified against an explicit statement in the manual — see Unverified.)*

### Minimal sample

**Finding: the project ships no official end-to-end embedding example.** `samples/` contains 17 `.nut` script files and no C or C++ host program at all; the only C host in the repo is `sq/sq.c`, the stock command-line interpreter, which never registers a native function. The manual splits the four steps across three separate pages and never joins them. The code below is assembled from those pages, each cited inline; the glue (`main`, the `add` body, the `add(2,3)` call) is the minimum needed to connect them and is **not** itself official.

```cpp
// Assembled from the official Squirrel 3.2 Reference Manual. Nothing here is a
// single shipped example; sources cited per block.
#include <squirrel.h>
#include <sqstdio.h>
#include <sqstdaux.h>
#include <stdio.h>

// --- (1) the native function -------------------------------------------------
// Shape taken verbatim from §3.9 "Create a C function":
//   http://www.squirrel-lang.org/squirreldoc/reference/embedding/creating_a_c_function.html
//   "typedef SQInteger (*SQFUNCTION)(HSQUIRRELVM);"  ... "push it in the stack and return 1"
//   Parameters are "in the stack from position 1 ('this') to n".
SQInteger add(HSQUIRRELVM v)
{
    SQInteger a, b;
    sq_getinteger(v, 2, &a);   // 1 is 'this' (the root table)
    sq_getinteger(v, 3, &b);
    sq_pushinteger(v, a + b);
    return 1;                  // 1 = one return value
}

// --- (2) registering it ------------------------------------------------------
// Verbatim from the same page, "Here an example of how to register a function":
SQInteger register_global_func(HSQUIRRELVM v, SQFUNCTION f, const char *fname)
{
    sq_pushroottable(v);
    sq_pushstring(v, fname, -1);
    sq_newclosure(v, f, 0);    // create a new function
    sq_newslot(v, -3, SQFalse);
    sq_pop(v, 1);              // pops the root table
    return 0;
}

int main()
{
    // --- (3) VM creation: the pattern used by the shipped interpreter sq/sq.c ---
    //   https://github.com/albertodemichelis/squirrel/blob/master/sq/sq.c
    HSQUIRRELVM v = sq_open(1024);
    sqstd_seterrorhandlers(v);
    sq_setprintfunc(v, /*printfunc*/ nullptr, /*errfunc*/ nullptr);

    register_global_func(v, add, "add");

    // --- (4) compile + run a script that calls it ----------------------------
    // sqstd_dofile is the stdlib helper used by sq.c; sq_compile (§3.7) is the
    // raw route and requires the host to implement an SQLEXREADFUNC reader:
    //   http://www.squirrel-lang.org/squirreldoc/reference/embedding/compiling_a_script.html
    sqstd_dofile(v, _SC("script.nut"), SQFalse, SQTrue);   // script.nut: function calc() { return add(2,3) }

    // --- (5) call back into the script and read the result -------------------
    // Call shape verbatim from §3.8 "Calling a function":
    //   http://www.squirrel-lang.org/squirreldoc/reference/embedding/calling_a_function.html
    sq_pushroottable(v);
    sq_pushstring(v, _SC("calc"), -1);
    sq_get(v, -2);             // get the function from the root table
    sq_pushroottable(v);       // 'this' (function environment object)
    sq_call(v, 1, SQTrue, SQTrue);

    SQInteger result = 0;
    sq_getinteger(v, -1, &result);   // read it back into C++
    printf("%d\n", (int)result);     // 5
    sq_pop(v, 3);

    sq_close(v);
    return 0;
}
```

Sources for the blocks: §3.9 `creating_a_c_function.html` (blocks 1 and 2, both verbatim), §3.7 `compiling_a_script.html` (the reader-callback requirement), §3.8 `calling_a_function.html` (block 5's push/get/push-this/`sq_call`/pop sequence, verbatim), `sq/sq.c` (block 3).

## Language & runtime
- **paradigms:** imperative, object-oriented (classes + single inheritance + delegation), functional-ish (higher-order functions, lexical scoping, closures with free variables, tail recursion)
- **typing:** dynamic
- **modern_features:** closures with explicit free variables; generators (`yield`); cooperative threads/coroutines; classes with inheritance and metamethods; delegation; exception handling (`try`/`catch`/`throw`); tail recursion; class and member *attributes*; inline environment binding for closures (added 3.2). **No** pattern matching, **no** destructuring, **no** generics, **no** lambdas beyond `function` expressions in the original — those arrived in the fork (below).
- **syntax_familiarity_to_cpp:** **high** — this is Squirrel's whole pitch: "squirrel's syntax is similar to C/C++/Java etc… but the language has a very dynamic nature like Python/Lua" (homepage). Braces, semicolons optional, `class X extends Y`, `constructor`, C-style `for`, `switch`.
- **coroutines:** in-language (generators via `yield`) **and** from-host (`sq_newthread` friend VMs, `sq_suspendvm`/`sq_wakeupvm`)
- **suspendable_execution:** yes — `sq_suspendvm` / `sq_wakeupvm`; 3.2 additionally made `closure.call()` a native tailcall so "the invoked function can now be suspended" (`HISTORY`, 3.2)
- **memory_model:** **mixed reference counting + optional mark-and-sweep GC** — homepage: "automatic memory management (CPU bursts free; mixed approach ref counting/GC)". The GC is a compile-time option (`NO_GARBAGE_COLLECTOR`) and is what collects cycles; refcounting does the rest, which is why frames are jitter-free.
- **bytecode_vm:** stack-based, with a bytecode serialiser (`sq_writeclosure`/`sq_readclosure`, documented under "Bytecode serialization"); 3.2's stated work-in-progress was "more compact bytecode"
- **stdlib_richness:** deliberately small — `sqstdlib` provides blob, io, math, string (with regex), system, and aux (default error handlers). Strings, arrays and tables carry built-in methods; 3.2 added `table.keys()`, `table.values()`, `table.filter()`, extra `array.map`/`apply`/`reduce` parameters and `skipempty` in `split()`.
- **modules_plugins:** **none in the original** — there is no module system; `dofile`/`loadfile` from `sqstdio` and the root table are the whole mechanism. (The fork added one; see Fork.)
- **web_network:** none — no sockets, no HTTP, no async I/O in `sqstdlib`. Anything network-facing is the host's job.
- **sandboxing:** weak but not absent. The host controls exactly what the root table contains, so a VM created without loading `sqstdlib` has no file or system access at all; `sq_setroottable` lets you swap in a restricted global environment per VM. What is **missing** is any instruction budget, any wall-clock or allocation cap, and any documented syscall isolation — a script can loop forever or allocate until the process dies. Suitable for *your own* scripts; not for hostile ones.
- **debug_tooling:** a debug-hook API only — `sq_setdebughook` / `sq_setnativedebughook` (line/call/return events), `sq_stackinfos`, `sq_getclosureinfo`, plus `SQ_ENABLE_DEBUG_INFO`-style compile flags. **No shipped debugger, no profiler, no test framework.** Third parties have built IDE debuggers on the hook API; nothing is official.
- **diagnostics_quality:** the compiler calls a host-installed `SQCOMPILERERROR(vm, desc, source, line, column)` — so errors carry source, line **and column**, which is better than several contemporaries. Runtime errors reach the host as a Squirrel exception plus a stack trace assembled by `sqstd_seterrorhandlers`. *(No verbatim example message captured — see Unverified.)*
- **docs_quality:** mediocre but honest. Two Sphinx manuals (Reference + Standard Libraries) for 3.2, with a full embedding chapter and a per-function API reference — but the project's own Development-state page says flatly "The documentation has to be improved", the manuals are still labelled 3.2 (Feb 2022), and no embedding *tutorial* or complete host example exists.

## Fit
- **best_for:** A C++ game or tool that wants C-like script syntax, class-based objects and jitter-free (refcounted) memory in ~7k lines of vendorable source, and whose team is content to write the C stack glue by hand — or to use the fork.
- **weak_for:** Anything that needs a maintained upstream, a module system, untrusted-script sandboxing, or a C++-shaped API; and anything that needs a bugfix in the next twelve months from the original repo.
- **notable_users:** **Code::Blocks** — its own wiki states "The scripting language used is Squirrel", covering startup scripts, all shipped project wizards, script plugins, debugger type extensions and build hooks (wiki.codeblocks.org, *Scripting Code::Blocks*, retrieved 2026-09-08). Valve's VScript (Left 4 Dead 2, Portal 2, CS:GO/CS2, TF2) is the usually-cited example but could not be sourced here — see Unverified. For the fork's users see below.

## Fork — Quirrel (Gaijin Entertainment)

**This is the live continuation, and the difference is not marginal.**

- repo: https://github.com/GaijinEntertainment/quirrel · docs: http://quirrel.io/doc/index.html
- license: MIT · `COPYRIGHT` reads "Copyright (c) 2003-2017 Alberto Demichelis / Copyright (c) 2016-2024 Gaijin Games KFT"
- **last_commit: 2026-06-08** (`master`, "Cumulative update to v4.29.1") → **maintained**, measured 2026-09-08 = 92 days ≈ 3.0 months
- **last tagged release: `v4.6.0`, 2023-04-21** ("Modernize sample script to use up-to-date (strict) dialect"). Only three tags exist in total (`v3.1`, `v3.2`, `v4.6.0`). `releases_last_24mo: 0` **by tag count — and that number is misleading.** Quirrel does not ship GitHub releases; it versions in the source. `include/squirrel.h` on `master` today reads `SQUIRREL_VERSION_NUMBER_MAJOR 4 / MINOR 29 / PATCH 1`, and the published manual is titled "Quirrel 4.29.1 Reference Manual". Commit titles are literally the changelog: "Cumulative update to v4.29.1" (2026-06-08), "…v4.23.0" (2026-05-21), "…v4.20.0" (2026-04-28), "…v4.18.5" (2026-04-14), "…v4.16.0" (2026-03-09), "…v4.15.3" (2026-02-21). **Anyone judging Quirrel by its GitHub releases page will conclude it died in 2023; the source says 4.6.0 → 4.29.1 in the same period.** (The in-repo `HISTORY` file is also stale — its newest entry is 4.5.0.)
- community: 223 stars · **4 open issues** (2026-09-08). Small audience, tight maintenance — the opposite profile from the original's 1,053 stars and 91 open issues.
- notable_users: Gaijin's own README: "a mature scripting language used in dozens of games and other apps (including web servers and embeddable platforms) with hundreds of millions of installations… Gaijin Entertainment has used Squirrel with modifications since 2006, transitioning to Quirrel since 2019, across all its projects and platforms (X360, PS3, PS4, XBoxOne, Switch, iOS, Android, Windows/Mac/Linux PC)." *(vendor-reported; no independent confirmation gathered.)*

**Is it the living continuation?** For anyone starting today, yes — with one qualification: it is a *different language*, not a drop-in newer Squirrel. It "branched off as a separate language in 2019" (README) and was renamed "to avoid ambiguity". Scripts written for Squirrel 3.x will not generally run unmodified.

**What the strict dialect actually changes** (all from http://quirrel.io/doc/diff_from_squirrel.html, retrieved 2026-09-08):

*Removed, on purpose:* octal literals (`0123` is now an error), the comma operator, `</ … />` class/member attribute syntax, `#` line comments, the `rawcall` keyword, post-call initialiser syntax, `class::method` declaration sugar, and the base-library functions `setroottable()`, `setconsttable()`, `seterrorhandler()` ("removed for security, simplicity, or architectural reasons").

*Scoping made strict:* functions and classes are **locally scoped**; constants and enums are local by default and need an explicit `global` keyword to be global; referencing the closure environment `this` must be explicit.

*Added:* `let` (immutable binding) and `freeze()` for immutable tables/arrays/instances; null-safety operators `?.`, `?[`, `?(`, `??`; destructuring assignment including in function parameters with defaults and type annotations; template strings `$"Hello {name}"`; numeric separators `1_000_000`; `not in`; a memoising `static` expression operator; docstrings `@@"…"`; `#pragma` compiler directives; **async/await with an `async` module and `Future` class** (documented in §1.10 of the reference manual); and a **module system with two APIs** — runtime `require()` and compile-time `import`.

*Toolchain, the real differentiator:* a **static analyser with 90+ diagnostic checks** (unused variables/functions/imports/parameters, unreachable code, type mismatches, null-safety violations, data-flow analysis, scope and visibility checks) — nothing like it exists for the original. The compiler was also rebuilt: **AST-based multi-pass** versus Squirrel's single-pass direct codegen, plus class-method hinting in the VM, which Gaijin claims brings performance "approaching LuaJIT non-JIT performance" *(vendor-reported, unverified)*.

**C++ integration — Quirrel scores differently from its parent.** The C API is still the same `extern "C"` `sq_*` stack API (`include/squirrel.h` line 31), but the repo **vendors a C++ binding library, `sqrat/`**, and documents it as the intended route (http://quirrel.io/doc/modules/bindings.html): "Sqrat is a C++ binding library designed for the Quirrel scripting language… It automates type conversion between C++ and Quirrel, making it easier to register functions, methods, and classes without needing to manually handle the Quirrel stack in every case." Registering a free function is one line —

```cpp
Sqrat::Table exports(vm);
exports.Func("pow", &std::pow);          // official example, bindings.html
module_manager->addNativeModule("math_demo", exports);
```

— and class registration is fluent, with constructor, fields, methods and computed properties:

```cpp
Sqrat::Class<Rect> rectClass(table.GetVM(), "Rect");
rectClass.Ctor().Var("width", &Rect::width).Var("height", &Rect::height)
         .Func("area", &Rect::area).Prop("perimeter", &Rect::perimeter);
exports.Bind("Rect", rectClass);         // official example, bindings.html
```

There is also a declarative form, `.SquirrelFuncDeclString(add, "add(a: int, b: int): int", "Returns the sum of two integers")`, which generates the typemask, reflects metadata for tooling and marks pure functions for optimisation; the docs state that the older stack-handling `.SquirrelFunc` "is now deprecated… more error-prone and lacks reflection support. Always prefer `.SquirrelFuncDeclString`."

**embed_score (Quirrel, official API): 7** — `exports.Func("add", &add)` with automatic bidirectional conversion and fluent `Class<T>` registration is genuinely modern C++, but it is capped by a documentation surface the project itself calls "Not full guide… you need to study samples or read the code of SqRat", by three features listed as flatly "not documented" (consttable, class property setters, static functions), and by the fact that overloaded constructors and variadic functions still drop you back onto raw `HSQUIRRELVM` stack code.

*Sqrat provenance, worth knowing:* `sqrat/README.txt` credits "© 2009 Brandon Jones / © 2011-2014 Li-Cheng (Andy) Tai / © 2013-2015 Brandon Haffen AKA Wizzard / © 2016-2019 Gaijin Entertainment" — it is the old third-party Sqrat, adopted, forked and now maintained in-tree. That is exactly the difference from the original: in Squirrel, Sqrat is an outside project you bolt on; in Quirrel, it is the documented official path.

## Delta since 2023-01

**Original Squirrel (albertodemichelis/squirrel):**
- **No release at all.** 3.2 (2022-02-10) was already the current release in January 2023 and still is on 2026-09-08 — 4.6 years. `releases_last_24mo: 0`.
- An unreleased **3.3 stable** section appeared at the top of `HISTORY` (commits 2024-11-03): faster string concatenation that "doesn't copy the strings before hashing", and a **security fix — "fixed security vulnerability in scratchpad" for 32-bit builds** (credited to Radnai L.; the accompanying commit is "fixed security vulnerability in scratchpad for 32bit builds"). **This fix has never been tagged or released.** Anyone on 3.2 — which is what vcpkg and Conan Center ship — does not have it. That is the single most consequential fact in this record for someone currently shipping Squirrel.
- Packaging improved slightly: `squirrel.pc` pkg-config generation merged 2023-08-08; an iOS-detection fix 2024-01; a "do not force using the C compiler as the linker" fix 2024-07; warning and undefined-behaviour fixes 2024-11.
- 2025 is a **complete blank** — zero commits between 2024-11-08 and 2026-02-27.
- 2026 activity: exactly two commits, 2026-02-27/28, merging PR #319 ("Fix `sq_getrefcount` adding ref").
- Infrastructure decayed: `forum.squirrel-lang.org` and `wiki.squirrel-lang.org`, both still linked from the homepage and the README, no longer resolve in DNS. The homepage's "Work in Progress / In the next release (3.2.x stable)" list — more compact bytecode, performance tuning, additional documentation — is unchanged and undelivered.
- The vcpkg port is still pinned to a 2021-09-17 snapshot, i.e. it does not even carry 3.2's tag.

**Quirrel, over the same window:** went from roughly 4.6 to **4.29.1**, adding async/await and a `Future` type, a compile-time `import` module system alongside runtime `require()`, immutability (`let`, `freeze()`), the full null-safety operator set, destructuring with type annotations, template strings, and a 90+ check static analyser; rebuilt the compiler as AST-based multi-pass; and removed the last of the unsafe Squirrel-isms. Development is steady and cumulative through 2026-06-08.

**The revision this forces.** A 2023 comparison that recorded Squirrel as "possibly unmaintained" was directionally right and needs to be *sharpened*, not softened: the original has shipped no release in 4.6 years, has an unreleased security fix sitting in `master`, and has lost its forum and wiki — while remaining just barely commit-active enough to fail the "dead" test. The genuinely new fact for 2026 is the other half: **the fork is not a rescue attempt or a vendor patch set, it is a maintained, better-documented, better-tooled language with an official C++ binding layer in the box.** A reader arriving from an old forum post asking "is Squirrel still a thing?" should be told: the original is dormant and its last release predates its own security fix; Quirrel is where the language went; and Quirrel is a *dialect*, so port, don't drop-in.

## Sources
- https://github.com/albertodemichelis/squirrel/commits.atom — retrieved 2026-09-08 — supports: last_commit (2026-02-28), commit cadence, the 476-day 2024→2026 gap, commit authors/titles
- https://github.com/albertodemichelis/squirrel — retrieved 2026-09-08 — supports: default branch `master`, stargazerCount 1053, MIT licence, repo file listing (no C/C++ sample host)
- https://github.com/albertodemichelis/squirrel/tags — retrieved 2026-09-08 — supports: only two tags exist, `v3.1` and `v3.2`
- https://github.com/albertodemichelis/squirrel/releases.atom — retrieved 2026-09-08 — supports: latest_release v3.2 dated 2022-02-10, previous v3.1 2016-03-27 (entry `<updated>` values; see Unverified for the edit-vs-publish caveat)
- https://raw.githubusercontent.com/albertodemichelis/squirrel/master/HISTORY — retrieved 2026-09-08 — supports: unreleased "version 3.3 stable" entry, the 32-bit scratchpad security fix, 3.2/3.1 changelogs, first_release dates back to 2003-09-06 and `1.0 stable` 2004-11-01
- https://raw.githubusercontent.com/albertodemichelis/squirrel/master/include/squirrel.h — retrieved 2026-09-08 — supports: `extern "C"` API style, `SQUIRREL_VERSION "Squirrel 3.2 stable"` / `SQUIRREL_VERSION_NUMBER 320`, `sq_open`/`sq_newthread`/`sq_close` signatures
- https://raw.githubusercontent.com/albertodemichelis/squirrel/master/README — retrieved 2026-09-08 — supports: "SQUIRREL 3.2 stable", supported compilers (MSVC 6.0–12.0, gcc 3.2–5.3.1), the forum/wiki links that no longer resolve
- https://raw.githubusercontent.com/albertodemichelis/squirrel/master/COPYRIGHT — retrieved 2026-09-08 — supports: MIT licence text, "Copyright (c) 2003-2022 Alberto Demichelis"
- https://raw.githubusercontent.com/albertodemichelis/squirrel/master/sq/sq.c — retrieved 2026-09-08 — supports: the shipped interpreter registers no native functions; VM-creation pattern used in the sample
- http://www.squirrel-lang.org/ — retrieved 2026-09-08 — supports: "current stable release is 3.2", download "Released February 10, 2022", feature list, footprint claim, memory model, "The documentation has to be improved", the unchanged Work-in-Progress list
- http://www.squirrel-lang.org/squirreldoc/reference/index.html — retrieved 2026-09-08 — supports: manual is titled "Squirrel 3.2 Reference Manual"; embedding chapter contents
- http://www.squirrel-lang.org/squirreldoc/reference/embedding/creating_a_c_function.html — retrieved 2026-09-08 — supports: `SQFUNCTION` prototype, return-value convention, `register_global_func` example (blocks 1–2 of the sample)
- http://www.squirrel-lang.org/squirreldoc/reference/embedding/calling_a_function.html — retrieved 2026-09-08 — supports: `sq_call` sequence (block 5 of the sample)
- http://www.squirrel-lang.org/squirreldoc/reference/embedding/compiling_a_script.html — retrieved 2026-09-08 — supports: `sq_compile` requires a host-supplied `SQLEXREADFUNC`; `SQCOMPILERERROR` carries source/line/column
- https://raw.githubusercontent.com/microsoft/vcpkg/master/ports/squirrel/vcpkg.json — retrieved 2026-09-08 — supports: vcpkg port pinned at `"version-date": "2021-09-17"`
- https://raw.githubusercontent.com/conan-io/conan-center-index/master/recipes/squirrel/config.yml — retrieved 2026-09-08 — supports: Conan Center carries 3.2 and 3.1
- `getent hosts forum.squirrel-lang.org / wiki.squirrel-lang.org / www.squirrel-lang.org` + `curl -o /dev/null -w %{http_code}` — run 2026-09-08 — supports: forum and wiki have no A record (curl exit code 000, no bytes); the main site returns HTTP 200
- https://api.github.com/search/issues?q=repo:albertodemichelis/squirrel+type:issue+state:open — retrieved 2026-09-08 — supports: 91 open issues
- https://wiki.codeblocks.org/index.php/Scripting_Code::Blocks — retrieved 2026-09-08 — supports: notable_users (Code::Blocks scripting is Squirrel; wizards, script plugins, debugger extensions, build hooks)
- https://github.com/GaijinEntertainment/quirrel/commits.atom — retrieved 2026-09-08 — supports: Quirrel last_commit 2026-06-08, the "Cumulative update to v4.x" release cadence through 2026
- https://github.com/GaijinEntertainment/quirrel/tags + /releases.atom — retrieved 2026-09-08 — supports: only three tags, newest `v4.6.0` 2023-04-21
- https://github.com/GaijinEntertainment/quirrel — retrieved 2026-09-08 — supports: 223 stars, MIT, repo layout including the vendored `sqrat/` directory
- https://raw.githubusercontent.com/GaijinEntertainment/quirrel/master/README.md — retrieved 2026-09-08 — supports: "branched off as a separate language in 2019", Gaijin usage since 2006/2019, platform list, "simple integration and bindings into any C++ application"
- https://raw.githubusercontent.com/GaijinEntertainment/quirrel/master/include/squirrel.h — retrieved 2026-09-08 — supports: `SQUIRREL_VERSION_NUMBER_MAJOR 4 / MINOR 29 / PATCH 1`, still `extern "C"`
- https://raw.githubusercontent.com/GaijinEntertainment/quirrel/master/COPYRIGHT — retrieved 2026-09-08 — supports: dual copyright, Gaijin Games KFT 2016-2024
- https://raw.githubusercontent.com/GaijinEntertainment/quirrel/master/HISTORY — retrieved 2026-09-08 — supports: version 4.0.0 "renamed to Quirrel", 4.1.0 semantic versioning + immutable objects, 4.5.0 `let`; and that the file is stale relative to 4.29.1
- http://quirrel.io/doc/index.html — retrieved 2026-09-08 — supports: doc set titled "Quirrel 4.29.1 Reference Manual"/"Standard Library"
- http://quirrel.io/doc/diff_from_squirrel.html — retrieved 2026-09-08 — supports: the entire strict-dialect added/removed/changed list, static analyser 90+ checks, AST multi-pass compiler, module system, LuaJIT-adjacent performance claim
- http://quirrel.io/doc/reference/language.html — retrieved 2026-09-08 — supports: async/await §1.10, `let`, destructuring, null-coalescing, type annotations present in the language proper
- http://quirrel.io/doc/modules/bindings.html — retrieved 2026-09-08 — supports: Sqrat is the documented C++ binding path, `Func`/`Class`/`Var`/`Prop`/`Ctor` examples, `SquirrelFuncDeclString`, the `.SquirrelFunc` deprecation notice, and the "not documented" gaps
- https://raw.githubusercontent.com/GaijinEntertainment/quirrel/master/sqrat/README.txt — retrieved 2026-09-08 — supports: Sqrat provenance and copyright chain
- https://api.github.com/search/issues?q=repo:GaijinEntertainment/quirrel+type:issue+state:open — retrieved 2026-09-08 — supports: 4 open issues
- harvest of https://github.com/albertodemichelis/squirrel, `HISTORY` on `master`, `getent hosts` for the forum and wiki, vcpkg and Conan URLs as above — retrieved 2026-12-26 — supports: last_commit unchanged, still no 3.3 release (the `HISTORY` section with the security fix is still undated), stars, forks, vcpkg still at 2021-09-17, Conan 3.2, both community hosts still without DNS

## Unverified
- **notable_users (Valve VScript)** — Left 4 Dead 2 / Portal 2 / CS:GO / TF2 embedding Squirrel as "VScript" is the most-cited real-world use and would be the strongest evidence in this record. `developer.valvesoftware.com/wiki/VScript` is behind an anti-bot interstitial ("Making sure you're not a bot!", Anubis) and returned no article content on two attempts with different user agents on 2026-09-08. Not asserted here. A human can confirm it in one browser visit.
- **engine_thread_safety** — the "no global state, N VMs in N threads" conclusion is inferred from the `sq_open`/`sq_close`/`sq_setsharedforeignptr` API shape and from `sq_newthread` being explicitly a *friend* (state-sharing, cooperative) VM. The 3.2 manual's embedding chapter contains no explicit thread-safety statement, so this is an inference, not a quotation. Quirrel's `HISTORY` 4.3.0 entry "check thread-safety during code execution" suggests the fork added runtime checks the original lacks — not investigated further.
- **diagnostics_quality** — no verbatim Squirrel error message was captured; the description of the error path is from the API documentation only.
- **release publication dates** — `latest_release` 2022-02-10 comes from the releases Atom feed's `<updated>` field, which is the entry's last *edit*. It is corroborated by the squirrel-lang.org Download page ("Released February 10, 2022") and by the `HISTORY` header `***2022-02-10*** / ***version 3.2 stable***`, so this one is solid; the same caveat applies unchecked to Quirrel's `v4.6.0` (2023-04-21), which has no second source.
- **Quirrel `releases_last_24mo`** — recorded as 0 *by GitHub tag*, but the project plainly ships versions (4.6.0 → 4.29.1) via commits. There is no authoritative per-version date list; the dates above are the dates of the "Cumulative update to vX" commits. If the article's table has a releases column, Quirrel needs a footnote or it will read as abandoned.
- **Quirrel independent adoption** — the "dozens of games… hundreds of millions of installations" figure is Gaijin describing its own language. No third-party project was found using Quirrel; whether it has any adoption outside Gaijin is genuinely open and would materially affect a reader's maintenance-risk judgement.
