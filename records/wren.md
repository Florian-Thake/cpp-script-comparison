# Wren

**Status:** dormant (computed as of 2026-12-26) · **Embed score:** 2 · [Overview](../README.md) · [Method](../METHOD.md)

- **id:** wren
- **kind:** language
- **homepage:** https://wren.io/
- **repo:** https://github.com/wren-lang/wren
- **license:** MIT
- **first_release:** 2016 (tag `0.1.0`, 2016-05-21; repo first commit 2013-10-22)
- **latest_release:** 0.4.0 (2021-04-08 tag / published 2021-04-09)
- **last_commit:** 2025-11-19
- **releases_last_24mo:** 0
- **status:** dormant
- **community:** 8,207 stars · 647 forks (observed 2026-12-26) · 155 watchers · 272 open issues+PRs per the API, of which 159 are open issues (so ~113 open PRs) — observed 2026-09-06. Discord `discord.gg/Kx6PxSX`, Google Group `wren-lang`, subreddit `/r/wren_lang` (listed on the project wiki). GitHub Discussions enabled. Issue traffic continues into 2026 (newest updated issues: #1185 2026-06-11, #1234 2026-05-02, #1224 2026-05-01) — i.e. **users are still filing, maintainers are not merging**.

## C++ integration
- **api_style:** pure-C
- **cpp_standard_required:** none — "compiles cleanly as C99, C++98 or anything later" (README). `src/include/wren.hpp` is *only* an `extern "C" { #include "wren.h" }` convenience shim; its own comment says "This is a convenience header for users that want to compile Wren as C and link to it from a C++ application."
- **distribution:** both — link the static/dynamic lib built into `lib`, or drop `src/vm` straight into your project (docs, *Including Wren*)
- **packaging:** vcpkg (`wren`, version 0.4.0 — the only versioned entry besides two older `2019-07-01` string versions). **Not in conan-center** (no `recipes/wren` — 404). No CMake package config shipped; the repo builds via its own makefiles/scripts.
- **footprint:** published claim — "The VM implementation is under 4,000 semicolons" (README/homepage). Measured 2026-09-06: `src/vm/*.c` + `src/vm/*.h` + `src/optional/*.c` = 365,854 bytes of source. No dependencies beyond libc (plus `libm` on BSD/Linux).
- **embed_score:** 2 — a pure-C slot API where every value crosses the boundary through a numbered slot array (`wrenEnsureSlots` / `wrenGetSlotDouble` / `wrenSetSlotDouble`) and every foreign method must be resolved by the host through a `strcmp` chain on module/class/signature strings; the docs themselves say "This implementation is pretty tedious" and warn that in release builds "Wren expects you to do the right thing."
- **register_cpp_function:** Not registration — *binding*. You declare `foreign static add(a, b)` in Wren, then the VM calls your `bindForeignMethodFn(vm, module, className, isStatic, signature)` callback once at class-definition time and you return a `void(*)(WrenVM*)`. Arguments arrive in slots 1..N, the return value goes in slot 0.
- **register_cpp_class:** Foreign classes only, and they are opaque byte blobs, not bound C++ types. `wrenSetSlotNewForeign(vm, slot, classSlot, size)` allocates N bytes inside a Wren object; you cast the `void*` yourself. No overload resolution, no inheritance mapping, no automatic member exposure — each method is a separately bound `void(WrenVM*)`. Constructors are distinguished by sniffing `wrenGetSlotCount` (see `test/api/foreign_class.c`, `pointAllocate`).
- **exceptions_across_boundary:** None — the API is C and has no exception contract. Wren-side errors are values/fibers, not C++ exceptions; a foreign method signals failure with `wrenAbortFiber(vm, slot)`. Errors reach the host through the `errorFn` callback and the `WrenInterpretResult` enum.
- **engine_thread_safety:** Yes, N VMs in N threads. "The Wren C implementation has no global state, so every single bit of data Wren uses is bundled up inside a WrenVM. You can have multiple Wren VMs running independently of each other without any problems, even concurrently on different threads." A single VM is **not** re-entrant: "You should *not* try to resume the VM from within a foreign method by calling `wrenCall()` or `wrenInterpret()`. The VM is not re-entrant."

### Minimal sample

**Finding: no single official example does all four steps.** The repo's only standalone embedding sample, `example/embedding/main.c`, creates a VM, interprets a string and frees the VM — it never registers a foreign method and never reads a value back into C. The four steps below are assembled from three official sources, each cited inline.

```c
// (a) VM setup + interpret + teardown — verbatim shape of example/embedding/main.c
//     https://github.com/wren-lang/wren/blob/main/example/embedding/main.c
#include <stdio.h>
#include "wren.h"

static void writeFn(WrenVM* vm, const char* text) { printf("%s", text); }

void errorFn(WrenVM* vm, WrenErrorType errorType,
             const char* module, const int line, const char* msg)
{
  switch (errorType)
  {
    case WREN_ERROR_COMPILE:     printf("[%s line %d] [Error] %s\n", module, line, msg); break;
    case WREN_ERROR_STACK_TRACE: printf("[%s line %d] in %s\n", module, line, msg);      break;
    case WREN_ERROR_RUNTIME:     printf("[Runtime Error] %s\n", msg);                    break;
  }
}

// (b) the foreign method body — verbatim from doc/site/embedding/calling-c-from-wren.markdown
//     https://wren.io/embedding/calling-c-from-wren.html
void mathAdd(WrenVM* vm)
{
  double a = wrenGetSlotDouble(vm, 1);
  double b = wrenGetSlotDouble(vm, 2);
  wrenSetSlotDouble(vm, 0, a + b);
}

// (c) the bind callback — verbatim from the same page
WrenForeignMethodFn bindForeignMethod(
    WrenVM* vm, const char* module, const char* className,
    bool isStatic, const char* signature)
{
  if (strcmp(module, "main") == 0)
  {
    if (strcmp(className, "Math") == 0)
    {
      if (isStatic && strcmp(signature, "add(_,_)") == 0)
      {
        return mathAdd; // C function for Math.add(_,_).
      }
    }
  }
  return NULL;
}

int main(void)
{
  WrenConfiguration config;
  wrenInitConfiguration(&config);
    config.writeFn = &writeFn;
    config.errorFn = &errorFn;
    config.bindForeignMethodFn = &bindForeignMethod;   // (c)
  WrenVM* vm = wrenNewVM(&config);

  // (d) the script declares the foreign method and stores the result
  wrenInterpret(vm, "main",
      "class Math {\n"
      "  foreign static add(a, b)\n"
      "}\n"
      "var result = Math.add(3, 4)\n");

  // (e) read the result back into C — wrenGetVariable + slot read
  //     https://wren.io/embedding/slots-and-handles.html  (wren.h lines 533, 424)
  wrenEnsureSlots(vm, 1);
  wrenGetVariable(vm, "main", "result", 0);
  double result = wrenGetSlotDouble(vm, 0);
  printf("%g\n", result);   // 7

  wrenFreeVM(vm);
  return 0;
}
```

Steps (a) and the `errorFn`/`writeFn` shape are verbatim from `example/embedding/main.c`; (b) and (c) are verbatim from the *Calling C from Wren* doc page; (d)/(e) use `wrenGetVariable` / `wrenEnsureSlots` / `wrenGetSlotDouble` as declared in `src/include/wren.h` (lines 533, 399, 424). The glue joining them is mine, not official.

## Language & runtime
- **paradigms:** class-based object-oriented (single inheritance), imperative, with first-class functions/closures. "Wren places classes front and center."
- **typing:** dynamic, strong. No static types, no gradual typing.
- **modern_features:** classes with single inheritance, mixins-by-`is`, first-class functions (`Fn`), closures and block arguments (`{|word| ... }`), string interpolation (`"Flying to %(city)"`), operator overloading, getters/setters, ranges, `Sequence` protocol with `.each`/`.map`/`.where`, lightweight fibers, attributes (metadata on classes/methods), `import ... for X as Y`. **No** pattern matching, **no** generics, **no** destructuring, **no** exceptions (fibers replace them).
- **syntax_familiarity_to_cpp:** high — braces, `//` comments, `class`/`var`/`if`/`while`/`for`, C-style operators. Deliberately "a familiar, modern syntax"; the Q&A page states the design goal was "a language as simple as Lua, but that feels natural to someone with an OOP background."
- **coroutines:** in-language — fibers are the core execution model. `Fiber.new { }`, `.call()`, `Fiber.yield()`, `.transfer()`, `.isDone`, `Fiber.try()`. "Wren can handle thousands of them without breaking a sweat."
- **suspendable_execution:** **script-initiated only.** `Fiber.suspend()` "Pauses the current fiber, and stops the interpreter. Control returns to the host application", and `wrenInterpret` "keeps running fibers until they all complete or one suspends." The host has **no** way to preempt a running script: there is no instruction budget, no step callback and no timeout anywhere in `wren.h` (confirmed by grep over `src/vm/*.c|h` for instruction/step/timeout limits — no hits). `wrenAbortFiber` is only callable from inside a foreign method the script itself entered. A `while (true) {}` in an untrusted script hangs the host.
- **memory_model:** GC — non-moving mark-sweep. The embedding doc notes "Wren's GC doesn't move objects today, but we would like to keep that option for the future." Host controls `initialHeapSize` (default 10 MB), `minHeapSize` (default 1 MB) and `heapGrowthPercent` (default 50) via `WrenConfiguration`, plus a full `reallocateFn` override; `wrenCollectGarbage()` forces a collection.
- **bytecode_vm:** stack — single-pass compiler straight to stack bytecode (`src/vm/wren_opcodes.h`, `wren_compiler.c`); NaN-boxed value representation (`wren_value.h`).
- **stdlib_richness:** deliberately minimal. Core (always present): `Bool Class Fiber Fn List Map Null Num Object Range Sequence String System`. Two *optional* modules the host opts into at build time: `meta` (runtime compile/eval, `wren_opt_meta.c`) and `random` (`wren_opt_random.c`). That is the entire library — **no file I/O, no networking, no date/time, no regex, no JSON in the VM**. README: "It has no dependencies, a small standard library."
- **modules_plugins:** yes — `import "beverages" for Coffee, Tea`, with `as` renaming. Each module has its own top-level scope; "Wren does not have a single global scope." Module *loading* is entirely delegated to the host through `resolveModuleFn` + `loadModuleFn` ("Wren does not talk directly to the file system").
- **web_network:** none in the VM. Provided only by hosts: `wren-cli` (abandoned, see below) and third-party `wren-web` / `wren-baron` (community wiki, unaudited).
- **sandboxing:** **partial, and the gap is the important part.** Good: no ambient I/O or filesystem access in the VM, module loading is host-mediated, memory is capped through `reallocateFn`/heap-size config, and multiple VMs are fully isolated from each other. Missing: **no instruction limit, no execution timeout, no host-side interrupt** — a runaway or malicious script cannot be stopped. (A 2025 commit, "Add check for method limit; closes #1193", is a *compiler* limit on methods per class, not a runtime budget.) Stack overflow is handled by growing the stack, not by erroring. Two open memory-safety issues remain unresolved as of 2026: #1185 "wrenCall -> foreign call causes memory corruption" and #1234 "runtimeError leaks open upvalues — closures captured in aborted fibers read freed memory".
- **debug_tooling:** essentially none shipped. No debugger, no breakpoints, no profiler in the repo; the `origin/debugger` branch was last touched 2022-06-06 and never merged. `src/vm/wren_debug.c` is internal bytecode dumping for VM development. Stack traces reach the host via `errorFn` with `WREN_ERROR_STACK_TRACE`. `wren-vscode` (syntax highlighting only) has three commits, last 2022-06-06. Testing is community-supplied (`wren-test`, `wren-testie`, etc. on the wiki).
- **diagnostics_quality:** good, and errors are reported before any code runs — "Note that it does this before it executes *any* code. Unlike some other scripting languages, Wren tries to help you find your errors as soon as possible." Official examples:
  - `[main line 1] Error on '*': Unexpected token for expression.`  (for `1 + * 2`)
  - `[main line 2] Error on 'a': Top-level variable is already defined.`
- **docs_quality:** high, and the strongest asset of the project. Full prose guide at wren.io (Syntax, Values, Lists, Maps, Method Calls, Control Flow, Variables, Classes, Functions, Concurrency, Error Handling, Modularity) plus a six-page embedding reference (Index, Slots and Handles, Calling Wren from C, Calling C from Wren, Storing C Data, Configuring the VM), per-class API/module docs, a Q&A page arguing the design decisions, and an in-browser playground. Docs are versioned in-repo under `doc/site/`. Caveat: they document 0.4.0 and have not been revised since the 2022/2025 commits.

## Fit
- **best_for:** Embedding a familiar, class-based, OOP-shaped scripting language into a C or C++ host that needs thousands of cheap cooperative coroutines (one fiber per game entity), where the host is willing to write slot-based C glue and the scripts are trusted.
- **weak_for:** Untrusted or user-supplied scripts (no instruction budget or timeout — a runaway script hangs the host), C++-idiomatic embedding without a third-party binding, anything needing a batteries-included stdlib or a debugger, and any project that needs an upstream that will merge its bug fix this year.
- **notable_users:** **TIC-80** — the fantasy console lists Wren among its supported script languages in its README (github.com/nesbox/TIC-80). **DOME** — "A comfortable framework for game development which melds SDL2 and the Wren scripting language, written in C" (github.com/domeengine/dome README, domeengine.com). Both are self-described on the project wiki's *Applications* page, which also lists wren-console, Chercán, OverEngine, wren-web, Wren Playground and Wren Bot.

## Delta since 2023-01
The headline: **exactly 9 commits landed on `main` in the 44 months since 2023-01-01, and all 9 fell inside 2025.** Counted from a full clone on 2026-09-06 (`git log --since=2023-01-01 main | wc -l` = 9; per-year totals on `main`: 2021 = 79, 2022 = 3, 2023 = 0, 2024 = 0, 2025 = 9, 2026 = 0).

- **2023 and 2024: zero commits.** The main branch went silent from 2022-09-29 straight through to 2025-02-16 — a 28-month gap. The "dormant since 2023" report was, for those two years, an understatement.
- **A brief 2025 revival, then silence again.** Nine commits in two clusters: 2025-02-16 → 2025-03-11 (a typo fix, "Add check for method limit; closes #1193" from Mai-Lapyst, "Gray the module that functions belong to" from rune-scape — a real GC-correctness fix — and a warning tidy-up), then 2025-11-19 (a three-commit CI-only burst: merging PR #1194 and moving GitHub Actions to artifact actions v4). Nothing since. As of 2026-09-06 that puts the last commit **9.6 months** back → `dormant`, not `dead`.
- **No release in five and a half years.** 0.4.0 shipped 2021-04-09 and is still the latest; there have been no tags at all since. Everything above is unreleased. Releases in the last 24 months: **0**.
- **No licence change, no governance change.** Still MIT (`Copyright (c) 2013-2021 Robert Nystrom and Wren Contributors`). Governance was settled long before the window: Bob Nystrom stepped back on 2018-11-14 and handed the lead to Sven Bergström (`ruby0x1`), creating the `wren-lang` org on 2018-11-20 (mailing-list thread *A new maintainer*). Bergström is still the one merging — `ruby0x1` made the 2025 merges. No new maintainer has been added and no call for maintainers has been posted.
- **The satellite repos are dead, including `wren-cli`.** `wren-lang` owns exactly three repos. `wren-cli` — the reference CLI host, and the thing the docs point at for I/O — last committed **2022-04-09** (52.9 months → `dead`). `wren-vscode` last committed 2022-06-06 (3 commits total, → `dead`). So the ecosystem the language leans on for file/network access is further gone than the language itself.
- **No successor project, and no locatable active fork.** The most-cited candidate, Michel Hermier's "canary" fork, was discussed on the mailing list around 2019 as a VM-rewrite branch; `github.com/mhermier/wren` today has 27 topic branches, **no `canary` branch**, and a `master` last touched 2020-06-14. `wren-lang/wren-canary` and `ruby0x1/wren` do not exist. See *Unverified*.
- **The C++ ecosystem answer is `wrenbind17`, and it is also drifting.** `matusnovak/wrenbind17` (C++17, header-only, targets Wren 0.4.0) last committed **2025-06-23** — 14.5 months → `dormant`. The older `Nelarius/wrenpp` last committed 2019-03-31 → `dead`. By the rubric these would score materially higher than the 2 above, and `wrenbind17` warrants its own record.
- **Users kept filing, maintainers stopped merging.** Issue activity continues into 2026 (newest updates 2026-06-11, 2026-05-02, 2026-05-01) against ~113 open pull requests. Two of the open issues are memory-safety bugs in the embedding path (#1185, #1234) with no fix landed.

## Sources
- https://api.github.com/repos/wren-lang/wren — retrieved 2026-09-06 — supports: stars/forks/watchers/open-issue counts, `archived: false`, default branch `main`, `pushed_at`, license, created_at
- https://github.com/wren-lang/wren (full clone, `git log`/`git for-each-ref`, 2026-09-06) — supports: last_commit 2025-11-19, per-year commit counts, 9 commits since 2023-01-01, tag dates (0.1.0 2016-05-21 … 0.4.0 2021-04-08), `origin/debugger` branch date 2022-06-06, first commit 2013-10-22
- https://api.github.com/repos/wren-lang/wren/releases — retrieved 2026-09-06 — supports: 4 releases, latest 0.4.0 published 2021-04-09
- https://github.com/wren-lang/wren/blob/main/README.md — retrieved 2026-09-06 — supports: "under 4,000 semicolons", C99/C++98, "no dependencies, a small standard library", feature summary
- https://wren.io/ — retrieved 2026-09-06 — supports: homepage claims, doc navigation, "Made with ❤ by Bob Nystrom and friends"
- https://github.com/wren-lang/wren/blob/main/src/include/wren.h — retrieved 2026-09-06 — supports: full API surface (slot functions, `wrenGetVariable`, `wrenAbortFiber`), `WrenConfiguration` fields and heap defaults, absence of any instruction/timeout limit
- https://github.com/wren-lang/wren/blob/main/src/include/wren.hpp — retrieved 2026-09-06 — supports: the "C++ header" is only an `extern "C"` shim
- https://wren.io/embedding/ (doc/site/embedding/index.markdown) — retrieved 2026-09-06 — supports: distribution options, multiple VMs across threads, no global state, `wrenInterpret` semantics, GC/API design constraints
- https://wren.io/embedding/calling-c-from-wren.html — retrieved 2026-09-06 — supports: `foreign static add(a, b)`, `bindForeignMethodFn`, `mathAdd` body, "pretty tedious", VM not re-entrant
- https://wren.io/embedding/calling-wren-from-c.html — retrieved 2026-09-06 — supports: `wrenMakeCallHandle`, receiver in slot zero, method-symbol rationale
- https://github.com/wren-lang/wren/blob/main/example/embedding/main.c — retrieved 2026-09-06 — supports: the official standalone example and what it omits
- https://github.com/wren-lang/wren/blob/main/test/api/foreign_class.c — retrieved 2026-09-06 — supports: foreign-class allocation is raw bytes; constructors disambiguated via `wrenGetSlotCount`
- https://wren.io/concurrency.html (doc/site/concurrency.markdown) — retrieved 2026-09-06 — supports: fibers, cooperative scheduling, GC'd, "thousands of them"
- https://wren.io/modules/core/fiber.html (doc/site/modules/core/fiber.markdown) — retrieved 2026-09-06 — supports: `Fiber.suspend()` returns control to the host
- https://wren.io/error-handling.html (doc/site/error-handling.markdown) — retrieved 2026-09-06 — supports: the two verbatim diagnostic examples, errors reported before execution
- https://wren.io/modularity.html (doc/site/modularity.markdown) — retrieved 2026-09-06 — supports: module system, per-module scope
- https://wren.io/qa.html (doc/site/qa.markdown) — retrieved 2026-09-06 — supports: design rationale vs Lua, class-based motivation
- https://github.com/wren-lang/wren/wiki, /wiki/Applications, /wiki/Language-Bindings, /wiki/Modules — retrieved 2026-09-06 — supports: TIC-80 + DOME + ecosystem list, binding table, community channels (Discord/mailing list/subreddit)
- https://github.com/nesbox/TIC-80/blob/main/README.md — retrieved 2026-09-06 — supports: TIC-80 lists Wren as a supported scripting language
- https://github.com/domeengine/dome/blob/main/README.md — retrieved 2026-09-06 — supports: DOME embeds Wren
- https://github.com/wren-lang/wren-cli/commits/main.atom — retrieved 2026-09-06 — supports: wren-cli last commit 2022-04-09
- https://github.com/wren-lang/wren-vscode/commits/main.atom — retrieved 2026-09-06 — supports: wren-vscode last commit 2022-06-06, 3 commits
- https://github.com/matusnovak/wrenbind17/commits/master.atom — retrieved 2026-09-06 — supports: wrenbind17 last commit 2025-06-23
- https://github.com/Nelarius/wrenpp/commits/master.atom — retrieved 2026-09-06 — supports: wrenpp last commit 2019-03-31
- https://groups.google.com/g/wren-lang/c/cMUwij-NIn0 — retrieved 2026-09-06 — supports: 2018-11-14 handover from Bob Nystrom to Sven Bergström, org creation 2018-11-20, fork policy
- https://github.com/wren-lang/wren/issues?q=is%3Aissue+sort%3Aupdated-desc — retrieved 2026-09-06 — supports: 159 open issues, newest-updated issue dates in 2026, #1185 and #1234 memory-safety issues, no unmaintained/successor notice
- https://raw.githubusercontent.com/microsoft/vcpkg/master/versions/w-/wren.json — retrieved 2026-09-06 — supports: vcpkg carries wren 0.4.0
- https://raw.githubusercontent.com/conan-io/conan-center-index/master/recipes/wren/config.yml — retrieved 2026-09-06 — supports: 404, no conan-center recipe
- https://github.com/mhermier/wren (`git ls-remote --heads`) — retrieved 2026-09-06 — supports: 27 branches, no `canary`, master 2020-06-14
- harvest of https://github.com/wren-lang/wren, `git ls-remote --heads`, the issue list, vcpkg and Conan URLs as above — retrieved 2026-12-26 — supports: last_commit 2025-11-19 and latest_release unchanged (13 months without a commit), stars, forks, vcpkg 0.4.0, no Conan recipe, issues and pull requests still arriving (#1249 to #1255) and not merged

## Unverified
- **The "canary" fork.** Web search surfaced a description of a Michel Hermier fork named "canary" ("small changes in the language and radical changes in the VM… slightly slower… solves critical issues like properly counting memory and fixing stack corruption"), traced to a wren-lang Google Group discussion from around 2019. I could not locate a live repository for it: `github.com/mhermier/wren` has 27 branches and none is named `canary` (master last commit 2020-06-14), and `wren-lang/wren-canary` and `ruby0x1/wren` do not exist. Treated as historical and not as a live successor. Whether the branch was renamed, deleted, or lives outside GitHub is unresolved.
- **Ranked list of most-active community forks.** The GitHub REST API rate limit (60/hr unauthenticated) was exhausted, and `github.com/wren-lang/wren/forks?sort=stargazers` returns a JS-rendered page that yields no repo rows to a plain fetch. I verified the four forks/bindings named by the project's own wiki and by search, but cannot state that no *other* active fork exists among the 631. If one does, it would change the "no successor" conclusion.
- **Whether a maintainer intends further work.** No roadmap, no pinned issue, no statement either way from `ruby0x1` since the 2025 merges. Status here is inferred purely from commit dates per the mechanical rule.
- **Binary footprint.** No official compiled-size figure is published; only the "under 4,000 semicolons" source-size claim and my own byte count of the source tree. No `.so`/`.a` size is stated anywhere in the repo or docs.
