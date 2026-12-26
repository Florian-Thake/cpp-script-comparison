# Quirrel

**Status:** maintained (computed as of 2026-12-26) · **Embed score:** 6 · [Overview](../README.md) · [Method](../METHOD.md)

- **id:** quirrel
- **kind:** language
- **homepage:** https://quirrel.io/
- **repo:** https://github.com/GaijinEntertainment/quirrel
- **license:** MIT (`COPYRIGHT`: "Copyright (c) 2003-2017 Alberto Demichelis / Copyright (c) 2016-2024 Gaijin Games KFT")
- **first_release:** 2019 — version 4.0.0, the commit "Renamed Squirrel to Quirrel, updated documentation and raised version" (2019-11-15); `HISTORY`: "version 4.0.0 stable — renamed to Quirrel". The language lineage is Squirrel's (2003).
- **latest_release:** 4.57.4 (2026-12-17) — **versioned in the source, not on GitHub**: `include/squirrel.h` defines `4 / 57 / 4`, landed by the commit "Cumulative update to v4.57.4" (retrieved 2026-12-26). The newest GitHub release/tag is still `v4.6.0` (2023-04-21).
- **last_commit:** 2026-12-17
- **releases_last_24mo:** 0 by GitHub release; 13 version bumps by commit ("Bump version to 4.8.0" 2024-11-01, then "Cumulative update to v4.9.2" 2025-10-06 … "v4.41.0" 2026-09-16, "v4.53.0" 2026-11-12, "v4.57.4" 2026-12-17). `HISTORY` stops at 4.5.0, but the last two commits carry a full change list, breaking changes included, in the commit message (retrieved 2026-12-26).
- **status:** **maintained** — `status-2026-12-26.md` (revised rule): last commit 2026-12-17, commits in 4/4 of the last completed quarters; no release clause needed.
- **community:** 232 stars (2026-12-26; 223 on 2026-09-08), 4 open issues (2026-09-08). The commits of 2026 are by one account, each a "Cumulative update" — the public repo receives batched updates rather than day-to-day development.

## C++ integration
- **api_style:** **modern-C++ (Sqrat, in-tree) over a C-style stack API.** The VM API in `include/squirrel.h` is Squirrel's `sq_*` stack API, extended. The documented route for a C++ host is **Sqrat**, vendored in `sqrat/` and maintained by Gaijin: "Sqrat is the C++ layer over the raw API. It converts between C++ and Quirrel types on its own, so a function or a class can be exposed without stack code for each one. Most hosts use it and touch `squirrel.h` only for what Sqrat does not cover." (quirrel.io/doc/embedding/bindings.html)
- **cpp_standard_required:** **C++17** (`set(CMAKE_CXX_STANDARD 17)`, top-level `CMakeLists.txt`).
- **distribution:** **lib** — static libraries `squirrel`, `quirrel-compiler`, `sqstdlib`, `sqmodules`; Sqrat is header-only on top.
- **packaging:** **CMake only** — no vcpkg port and no Conan Center recipe (both 404, checked 2026-10-09). GCC/Clang builds use `-fno-rtti -fno-exceptions` for everything except the compiler library, which re-enables exceptions for its own error handling.
- **footprint:** not published.
- **embed_score:** **6** (was 7 until 2026-12-26) — the binding half is modern: `Func` binds a function pointer, a lambda or a capturing `std::function` in one line with deduced, type-checked conversion, and `Class<T>` registers constructors, fields, methods and properties fluently. The hosting half is not wrapped at all: 4.57.4 removed `Sqrat::Script` and `Sqrat::RootTable`, so opening the VM, reaching the root table, compiling a script, running it and reading its result are raw `sq_*` stack calls, `sq_open`/`sq_close` are balanced by hand, and script errors never reach the caller (an empty optional or `false`; the message goes to the error printer). Overloaded constructors also fall back to raw-VM code. LuaBridge3 has the same missing engine owner but hands errors back and registers overloads, which is why it sits higher.
- **register_cpp_function:** one line — `Sqrat::Table::Func(name, F)` accepts any callable: plain and member function pointers, lambdas and `std::function`. The callable is copied into VM-owned userdata and destroyed by a release hook (`sqratObject.h:BindFunc`); class types are dispatched through their `operator()` signature (`sqratUtil.h:get_callable_function`). Argument types are checked before the call (`vargs::check_var_types`). For a typed signature with parameter names and defaults, the preferred form is `SquirrelFuncDeclString(f, "pure f(a: int, [b: number = 2]): float", doc)`; the older `SquirrelFunc` with a type mask is deprecated.
- **register_cpp_class:** `Sqrat::Class<T>` with `Ctor()`, `Var`, `Func`, `Prop` (getter as field). Constructor overloads, copy constructors or validation need `SquirrelCtor`, which "receives the raw VM, builds the C++ object itself" and must call `Sqrat::ClassType<T>::SetManagedInstance`. The bindings page does not cover const tables, property setters or static members.
- **exceptions_across_boundary:** **no.** The VM is compiled with `-fno-exceptions` (GCC/Clang) and Sqrat contains no `try`/`catch`. Errors are `SQRESULT` codes; `Sqrat::Function::Eval<R>` returns `Sqrat::optional<R>`, empty on failure, and `Execute` returns `bool`; the message goes to the VM's error printer, not to the caller.
- **engine_thread_safety:** "A host may hold many VMs, and they share nothing" (embedding guide). `sq_limitthreadaccess(vm, tid)` pins a VM to one OS thread and execution checks it (`HISTORY` 4.3.0: "check thread-safety during code execution"). (The async runtime's cross-thread inbox went away with it in 4.57.4.)

### Minimal sample
The documentation has no complete host program; the embedding guide shows the VM's shape, the bindings page shows `Func`, and the running page shows `sq_compile` / `sq_call`. Assembled from those three, then **compiled against `8d091e3` (4.57.4, 2026-12-17) and run, 2026-12-26** (g++ 13, `-std=c++17 -fno-rtti -fno-exceptions`, the project's own flags), output `result = 126`:

```cpp
#include <squirrel.h>
#include <sqstdaux.h>
#include <sqrat.h>
#include <functional>

int add(int a, int b) { return a + b; }

int main() {
    HSQUIRRELVM vm = sq_open(1024);                                   // embedding/index.html
    sqstd_seterrorhandlers(vm);
    {
        HSQOBJECT rootObj;                                            // no Sqrat::RootTable any more
        sq_pushroottable(vm);
        sq_getstackobj(vm, -1, &rootObj);
        Sqrat::Table root(rootObj, vm);
        sq_pop(vm, 1);

        root.Func("add", &add);                                       // embedding/bindings.html
        root.Func("mul", [](int a, int b) { return a * b; });         // a lambda, same call
        int offset = 100;
        root.Func("addoff", std::function<int(int)>([offset](int x) { return x + offset; }));

        const char *src = "return ::add(2, 3) + ::mul(4, 5) + ::addoff(1)";
        if (SQ_FAILED(sq_compile(vm, src, strlen(src), "sample", SQTrue))) return 1;  // embedding/running.html
        sq_pushroottable(vm);
        if (SQ_FAILED(sq_call(vm, 1, SQTrue, SQTrue))) return 2;
        SQInteger r = 0;
        sq_getinteger(vm, -1, &r);                                    // 126
        sq_pop(vm, 2);
    }
    sq_close(vm);
}
```

Two things the sample surfaced. First, the script must write `::add`: Quirrel resolves names at compile time, and a bare `add` fails with `ERROR: Unknown variable [add]` — the idiomatic route is a native module (`SqModules::addNativeModule`) imported with `from "m" import add`, which needs the module manager. Second, the wrapper stops at the script's edge: until 4.53.0 `Sqrat::Script` compiled and ran a string (and discarded its return value); 4.57.4 removed it. What Sqrat still covers is calling a function that already exists: `Sqrat::Function(root, "f").Eval<int>(…)`, which returned an empty optional when the script threw.

## Language & runtime
- **paradigms:** imperative, object-oriented (classes, single inheritance), functional (closures, higher-order functions) — Squirrel's, with stricter scoping.
- **typing:** **dynamic, with optional checked type annotations.** "An annotation becomes a check at the point it guards: a parameter is checked when its function is entered, a return value when the function returns … When the type of the incoming value is not known until the check runs … the check is a runtime check, and a mismatch throws. When the type is known from the expression alone … the compiler reports the mismatch at compile time." (language/annotations.html)
- **modern_features:** `let` (the default binding) and `freeze()`; null-safe `?.` `?[` `?()` `??`; destructuring in bindings and parameter lists; string interpolation `$"…{n}"`; type annotations; a module system (`require` at run time, `import` at compile time); `not in`, numeric separators, docstrings, a memoising `static`, compiler directives. (`async`/`await` with `Future` existed in 4.x until 4.57.4 removed it, 2026-12-17.)
- **syntax_familiarity_to_cpp:** **high** — Squirrel's C-family syntax; Quirrel removed some of it (`switch` and `delete` are off by default, comma operator and `#` comments gone).
- **coroutines:** in-language (generators, script threads) and from-host (`sq_suspendvm` / `sq_wakeupvm`). The `async`/`await` layer with its host-pumped scheduler (`sqasync::pump`) was removed in 4.57.4: "Use generators for work that waits."
- **suspendable_execution:** from native calls and script (`sq_suspendvm`, base-library `suspend()`), as Squirrel. The **watchdog** stops a running script — "The interpreter loop asks the hook periodically whether it may continue, and stops the script when the answer is no" — by raising an error, so it is stop-only, and it is **compiled out by default** (`SQ_WATCHDOG_ENABLED 0` in `squirrel/sqpcheader.h`; only the documentation's own WASM build turns it on).
- **memory_model:** **refcount + host-triggered cycle collector** — "Memory is reference counted. An optional mark-and-sweep collector finds the cycles that reference counting cannot see. The collector never runs by itself. The host calls `sq_collectgarbage` when it has time." `NO_GARBAGE_COLLECTOR` removes it, and cycles then leak.
- **bytecode_vm:** stack-based Squirrel VM, with a rebuilt AST-based multi-pass compiler (closure hoisting, constant folding of `pure` calls).
- **stdlib_richness:** small and opt-in — blob, io, math, string (regex), system, datetime, hash, serialization, debug; "No part of the standard library is loaded automatically."
- **modules_plugins:** yes — `SqModules` publishes native and script modules for `require` / `import`.
- **web_network:** none in the standard library.
- **sandboxing:** **module selection plus an opt-in watchdog.** "A host that does not register `io` and `system` gives its scripts no way to reach the file system. This is the sandbox, so choose the registered modules on purpose." The base library no longer has `setroottable()` / `setconsttable()` (`HISTORY` 4.4.0), and `#forbid-root-table` limits a unit's reach into shared state. The watchdog is documented as making "an untrusted or buggy script safe to run", but it is stop-only and off unless built with `SQ_WATCHDOG_ENABLED`. Memory can be accounted only by supplying an allocator at build time ("A host with its own heap can supply one at build time and account for what the scripts use"); there is no built-in memory cap or instruction budget.
- **debug_tooling:** the debug-hook API (`sq_setdebughook`, `sq_setnativedebughook`, `sq_stackinfos`), a call hook and a compile-line hook, optional variable-change tracing (`ENABLE_VAR_TRACE`), and the **static analyser** (`sq -sa`, "about a hundred separate checks"). No debugger or profiler in the repository.
- **diagnostics_quality:** one compiler error handler receives severity, message, source, line, column and extra context, so analyser warnings and errors share it. Verbatim, from the sample above: `ERROR: Unknown variable [add]`. The limits page documents its messages (e.g. "too many function stack slots: cannot allocate local 'v254' at slot 255; bytecode supports at most 255 slots per function").
- **docs_quality:** **rebuilt in 2026-09** as a cppreference-style reference ("one page per symbol, a declaration block taken from the VM, and an example whose output is checked by CI"), with an eight-page embedding guide and a porting guide from Squirrel. The C++ binding coverage is still introductory by its own account.

## Fit
- **best_for:** Squirrel's C-like, game-proven language with a maintained VM, null-safety, immutability and a static analyser — for a team that wants its C++ binding layer in the box rather than chosen from third parties.
- **weak_for:** running existing Squirrel 3 scripts unchanged (it is a dialect — port, don't drop in), projects that need vcpkg/Conan packages, tagged releases with release notes or exceptions across the boundary, and untrusted scripts beyond module selection and an opt-in, stop-only watchdog.
- **notable_users:** Gaijin Entertainment's own titles and tools — "used in dozens of games and other apps … transitioning to Quirrel since 2019, across all its projects and platforms" (README). *(vendor-reported; no third-party adopter found.)*

## Delta since 2023-01
Covered in `squirrel.md` § *Fork — Quirrel* (retrieved 2026-09-08) up to 4.29.1; since then, through 2026-10-09:
- **4.29.1 → 4.41.0** (2026-06-08 → 2026-09-16), still by "Cumulative update" commits; still no GitHub release after `v4.6.0` (2023-04-21) and no release notes after `HISTORY`'s 4.5.0.
- **Documentation replaced** (2026-09-16): the Sphinx manual gave way to a generated reference whose examples are run in CI, an embedding guide and per-language porting guides. The September record's "you need to study samples or read the code of SqRat" no longer appears verbatim; the new bindings page says the same thing more politely. The old URLs `squirrel.md` cites (`doc/modules/bindings.html`, `doc/diff_from_squirrel.html`, `doc/reference/language.html`) now return 404; their content moved to `doc/embedding/bindings.html`, `doc/coming-from/squirrel.html` and `doc/language/`.
- Over the whole window (from `squirrel.md`): async/await, the compile-time module system, `let`/`freeze`, null-safety operators, destructuring with type annotations, string interpolation, the static analyser, and the AST-based compiler — while the original Squirrel shipped nothing.

- **4.41.0 → 4.53.0 → 4.57.4** (2026-11-12, 2026-12-17), retrieved 2026-12-26: a run of removals. 4.57.4 dropped `async`/`await` and `sqasync.h`, typed `catch` clauses, 64-bit floats (`SQUSEDOUBLE`; `SQFloat` is always 32 bits) and, from the C++ layer, `Sqrat::Script`, `Sqrat::RootTable` and `Sqrat::RegistryTable`. It added `ClassType<T>::Detach` / `DetachAll`, which turn a use of a deleted C++ object into a script error, and the first test suite for Sqrat (`sqrat/tests`). Breaking changes arrive in minor versions, without a tag or a GitHub release.

## Sources
- https://github.com/GaijinEntertainment/quirrel — clone of `master` at `8d091e3` (2026-12-17), retrieved 2026-12-26 — supports: version 4.57.4, the change lists in the commit messages of 4.53.0 and 4.57.4, the removal of `sqratScript.h`, the current Sqrat headers, embed_score
- the minimal sample — compiled and run 2026-12-26 against `8d091e3` — supports: registration, raw compile / call / read-back, the empty-optional error path
- https://github.com/GaijinEntertainment/quirrel — clone of `master` at `19f17df` (2026-09-16), retrieved 2026-10-09 — supports: version 4.41.0 (`include/squirrel.h`), version-bump commits and dates, the 2019-11-15 rename commit, tags, 2026 commit authors, `CMakeLists.txt` (C++17, `-fno-rtti -fno-exceptions`), Sqrat headers (`sqratTable.h`, `sqratObject.h`, `sqratUtil.h`, `sqratFunction.h`, `sqratGlobalMethods.h`), watchdog (`squirrel/sqvm.cpp`, `squirrel/sqpcheader.h`), allocator (`squirrel/sqmem.cpp`), `HISTORY`
- release and commit feeds of the repository — run 2026-10-09 — supports: last_commit 2026-09-16, releases feed (v4.6.0 newest), 223 stars, MIT
- https://quirrel.io/doc/embedding/index.html — retrieved 2026-10-09 — supports: VM shape, "share nothing", the sandbox sentence, memory management
- https://quirrel.io/doc/embedding/bindings.html — retrieved 2026-10-09 — supports: Sqrat as the C++ layer, `Func`, `SquirrelFuncDeclString`, `Class<T>`, `SquirrelCtor`, the "introduction" scope note
- https://quirrel.io/doc/embedding/running.html — retrieved 2026-10-09 — supports: `sq_compile`, `sq_call`, compiler error handler
- https://quirrel.io/doc/capi/vm.html and https://quirrel.io/doc/capi/stdlib.html — retrieved 2026-10-09 — supports: watchdog description, build-time allocator, no auto-loaded stdlib
- https://quirrel.io/doc/language/annotations.html — retrieved 2026-10-09 — supports: typing
- https://quirrel.io/doc/coming-from/squirrel.html and https://quirrel.io/doc/language/directives.html — retrieved 2026-10-09 — supports: file-scope locality, `switch`/`delete` off by default, `#forbid-root-table`, the analyser's ~100 checks
- https://quirrel.io/doc/embedding/async.html — retrieved 2026-10-09 — supports: async runtime, pumping, threading
- https://raw.githubusercontent.com/microsoft/vcpkg/master/ports/quirrel/vcpkg.json and https://raw.githubusercontent.com/conan-io/conan-center-index/master/recipes/quirrel/config.yml — HTTP 404, 2026-10-09 — supports: no vcpkg port, no Conan recipe
- the minimal sample — compiled and run 2026-10-09 against `19f17df` — supports: one-line function/lambda/`std::function` registration, the `::` requirement, the empty-optional error path
- `squirrel.md` § *Fork — Quirrel* — retrieved 2026-09-08 — supports: README adoption quote, Sqrat provenance, the strict-dialect change list, the delta through 4.29.1

## Unverified
- **Independent adoption** — no third-party project using Quirrel was found (as in `squirrel.md`); the adoption figures are Gaijin's own.
- **What a C++ exception thrown from a bound function does** — Sqrat does not catch it and the VM is built with `-fno-exceptions`; whether it terminates the process or unwinds through the VM depends on the build and was not tested.
- **Performance** — Gaijin's "approaching LuaJIT non-JIT performance" stays vendor-reported (the docs now carry benchmark data files, `_bench.json` / `_vm_bench.json`; not examined, per the no-benchmarks decision).
