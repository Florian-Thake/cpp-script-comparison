# PocketPy

**Status:** maintained (computed as of 2026-12-26) · **Embed score:** 7 · [Overview](../README.md) · [Method](../METHOD.md)

- **id:** pocketpy
- **kind:** runtime
- **homepage:** https://pocketpy.github.io
- **repo:** https://github.com/pocketpy/pocketpy
- **license:** MIT
- **first_release:** 2022 (v0.4.8, 2022-12-09 — the oldest entry on the releases page)
- **latest_release:** v2.2.1 (2026-12-12)
- **last_commit:** 2026-12-21
- **releases_last_24mo:** 12
- **status:** maintained
- **community:** 2,144 stars, 241 forks (observed 2026-12-26; 10 open issues observed 2026-09-08). Author: blueloveTH (`pocketpy/pocketpy`,
  formerly `blueloveth/pocketpy` — several README badges still point at the old path). Public Discord,
  GitHub Sponsors, and a named commercial sponsor (Tesselmax) that states it embeds pocketpy in a
  shipping product. The repo carries Google Summer of Code application guides for **2024, 2025 and
  2026** (`docs/gsoc2024|2025|2026/`, removed from the tree in v2.2.1), which is three consecutive
  years of funded mentorship. The website moved from pocketpy.dev to pocketpy.github.io on 2026-09-26
  (the old address still answers).

Date caveat: for the two most recent releases the releases page and
the Atom feed disagree — v2.2.0 is 2026-09-04 (page) vs 2026-09-07 (feed `<updated>`), v2.1.3 is
2025-10-15 vs 2025-10-22. The feed's `<updated>` is an edit timestamp, so the page dates are the more
likely publication dates; both are recorded. Also note the feed lists v2.1.5 and v2.1.3-patch, which
the paginated releases page does not show.

`releases_last_24mo` counted over 2024-12-26 .. 2026-12-26 from the releases pages and feed: v2.0.5,
v2.0.6, v2.0.8, v2.1.1, v2.1.3, v2.1.3-patch, v2.1.4, v2.1.5, v2.1.6, v2.1.8, v2.2.0, v2.2.1 = 12
(v2.0.4 on 2024-12-23 is just outside).

## Verifying the description
pocketpy is often described as "a Python-subset implementation built for embedding in C++". Half of
that is right and half is now wrong, and the wrong half is the interesting part:

- **Python subset: confirmed.** The project's own comparison page states the goal plainly — "pkpy
  aims to be an alternative to lua for game scripting, not cpython for general purpose programming",
  close to CPython in syntax and semantics, deliberately incompatible in ecosystem.
- **Built for embedding: confirmed**, and more strongly than most. `py_initialize()` /
  `py_finalize()` are the first two entries of the C API, there is no `libpython`, no external
  dependency beyond the C standard library, and the whole engine ships as two amalgamated files.
- **"in C++": no longer true.** **pocketpy v2.0.0 (2024-09-17) was a complete rewrite from C++17 to
  C11.** The docs say so in one line — "pkpy v2.0 is a C11 project instead of C++17. All your
  existing code for v1.x won't work anymore" — and the release notes for v2.0.0 read "The first beta
  release of v2.x. We have completed the move to C11." The repository description today is "Portable
  Python 3.x Interpreter in Modern C for Game Scripting".

So the C++ story is now a *layer*, not the implementation: the same repository also ships
`include/pybind11/` — a pybind11-API-compatible C++17 header library (namespace `pkbind`) with its
own CI workflow. That layer, not the core, is what a C++ embedder actually writes against, and it is
what the `embed_score` below scores.

## C++ integration
- **api_style:** C-with-C++-wrapper — but both halves are first-party, in the same repository, under the
  same MIT licence. The C11 core API (`include/pocketpy/pocketpy.h`) is the documented default; the
  C++17 `pkbind` layer (`include/pybind11/`) is a pybind11-shaped alternative with a dedicated GitHub
  Actions workflow (`.github/workflows/pybind11.yml`) running gtest suites on Linux, Windows and macOS.
- **cpp_standard_required:** none for the C API (C11 — `--std=c11` is mandatory, and MSVC additionally needs
  `/utf-8` and `/experimental:c11atomics`). C++17 for the `pkbind` layer
  (`set(CMAKE_CXX_STANDARD 17)` in `include/pybind11/tests/CMakeLists.txt`). The core CMake project
  enables only the C language, so a C++ host compiles the layer as part of its own target.
- **distribution:** both — `add_subdirectory(pocketpy)` + `target_link_libraries(<target> pocketpy)` builds
  a static library, or you drop in the amalgamated `pocketpy.h` / `pocketpy.c` pair published as
  release assets. The C++ layer on top is header-only.
- **packaging:** CMake (recommended), amalgamated two-file drop-in, prebuilt CI artifacts (Android
  arm64-v8a/armeabi-v7a/x86_64, iOS, Linux x86_64, Windows x86_64), and downstream packages: a
  Flutter plugin on pub.dev, `godot-pocketpy`, a VS Code extension, raylib bindings.
  **vcpkg carries pocketpy at version 1.4.6** — the last release *before* the C11 rewrite, with a
  port description still reading "built on C++17 with STL". There is no Conan Center recipe. Anyone
  who installs pocketpy from vcpkg today gets a two-year-old, architecturally different engine.
- **footprint:** published as source. The v2.2.1 release assets are `pocketpy.c` = **1.26 MB** (1,255,933
  bytes) and `pocketpy.h` = **43.5 KB** (amalgamated, generated by `amalgamate.py`). Dependencies: the C
  standard library only. No official compiled-binary size figure was found; the stale vcpkg port
  describes the 1.x C++ engine as "~15K LOC".
- **embed_score:** 7 — the in-repo `pkbind` layer reproduces pybind11's ergonomics almost exactly
  (`py::scoped_interpreter`, `PYBIND11_EMBEDDED_MODULE`, `py::class_` with `py::init`,
  `def_readwrite`, `py::overload_cast`, operator binding, STL casters, exceptions both directions)
  over a self-contained 1.2 MB C engine that needs no `libpython` and supports 16 independent VMs —
  which on the anchors is 8-9 territory; what caps it is that this layer is the project's *second*
  API rather than its first. The C API is what the README, quick-start and every module page document
  and keep current, while the C++ layer is a documented subset: "does not provide the full upstream
  smart-pointer, NumPy, chrono, or callable conversion ecosystem", no multiple inheritance, and
  "process-wide object-pool and type-registration state", so its handles must not be shared across
  VMs or used concurrently. *(2026-12-26: the bindings page was rewritten for v2.2.1 around one
  complete, compilable program; the older feature checklist with "Exceptions: need further
  discussion" is gone. An earlier version of this record said the page used the wrong namespace;
  that was a mistake — `pybind11.h` line 44 defines `namespace pybind11 = pkbind;`, also in v2.2.0.)*
  Scored alone, the C API would be a 4: it is C, but a
  *modern* C — no `incref`/`decref` discipline (the VM is garbage-collected), typed accessors like
  `py_toint`/`py_newint`, and `PY_CHECK_ARGC` / `PY_CHECK_ARG_TYPE` macros instead of
  `PyArg_ParseTuple` — so it is a long way from CPython's raw C API without being C++.
- **register_cpp_function:** C — write `bool f(int argc, py_Ref argv)`, check arity and types yourself with
  `PY_CHECK_ARGC(2)` / `PY_CHECK_ARG_TYPE(0, tp_int)`, write the result into `py_retval()`, return
  `true`; then `py_newnativefunc(r0, f); py_setglobal(py_name("add"), r0);`. About 10 lines for a
  two-argument function. C++ — `m.def("add", [](int a, int b) { return a + b; });`, with
  `py::arg("a") = 1` defaults, `py::args` and `py::kwargs` supported.
- **register_cpp_class:** `py::class_<Point>(m, "Point").def(py::init<int, int>()).def_readonly("x",
  &Point::x).def_readwrite("y", &Point::y).def("__str__", &Point::stringfy);`. Overloads: yes, both
  for methods (`py::overload_cast<int, int>(&add)`, repeated `.def`) and for constructors.
  Inheritance: **single only** — `py::class_<Point3D, Point>(m, "Point3D", py::dynamic_attr())` works
  and automatic downcasting is ticked off, but multiple inheritance is unimplemented in the *language*
  itself, not just the binding. Enumerations, `def_property`, and operator binding via
  `pybind11/operators.h` (`py::self + py::self`) are supported. Not supported: instance/static fields
  ("may never be implemented in pocketpy because it requires a metaclass"), `std::shared_ptr` /
  `std::unique_ptr` / custom holders, `__new__` and `__del__`, and in-place operators.
- **exceptions_across_boundary:** yes in the C++ layer, and it is tested in both directions
  (`include/pybind11/tests/error.cpp`): `std::runtime_error` → `RuntimeError`, `domain_error` /
  `invalid_argument` / `length_error` / `range_error` → `ValueError`, `out_of_range` → `IndexError`,
  and a Python `raise` inside `py::exec` surfaces as a catchable `py::python_error` with
  `.match(tp_ValueError)`. The C API instead uses the classic C protocol: every fallible call returns
  `bool`, the error sits on the VM, and `py_printexc()` prints it — annotated in the header with
  `PY_RAISE` / `PY_RETURN` markers.
- **engine_thread_safety:** **the best answer in the Python group, with a hard ceiling.** State lives in a
  `VM` structure and the host may hold **up to 16 of them** — `py_switchvm(int index)`, "index of the
  VM ranging from 0 to 16 (exclusive)", plus `py_resetvm()`. Each VM may be touched by exactly one
  thread at a time; the docs are blunt that sharing one VM between threads "will crash it
  definitely". For real parallelism there is `pkpy.ComputeThread`, a Dart-isolate-style construct
  that runs a script on a *separate* VM in a separate thread with no shared state, exchanging
  arguments and results through `pickle` — the documented use case is running world generation off
  the game's main thread. Requires `PK_ENABLE_THREADS` (ON in the CMake defaults, OFF in the raw
  header default).

### Minimal sample
Both exist officially and both do the complete round trip. **The C one is the project's own front-page
example** — abridged here to the `add(int, int)` path, otherwise verbatim from `README.md` and
`docs/quick-start.md` (https://pocketpy.dev/quick-start/):

```c
#include "pocketpy.h"
#include <stdio.h>

static bool int_add(int argc, py_Ref argv) {
    PY_CHECK_ARGC(2);
    PY_CHECK_ARG_TYPE(0, tp_int);
    PY_CHECK_ARG_TYPE(1, tp_int);
    py_i64 a = py_toint(py_arg(0));
    py_i64 b = py_toint(py_arg(1));
    py_newint(py_retval(), a + b);
    return true;
}

int main() {
    py_initialize();                                   // create engine

    py_Ref r0 = py_tmpr0();
    py_newnativefunc(r0, int_add);                     // register C function
    py_setglobal(py_name("add"), r0);                  // ... as global `add`

    bool ok = py_exec("add(3, 7)", "<string>", EVAL_MODE, NULL);   // run script
    if(!ok) { py_printexc(); py_finalize(); return 1; }

    py_i64 res = py_toint(py_retval());                // read result back
    printf("Sum of 2 variables: %d\n", (int)res);      // 10

    py_finalize();
    return 0;
}
```

The C++ version, assembled from two official files in the repository — the fixture in
`include/pybind11/tests/test.h` and the `overload_cast` test at `include/pybind11/tests/function.cpp`
lines 384-394 (https://github.com/pocketpy/pocketpy/blob/main/include/pybind11/tests/function.cpp).
`EXPECT_EVAL_EQ(expr, expected)` is defined in `test.h` as
`EXPECT_EQ(py::eval(expr).cast<decltype(expected)>(), expected)`, so the assertion below *is* the
read-back into C++:

```cpp
#include <pybind11/pkbind.h>
namespace py = pkbind;                 // the docs write `= pybind11`; pybind11.h aliases it

int add(int a, int b) { return a + b; }
int add(int a, int b, int c) { return a + b + c; }

int main() {
    py::scoped_interpreter guard{};             // create engine (RAII)
    auto m = py::module::__main__();

    m.def("add", py::overload_cast<int, int>(add));        // register C++ function
    m.def("add", py::overload_cast<int, int, int>(add));   // ... and an overload

    int result = py::eval("add(1, 2)").cast<int>();        // run script, read back
    return result == 3 ? 0 : 1;
}
```

The docs also show the embedded-module form, which is character-for-character pybind11
(`docs/bindings-cpp.md`, https://pocketpy.dev/bindings-cpp/):

```cpp
PYBIND11_EMBEDDED_MODULE(example, m) {
    m.def("add", [](int a, int b) {
        return a + b;
    });
}
```

## Language & runtime
- **paradigms:** imperative, object-oriented (single inheritance), light functional (lambdas, closures,
  comprehensions, decorators).
- **typing:** dynamic. Annotations are parsed and allowed (`def f(a:int, b:float=1)`) but not enforced;
  `int` is 64-bit, and `bool` does **not** derive from `int` — they are independent types.
- **modern_features:** f-strings, list/dict comprehensions, star unpacking (only in last position —
  `a, *b, c = x` is unsupported), generators (`yield`, `yield from`), decorators, `with` blocks,
  `match`/`case` (implemented as sugar for `if`/`elif`/`else`), `dataclasses`, `enum`, `typing`.
  Missing on purpose: the descriptor protocol (`__get__`/`__set__` — but `@property` works),
  `__slots__`, `else`/`finally` clauses on `try..except`, in-place operator methods (`__iadd__` …),
  `__del__`, multiple inheritance, and **`async`/`await` (neither is a keyword in the lexer)**.
- **syntax_familiarity_to_cpp:** low — it is Python, indentation and all. High familiarity to anyone who
  has written Python, which is the actual point.
- **coroutines:** in-language generators only (`yield`, `yield from`). No async/await, no host-driven
  coroutine API.
- **suspendable_execution:** no host-side pause/resume of a running script. What exists instead is
  (a) `pkpy.ComputeThread`, which moves long work onto another VM in another thread, and
  (b) the watchdog, which *aborts* rather than suspends (below).
- **memory_model:** GC. The public API has no `incref`/`decref`; `py_gc_collect()` triggers a collection and
  `PK_GC_MIN_THRESHOLD` (default 20000) tunes it. A `gc` module is exposed to scripts.
- **bytecode_vm:** stack — a value stack of `PK_VM_STACK_SIZE` (default 16384) `py_TValue` slots, which the
  C API manipulates directly (`py_push`, `py_pop`, `py_pushtmp`, `py_vectorcall`). `PK_MAX_CO_VARNAMES`
  caps locals per function at 64. Compiled code can be serialised to `.pyc` (since v2.1.7) and run
  with `py_execo()`.
- **stdlib_richness:** small, game-shaped, and hand-written rather than inherited. C modules registered in
  every VM: `builtins`, `math`, `random`, `json`, `pickle`, `base64`, `time`, `sys`, `gc`, `dis`,
  `inspect`, `importlib`, `traceback`, `unicodedata`, `enum`, `easing`, `array2d`, `vmath`,
  `stdc` (`picoterm` and `conio` were removed in v2.2.1), plus `os`/`io` when `PK_ENABLE_OS=1`. Python-implemented modules ship
  as source in `python/`: `collections`, `datetime`, `dataclasses`, `functools`, `heapq`, `bisect`,
  `operator`, `typing`, `cmath`, `inspect`. Optional compile-time extra: `periphery` (Linux
  GPIO/I2C/SPI/serial); `lz4`, `cute_png` and `msgpack` were removed in v2.2.1. **No `subprocess`, no `socket`, no `ctypes`, no
  `threading`, no `re`, no `asyncio`, and no pip/PyPI ecosystem of any kind** — a CPython package
  will not run here.
- **modules_plugins:** host modules via `py_newmodule` (C) or `PYBIND11_EMBEDDED_MODULE` (C++); script
  modules through `importlib`; optional native plugin loading behind `PK_ENABLE_DLL` on desktop
  platforms; `.pyc` deployment for shipping bytecode instead of source.
- **web_network:** none exposed to scripts. A C-level socket implementation exists (`src/common/socket.c`)
  but sits behind `PK_ENABLE_OS` and serves the debug adapter; there is no documented Python-visible
  socket or HTTP module. An embedder who wants networking binds it.
- **sandboxing:** **better than CPython by a wide margin, and still not a security boundary. Both halves of
  that sentence matter.**

  What you genuinely get, all verified in the source:
  - **`PK_ENABLE_OS=0`** (a CMake option, default ON) compiles the entire `os` module *and* the `io`
    module out of the build — `pk__add_module_os()` and `pk__add_module_io()` become empty functions
    — which also removes the `open()` builtin, the socket layer, `conio`, DLL loading and the DAP
    debugger. That is one flag for "scripts cannot touch the filesystem or the shell", which CPython
    cannot offer at any price.
  - **`PK_ENABLE_WATCHDOG=1`** (default OFF) plus `py_watchdog_begin(timeout_ms)` /
    `py_watchdog_end()` arms a wall-clock deadline that the interpreter loop checks in `ceval.c` and
    turns into a catchable `TimeoutError("watchdog timeout")`. A runaway `while True:` is
    recoverable. Nothing in CPython does this.
  - **Bounded VM state**: a fixed value stack (`PK_VM_STACK_SIZE`, default 16384 slots),
    `sys.setrecursionlimit`, at most 16 VMs, and `py_resetvm()` to wipe one and start over.
  - **No `libpython`, no site-packages, no import path into the host OS by default**, and a language
    small enough that `eval`/`exec` reach a much smaller surface than CPython's introspection maze.

  What you do **not** get, and must not assume:
  - **`os.system` is one import away in the default build.** With `PK_ENABLE_OS=1` — the default —
    scripts get `os.system`, `os.remove`, `os.chdir`, `os.getcwd`, `os.path.exists`, `os.environ` and
    a full read/write `open()`. A "sandboxed" pocketpy that nobody reconfigured is a shell.
  - **The `stdc` module is registered unconditionally in every VM** and binds `malloc`, `free`,
    `memcpy`, `memset`, `memcmp`, `addressof`, `sizeof`, `read_cstr` and `write_cstr` straight into
    script reach (`src/modules/stdc.c`, called from `src/interpreter/vm.c` with no `#if` guard). Any
    script that can `import stdc` can read and write arbitrary process memory. This single fact means
    **pocketpy in its shipped configuration is not a defence against a hostile script**, however much
    more constrained it looks than CPython.
  - **No memory cap.** Since v2.2.1 all allocation goes through host-supplied callbacks
    (`py_appcallbacks()->malloc / realloc / free`, "shared by all VMs", to be set before the first
    allocation; the `PK_MALLOC` macros and the mimalloc option are gone). A host can count bytes
    there, but it cannot refuse cleanly: the engine has no out-of-memory error to raise, and the one
    check found in the source aborts (`c11__abort("... out of memory")`). It is process-wide, not
    per VM.
  - **No syscall isolation, no capability model, no per-script permissions.**
  - Documented **undefined behaviour** reachable from script text: deleting a builtin
    (`del int.__add__`), calling an unbound method with the wrong `self` (`int.__add__('1', 2)`),
    and two `__new__` misuses. UB, not an exception.

  The project now says the same: "Disabling OS access reduces the exposed facilities; it does not turn
  the interpreter into a security sandbox" (`docs/build.md`, v2.2.1). `stdc` is still registered
  unconditionally in v2.2.1.

  Honest summary for an embedder: pocketpy gives you the *resource* controls that CPython refuses to
  (kill a runaway script, remove filesystem access at compile time, throw a corrupted VM away) but
  not the *security* boundary, because the default module set includes raw memory primitives. If the
  scripts are untrusted, you still want a process boundary — but unlike CPython, you can get most of
  the way with a build configuration and an audit of `stdc`.
- **debug_tooling:** unusually good for an engine this size. A Debug Adapter Protocol implementation lives
  in the repo (`src/debugger/dap.c`, `src/debugger/core.c`, behind `PK_ENABLE_OS`), an official VS
  Code extension provides breakpoints and profiling, `docs/features/profiling.md` covers the profiler,
  a `dis` module exposes the disassembler, `traceback` and `inspect` are available to scripts, and the
  repo publishes Codecov coverage.
- **diagnostics_quality:** CPython-shaped tracebacks with the offending source line. The exact format is
  asserted by the test suite (`tests/802_traceback.py`), so this is the real output, not a paraphrase:

  ```
  Traceback (most recent call last):
    File "tests/802_traceback.py", line 9
      b = a[6]
  KeyError: 6
  ```

  (`.pyc`-deployed code keeps line numbers but loses the source line, which the docs state.)
- **docs_quality:** good structure, patchy currency. pocketpy.dev covers quick start, C-API reference,
  per-module pages, features (threading, debugging, profiling, deployment, undefined behaviour) and
  an explicit CPython-differences page — that last one is exactly what a comparison needs and most
  projects do not write. The docs were overhauled for v2.2.1: the stale performance page (v1.2.x
  numbers from the *pre-rewrite C++ engine*) was removed, and the C++ bindings page now opens with a
  complete embedded program.
  Published performance claims (withdrawn by the project on 2026-10-25; vendor-reported, unverified, and
  stale — measured on pkpy v1.2.6/1.2.7, i.e. the C++ implementation that no longer exists): "pkpy is as fast as cpython 3.9"; a primes
  benchmark table putting pkpy 1.2.7 at 2.385s against Lua 5.3.3 at 1.576s and CPython 3.8.10 at
  2.871s on one machine.

## Fit
- **best_for:** a C or C++ application — games above all — that wants Python-flavoured scripting with no
  `libpython`, no interpreter singleton, up to 16 independent VMs, a two-file drop-in build, a
  watchdog for runaway scripts, and a pybind11-shaped C++ API if it wants one.
- **weak_for:** running *actual* Python — no pip, no C extensions, no `re`/`socket`/`subprocess`/`asyncio`,
  and a subset that omits descriptors, multiple inheritance, `finally`-with-`except` and in-place
  operators; also untrusted scripts, unless you turn `PK_ENABLE_OS` off and deal with `stdc`.
- **notable_users:** **TIC-80** — verified independently: its `.gitmodules` vendors
  `https://github.com/pocketpy/pocketpy.git` at `vendor/pocketpy`, which is how TIC-80 offers Python
  as a cartridge language. **Tesselmax.EM** (fdtd.io), the project's premium sponsor, states "Tesselmax
  embeds pocketpy as the scripting engine in our simulation console, so user scripts drive geometry,
  materials, sources, and post-processing". Also listed in the README's *Used By* table:
  `godot-pocketpy`, `py-js` (Max/MSP externals), `crescent` (2D game engine), `orxpy` (orx engine),
  CANopenTerm.

## Delta since 2023-01
January 2023 pocketpy was at v0.6.2/v0.8.x — a young C++17 single-header project. Everything below is
inside the window, and one item dominates it.

- **2023**: the 1.x line matures (v1.0 through v1.3.x), still C++17 with the STL.
- **2024-01 .. 2024-06**: v1.4.0 (2024-01-30) → **v1.4.6 (2024-06-25)**, the last release of the C++
  implementation.
- **2024-09-17 — v2.0.0: the rewrite.** C++17 out, **C11 in**, described by the project as a complete
  break: "All your existing code for v1.x won't work anymore." The release note is one sentence: "The
  first beta release of v2.x. We have completed the move to C11." Two API sets replace the old C++
  one — the C API for C users, and the pybind11-compatible C++17 `pkbind` layer for C++ users. This
  is the single most important fact about pocketpy for any comparison written before late 2024:
  articles, package ports and forum posts describing "a C++17 header-only Python interpreter" are
  describing a version the project abandoned.
- **2024-10 .. 2025-04**: v2.0.1 → v2.0.8, stabilising the new core (six releases in six months).
- **2025-08 .. 2026-03**: v2.1.1 → v2.1.8. This line is where the *embedding* story got its
  distinctive parts, all present in the current tree: `pkpy.ComputeThread` (parallel VMs exchanging
  pickled values), the optional watchdog with `TimeoutError`, the DAP debugger and VS Code extension,
  `.pyc` bytecode deployment (documented as requiring ≥ 2.1.7), the `array2d`/`vmath` game modules,
  and `PK_ENABLE_DETERMINISM` (`-ffp-contract=off`) for lockstep-deterministic float behaviour.
- **2026-09-04/07 — v2.2.0**, after a ~6-month gap since v2.1.8.
- **2026-12-12 — v2.2.1**: bug fixes (string search by character index, `None` hashable, required
  parameters passed by keyword, an integer overflow in `array2d` dimensions, `**kwargs` order in the
  C++ layer), application-level allocation and debugger callbacks, and a clean-up that removes the
  bundled `lz4`, `msgpack` and `cute_png` modules as well as `conio`, `picoterm` and `colorcvt`.
- **Governance/naming**: the project moved from `blueloveth/pocketpy` to the `pocketpy` organisation
  (README badges still link to the old owner). Licence: **MIT throughout, no change**. No fork of
  consequence found.
- **Ecosystem drift worth flagging**: the **vcpkg port is frozen at 1.4.6** with a description
  advertising the dead C++17 engine, and there is no Conan recipe — so the two C++ package managers a
  C++ team is most likely to reach for either mislead them or ignore the project. The supported paths
  are the git submodule and the amalgamated files.

## Sources
- https://github.com/pocketpy/pocketpy — retrieved 2026-09-08 — supports: stars (2,114), open issues (10), MIT, repo description "Portable Python 3.x Interpreter in Modern C for Game Scripting"
- https://github.com/pocketpy/pocketpy/commits.atom — retrieved 2026-09-08 — supports: last_commit (2026-09-07T10:42:12Z)
- https://github.com/pocketpy/pocketpy/releases.atom and /releases?page=1..7 — retrieved 2026-09-08 — supports: latest_release, releases_last_24mo, first_release (v0.4.8, 2022-12-09), v2.0.0 = 2024-09-17, v1.4.6 = 2024-06-25, the page-vs-feed date discrepancies
- https://api.github.com/repos/pocketpy/pocketpy/releases/tags/v2.0.0 — retrieved 2026-09-08 — supports: v2.0.0 published_at 2024-09-17, release note "We have completed the move to C11"
- https://github.com/pocketpy/pocketpy/releases/expanded_assets/v2.2.0 — retrieved 2026-09-08 — supports: footprint (pocketpy.c 1.23 MB, pocketpy.h 42.1 KB)
- https://raw.githubusercontent.com/pocketpy/pocketpy/main/README.md — retrieved 2026-09-08 — supports: C11 pitch, the C minimal sample, feature table, Used By list, sponsor statement, published performance claims
- https://raw.githubusercontent.com/pocketpy/pocketpy/main/docs/index.md — retrieved 2026-09-08 — supports: **"pkpy v2.0 is a C11 project instead of C++17"**, the two API sets, supported platforms
- https://raw.githubusercontent.com/pocketpy/pocketpy/main/docs/quick-start.md — retrieved 2026-09-08 — supports: build integration, compile flags, prebuilt artifacts, the C minimal sample
- https://raw.githubusercontent.com/pocketpy/pocketpy/main/docs/bindings-cpp.md — retrieved 2026-09-08 — supports: the C++ layer's documented surface, `PYBIND11_EMBEDDED_MODULE`, class/operator binding, the pybind11 feature checklist and its gaps, CPython behavioural differences
- https://raw.githubusercontent.com/pocketpy/pocketpy/main/docs/features/differences.md — retrieved 2026-09-08 — supports: the Python-compatibility limits (unimplemented features, different behaviours), the "alternative to lua for game scripting" design goal
- https://raw.githubusercontent.com/pocketpy/pocketpy/main/docs/features/threading.md — retrieved 2026-09-08 — supports: 16 VMs, one thread per VM, ComputeThread and its pickle-based data exchange
- https://raw.githubusercontent.com/pocketpy/pocketpy/main/docs/features/ub.md — retrieved 2026-09-08 — supports: documented undefined behaviour reachable from scripts
- https://raw.githubusercontent.com/pocketpy/pocketpy/main/docs/features/deploy.md — retrieved 2026-09-08 — supports: `.pyc` deployment (≥ 2.1.7), `py_execo`, traceback consequences
- https://raw.githubusercontent.com/pocketpy/pocketpy/main/docs/performance.md — retrieved 2026-09-08 — supports: the vendor-reported performance claims and their v1.2.6/1.2.7 provenance
- https://github.com/pocketpy/pocketpy/blob/main/CMakeOptions.txt and CMakeLists.txt — retrieved 2026-09-08 — supports: PK_ENABLE_OS / PK_ENABLE_WATCHDOG / PK_ENABLE_THREADS / PK_ENABLE_DLL / PK_ENABLE_DETERMINISM / PK_ENABLE_MIMALLOC, optional modules, C11-only project languages
- https://github.com/pocketpy/pocketpy/blob/main/include/pocketpy/config.h — retrieved 2026-09-08 — supports: PK_VERSION 2.2.0, defaults for the feature flags, PK_GC_MIN_THRESHOLD 20000, PK_VM_STACK_SIZE 16384, PK_MAX_CO_VARNAMES 64, PK_MALLOC
- https://github.com/pocketpy/pocketpy/blob/main/include/pocketpy/pocketpy.h — retrieved 2026-09-08 — supports: py_initialize/py_finalize/py_switchvm ("0 to 16 (exclusive)")/py_resetvm, py_watchdog_begin/end, py_gc_collect, the stack API, PY_RAISE/PY_RETURN annotations
- https://github.com/pocketpy/pocketpy/blob/main/src/modules/os.c — retrieved 2026-09-08 — supports: what `PK_ENABLE_OS` gates (os.system/remove/chdir/getcwd/path.exists/environ, io.FileIO, the `open` builtin) and that both module registrations become no-ops when it is 0
- https://github.com/pocketpy/pocketpy/blob/main/src/modules/stdc.c and src/interpreter/vm.c — retrieved 2026-09-08 — supports: **the `stdc` module (malloc/free/memcpy/memset/addressof/read_cstr/write_cstr) is registered unconditionally in every VM**
- https://github.com/pocketpy/pocketpy/blob/main/src/interpreter/ceval.c and src/modules/pkpy.c — retrieved 2026-09-08 — supports: the watchdog check in the interpreter loop and `TimeoutError("watchdog timeout")`
- https://github.com/pocketpy/pocketpy/blob/main/tests/802_traceback.py — retrieved 2026-09-08 — supports: the verbatim error-message example
- https://github.com/pocketpy/pocketpy/blob/main/include/pybind11/ (pybind11.h, embed.h, pkbind.h, internal/module.h, tests/) — retrieved 2026-09-08 — supports: `pkbind::scoped_interpreter`, `PYBIND11_EMBEDDED_MODULE` / `PYBIND11_MODULE`, the real namespace name, the C++ minimal sample, exception tests
- https://github.com/pocketpy/pocketpy/blob/main/.github/workflows/pybind11.yml and include/pybind11/tests/CMakeLists.txt — retrieved 2026-09-08 — supports: the C++ layer is CI-tested on Linux/Windows/macOS at C++17 with gtest
- https://github.com/pocketpy/pocketpy/commits/main/include/pybind11.atom — retrieved 2026-09-08 — supports: the C++ layer's most recent commit (2026-03-23), i.e. maintained but slower-moving than the core
- https://raw.githubusercontent.com/microsoft/vcpkg/master/ports/pocketpy/vcpkg.json — retrieved 2026-09-08 — supports: **vcpkg port frozen at 1.4.6**, description still "built on C++17 with STL"
- https://raw.githubusercontent.com/conan-io/conan-center-index/master/recipes/pocketpy/config.yml — retrieved 2026-09-08 — HTTP 404, supports: no Conan Center recipe
- https://raw.githubusercontent.com/nesbox/TIC-80/main/.gitmodules — retrieved 2026-09-08 — supports: notable_users, TIC-80 vendors pocketpy as a submodule
- https://github.com/pocketpy/pocketpy/releases/tag/v2.2.1 and v2.2.0 — retrieved 2026-12-26 — supports: latest_release, dates, change list, asset sizes
- shallow clone of `pocketpy/pocketpy` at tag v2.2.1 and `git clone --bare --filter=tree:0` of `main` — 2026-12-26 — supports: `py_Callbacks` allocators, `namespace pybind11 = pkbind`, `stdc` still unconditional, removed modules, `docs/bindings-cpp.md`, `docs/build.md`, last_commit 2026-12-21, website move 2026-09-26
- https://github.com/pocketpy/pocketpy/commits/main/include/pybind11.atom — retrieved 2026-12-26 — supports: the C++ layer's last commit 2026-11-03
- vcpkg.json and Conan recipe URLs as above — retrieved 2026-12-26 — supports: vcpkg still 1.4.6, no Conan recipe

## Unverified
- **Whether an embedder can remove the `stdc` module (or individual `os` functions) at runtime.**
  `PK_ENABLE_OS` is a compile-time answer for `os`/`io`, but `stdc` has no flag, and I found no
  documented API for deleting a registered module from a live VM. This is the Unverified item with
  the most decision weight in this record: it is the difference between "pocketpy can be hardened by
  configuration" and "pocketpy needs a source patch to be hardened". Anyone evaluating it for
  untrusted scripts must settle this first.
- **Compiled binary size.** Only source sizes are published (1.23 MB `.c` + 42.1 KB `.h`). No
  official figure for the linked library or a minimal host was found, and producing one would be my
  own measurement.
- **Current performance.** Every published number predates the C11 rewrite by two years. There is no
  vendor claim about v2.x performance at all, so nothing in this record should be read as a
  statement about how fast pocketpy is today.
- **Fork count and Discord activity level** — not extractable from the repo HTML in this session.
- **Release-date precision for v2.2.0 and v2.1.3** — page and feed disagree by 3 and 7 days (see the
  caveat at the top). Neither affects the status classification.
- **Whether `godot-pocketpy`, `py-js`, `crescent`, `orxpy` and CANopenTerm are current users.** They
  are listed in pocketpy's own README, which is a primary source for the claim but a self-reported
  one; only TIC-80 and the sponsor's own statement were verified independently here.
