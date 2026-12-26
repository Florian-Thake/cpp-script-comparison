# pybind11

**Status:** maintained (computed as of 2026-12-26) · **Embed score:** 9 · [Overview](../README.md) · [Method](../METHOD.md)

- **id:** pybind11
- **kind:** binding
- **homepage:** https://pybind11.readthedocs.io/
- **repo:** https://github.com/pybind/pybind11
- **license:** BSD-3-Clause
- **first_release:** 2015 (v1.0 tagged 2015-10-15)
- **latest_release:** v3.1.0 (2026-08-06)
- **last_commit:** 2026-12-26
- **releases_last_24mo:** 6
- **status:** maintained
- **community:** 18,054 stars (observed 2026-12-26; 726 open issues, 2,321 forks observed 2026-09-06). Created by
  Wenzel Jakob; now a multi-maintainer project (Ralf Grosse-Kunstleve, Henry Schreiner,
  Aaron Gokaslan and others credited in the README), with GitHub Discussions and a Gitter
  channel linked from the README, and CI sponsored in part by Google.

The 6 releases in the window 2024-12-26 .. 2026-12-26: 3.1.0 (2026-08-06), 3.0.4 (2026-04-18),
3.0.3 (2026-03-31), 3.0.2 (2026-02-16), 3.0.1 (2025-08-22), 3.0.0 (2025-07-10); the three
same-day backport releases 2.13.6 / 2.12.1 / 2.11.2 (2024-09-13) have left it. On 2026-12-26
the changelog's top entry is "3.2.0 (IN DEVELOPMENT)", still empty, while `master` receives
several commits a day. Dates are the changelog's; GitHub's
`published_at` differs by up to eight days for a few of them (3.0.0: changelog 2025-07-10,
GitHub 2025-07-18).

## C++ integration
- **api_style:** modern-C++
- **cpp_standard_required:** C++11 is the floor the README still claims ("This compact
  implementation was possible thanks to some C++11 language features"); the docs' own build
  examples use `-std=c++11`, and the CMake helper defaults to the compiler default but not
  below C++11. C++14/17 are exercised in CI and unlock extra features. As of 3.1.0 the
  Python floor is 3.9 (3.8 support removed) and MSVC 2017 is no longer supported.
- **distribution:** header-only
- **packaging:** pip (`pybind11`), conda-forge, vcpkg (port at 3.1.0 as of 2026-12-26), Conan
  Center (recipe up to 3.1.0), CMake `find_package(pybind11)` or `add_subdirectory`, Bazel,
  Meson. `python -m pybind11 --includes` emits compiler flags.
- **footprint:** header-only; the README states the core headers are "~4K lines of code" without
  comments. No published binary-size figure.
- **embed_score:** 9 — embedding is a first-class, separately documented mode with an RAII guard
  (`py::scoped_interpreter`), a one-macro path to exposing C++ (`PYBIND11_EMBEDDED_MODULE`),
  natural bidirectional conversion (`.cast<int>()`, `py::dict`, `_a` literals) and a
  one-target CMake integration (`pybind11::embed`). What keeps it off 10 is that the
  interpreter is a process-wide singleton — "creating two concurrent `scoped_interpreter`
  guards is a fatal error", and running N independent engines means sub-interpreters, which
  the docs themselves flag with four separate warnings and "Proceed with caution (and lots
  of testing)!".
- **register_cpp_function:** one line inside an embedded-module macro —
  `m.def("add", [](int i, int j) { return i + j; });`. Lambdas, free functions, member
  functions, default arguments, `*args`/`**kwargs`, keyword-only and named arguments all
  supported.
- **register_cpp_class:** `py::class_<T>` with constructors (`py::init<...>`), methods, properties,
  operators, pickling, and enums. Overloads: yes — repeated `.def()` on the same name builds
  an overload chain resolved at call time, with `py::overload_cast<Args...>` to disambiguate
  a C++ overload set. Inheritance: yes, including multiple inheritance, virtual-function
  overriding from Python via trampoline classes, and automatic downcasting. v3.0 merged the
  long-running `smart_holder` branch, fixing the historical `std::shared_ptr`/`unique_ptr`
  holder problems.
- **exceptions_across_boundary:** yes, both directions, and this is a core feature rather than an
  afterthought. C++ exceptions thrown in a bound function are translated to Python
  exceptions; a Python error raised in code called from C++ surfaces as
  `py::error_already_set`, a real C++ exception carrying the Python traceback. Custom
  translators can be registered. One embedding-specific trap the docs call out: constructing
  `error_already_set` and calling `error_already_set::what()` acquire the GIL, so Python
  exceptions must be handled while an interpreter is active.
- **engine_thread_safety:** `py::gil_scoped_acquire` / `py::gil_scoped_release` RAII guards.
  For N engines in N threads: since v3.0 there is a dedicated `pybind11/subinterpreter.h`
  with `py::subinterpreter` (movable, shareable between threads), `py::scoped_subinterpreter`,
  and `py::subinterpreter_scoped_activate`; requires Python 3.12+, and each interpreter
  gets its own GIL so separate threads do achieve true concurrency. An embedded module must
  opt in with `py::multiple_interpreters::per_interpreter_gil()` (or `shared_gil()` for the
  legacy model) or Python raises `ImportError` when it is imported in a sub-interpreter.
  v3.1.0 adds `py::subinterpreter_thread_state`, an RAII wrapper owning a reusable
  `PyThreadState` so an OS thread can re-enter sub-interpreters without creating and
  destroying a thread state every time. Free-threading: opt in per module with
  `py::mod_gil_not_used()`; pybind11's internal data structures are documented as thread
  safe, and `py::scoped_critical_section` was added in v3.0. The docs are explicit that
  "enabling your module to be used with free-threading is also your promise that your code
  is thread safe", and that sub-interpreter safety and free-threading safety are independent
  properties — neither implies the other.

### Minimal sample
This one exists officially and does the whole round trip. Verbatim from
`docs/advanced/embedding.rst`, §*Adding embedded modules*
(https://pybind11.readthedocs.io/en/stable/advanced/embedding.html#adding-embedded-modules):

```cpp
#include <pybind11/embed.h>
namespace py = pybind11;

PYBIND11_EMBEDDED_MODULE(fast_calc, m) {
    // `m` is a `py::module_` which is used to bind functions and classes
    m.def("add", [](int i, int j) {
        return i + j;
    });
}

int main() {
    py::scoped_interpreter guard{};

    auto fast_calc = py::module_::import("fast_calc");
    auto result = fast_calc.attr("add")(1, 2).cast<int>();
    assert(result == 3);
}
```

To run it as *script text* rather than an attribute call, the same document's
§*Executing Python code* shows the exec-plus-read-back form:

```cpp
#include <pybind11/embed.h>
#include <iostream>

namespace py = pybind11;
using namespace py::literals;

int main() {
    py::scoped_interpreter guard{};

    auto locals = py::dict("name"_a="World", "number"_a=42);
    py::exec(R"(
        message = "Hello, {name}! The answer is {number}".format(**locals())
    )", py::globals(), locals);

    auto message = locals["message"].cast<std::string>();
    std::cout << message;
}
```

and the whole build integration, also from that page:

```cmake
cmake_minimum_required(VERSION 3.15...4.2)
project(example)

find_package(pybind11 REQUIRED)  # or `add_subdirectory(pybind11)`

add_executable(example main.cpp)
target_link_libraries(example PRIVATE pybind11::embed)
```

## Embedding support specifically
pybind11 is the one library in this group that treats embedding as a supported, documented
mode rather than a side effect. Concretely, what it provides that the raw C API does not:

- **`pybind11/embed.h`** — a dedicated header. `py::scoped_interpreter guard{}` starts the
  interpreter and shuts it down on scope exit; `initialize_interpreter()` /
  `finalize_interpreter()` are the manual pair. The docs warn explicitly: "Do not use the raw
  CPython API functions `Py_Initialize` and `Py_Finalize` as these do not properly handle the
  lifetime of pybind11's internal data."
- **`pybind11::embed`** — a CMake target that resolves the `libpython` link flags for you.
  This is the same problem CPython's own docs describe as "not necessarily trivial".
- **`PYBIND11_EMBEDDED_MODULE`** — unlike an extension module, where a translation unit gets
  exactly one `PYBIND11_MODULE`, an embedding host can declare an unlimited number of these
  (unique names, global scope). They are added to Python's builtins, so scripts loaded from
  disk can `import` them like any other module.
- **Working directory on `sys.path`** — "For convenience, the current working directory is
  included in `sys.path` when embedding the interpreter", so loading user scripts from a
  folder Just Works.
- **`module_::reload()`** — the docs call out the exact embedding use case: "scenarios where
  the application imports a user defined data processing script which needs to be updated
  after changes by the user". Note it does not reload recursively.
- **Restartable interpreters** — destroying the guard and creating a new one restarts the
  interpreter, and pybind11-created modules are safe to re-initialize. Third-party extension
  modules are not: "Python itself cannot completely unload extension modules", so memory may
  not all be freed across a restart.
- **Sub-interpreters (v3.0+, Python 3.12+)** — `pybind11/subinterpreter.h`, described above.
  The docs' own *Best Practices for sub-interpreter safety* section is the most honest thing
  written about this anywhere: multiple independent GILs in one program means you must now
  reason about deadlocks between GILs and your own C++ locks; concurrent calls from different
  interpreters can enter the same C++ code on different threads; in Python 3.12
  sub-interpreters must be destroyed on the OS thread that created them; and creating or
  destroying one in a free-threaded build may trigger a stop-the-world.

The cost is inherited wholesale from CPython: you still link and ship `libpython`, you still
ship the standard library, you still get the version coupling. pybind11 makes the *API*
pleasant; it does nothing about the *deployment* bill. See the cpython record for that.

## Language & runtime
The language is CPython's — see the cpython record for paradigms, typing, modern_features,
syntax_familiarity_to_cpp, coroutines, memory_model, bytecode_vm, stdlib_richness and
web_network. pybind11 changes none of them. Fields where pybind11 specifically differs:

- **suspendable_execution:** unchanged from CPython (cooperative only); pybind11 adds no
  host-driven suspension mechanism.
- **modules_plugins:** adds host-provided builtin modules via `PYBIND11_EMBEDDED_MODULE` on top of
  CPython's import system.
- **sandboxing:** **none, and pybind11 makes the situation strictly worse, not better.** It embeds
  a real CPython, so every point in the cpython record applies unchanged — no instruction
  limit, no memory cap, no syscall isolation, `os`/`subprocess`/`ctypes` reachable. On top of
  that, the whole purpose of the library is to hand scripts direct, typed access to your C++
  objects: a `py::class_<T>` exposing a raw pointer, a `.def()` that writes to a buffer, or a
  bound method with an out-of-range index is now reachable from any line of script text. The
  docs contain no security or sandboxing section at all, and the search for "sandbox" in the
  embedding documentation returns nothing. If the scripts are untrusted, the boundary has to
  be a process, not a `py::class_`.
- **debug_tooling:** CPython's, plus the C++ side is ordinary C++ — a native debugger steps
  straight through `m.def()` lambdas. The docs added a dedicated "Double locking, deadlocking,
  GIL" document in v3.0.
- **diagnostics_quality:** good on both sides. Python-side errors keep their real traceback and
  arrive in C++ as `py::error_already_set`. Overload-resolution failures produce a
  `TypeError` listing every candidate signature with its C++ types, which is the single most
  useful error the library emits. The v3.1.0 changelog shows the maintainers fixing an
  off-by-one in reported line numbers for evaluated source, so the line-number fidelity of
  `py::exec` is actively maintained.
- **docs_quality:** strong, and unusually honest about sharp edges — the embedding page carries
  four explicit `.. warning::` blocks and a "Best Practices" section that enumerates the ways
  sub-interpreters will bite you. A PDF build is published alongside the HTML.

## Fit
- **best_for:** a C++ application that wants a full, real Python 3 available to trusted scripts,
  with C++ classes and functions exposed idiomatically and almost no boilerplate — and whose
  authors are willing to ship libpython and a standard library.
- **weak_for:** untrusted scripts; small-footprint or single-file distribution; and any host that
  wants many truly independent script engines cheaply (sub-interpreters work but are
  Python 3.12+, carry real threading hazards, and are not free).
- **notable_users:** not established from primary sources within this session for the *embedding*
  use specifically — see Unverified. The library as a whole is packaged in vcpkg, Conan
  Center and conda-forge, which is evidence of broad adoption but not of who embeds it.

## Delta since 2023-01
The window contains the biggest release in pybind11's history.
- **2.11.0 / 2.11.1 (July 2023)**, **2.12.0 (2024-03-27)**, **2.13.x (June–Sept 2024)** —
  incremental. 2.13 is where free-threading support first appeared.
- **2024-09-13** — three same-day backport releases (2.11.2, 2.12.1, 2.13.6), the project
  maintaining several lines at once.
- **v3.0.0 (2025-07-10)** — the major version bump, and the one that matters for embedders:
  - **The `smart_holder` branch was merged into master.** This was a years-long parallel
    branch fixing the `std::shared_ptr`/`std::unique_ptr` holder problems; it is now the
    mainline behaviour.
  - **Sub-interpreter support**, both isolated (separate GILs) and legacy (shared GIL), via
    the new `pybind11/subinterpreter.h` and the `py::multiple_interpreters::*` module tags —
    the first time pybind11 could run several independent Python environments in one host
    process.
  - **`PYBIND11_EMBEDDED_MODULE` was reimplemented** to support the new
    `py::mod_gil_not_used()` and `py::multiple_interpreters::*` tags, putting embedded modules
    on the same footing as extension modules.
  - **Free-threading hardening**: several data races fixed (shared static access,
    `all_type_info()`, exception translation), `py::scoped_critical_section` added,
    `pybind11/gil_simple.h` factored out of `gil.h`, and a new "Double locking, deadlocking,
    GIL" document.
  - Removals: Python 3.7, PyPy 3.8/3.9, CMake < 3.15, pybind11 v2 internals versions 4/5/6,
    `make_simple_namespace`, `PYBIND11_NUMPY_1_ONLY`, `PYBIND11_GLOBAL_SDIST`.
- **v3.0.1 – v3.0.4 (Aug 2025 – Apr 2026)** — bug fixes.
- **v3.1.0 (2026-08-06)** — Python 3.8 and MSVC 2017 support dropped (floor is now
  Python 3.9); strict-mode numeric conversions changed for PEP 484 compatibility (`float`
  now accepts `int`, `complex` accepts `int` and `float`); `subinterpreter_thread_state`
  added; and a specifically embedder-facing bug fixed — a crash in
  `py::subinterpreter::create()` when called with no current `PyThreadState`, "for example
  from an embedder that ended initialization with `PyEval_SaveThread()`, or from a worker
  thread that has never touched Python".
- **Since 2026-09**: no release; 3.2.0 is in development on `master` (last commit 2026-12-26),
  including the removal of free-threaded Python 3.13 support and many lifetime and leak fixes.
- No licence change (BSD-3-Clause throughout), no governance change, no fork. nanobind, by
  the same original author, is a separate project rather than a fork — and explicitly points
  users needing embedding *back* to pybind11.

## Sources
- https://api.github.com/repos/pybind/pybind11 — retrieved 2026-09-06 — supports: community, homepage, status
- https://github.com/pybind/pybind11/commits/master.atom — retrieved 2026-09-06 — supports: last_commit
- https://github.com/pybind/pybind11/releases.atom — retrieved 2026-09-06 — supports: latest_release, release dates
- https://github.com/pybind/pybind11/releases/tag/v1.0 — retrieved 2026-09-06 — supports: first_release (v1.0 tagged 2015-10-15)
- https://raw.githubusercontent.com/pybind/pybind11/master/LICENSE — retrieved 2026-09-06 — supports: license (3-clause BSD text, Wenzel Jakob 2016)
- https://raw.githubusercontent.com/pybind/pybind11/master/README.rst — retrieved 2026-09-06 — supports: header-only, ~4K lines, CPython 3.9+/PyPy/GraalPy, C++11, maintainers
- https://pybind11.readthedocs.io/en/stable/advanced/embedding.html and its source docs/advanced/embedding.rst — retrieved 2026-09-06 — supports: the entire embedding section, minimal sample, CMake target, warnings, sub-interpreter best practices
- https://raw.githubusercontent.com/pybind/pybind11/master/docs/advanced/misc.rst — retrieved 2026-09-06 — supports: free-threading and sub-interpreter module tags, their independence
- https://raw.githubusercontent.com/pybind/pybind11/master/docs/changelog.md — retrieved 2026-09-06 — supports: releases_last_24mo, the whole Delta section, v3.0/v3.1 contents
- https://raw.githubusercontent.com/pybind/pybind11/master/docs/compiling.rst — retrieved 2026-09-06 — supports: cpp_standard_required, build flags
- https://raw.githubusercontent.com/microsoft/vcpkg/master/ports/pybind11/vcpkg.json — retrieved 2026-09-06 — supports: packaging (vcpkg at 3.1.0)
- https://raw.githubusercontent.com/conan-io/conan-center-index/master/recipes/pybind11/config.yml — retrieved 2026-09-06 — supports: packaging (Conan up to 3.0.1)
- https://raw.githubusercontent.com/pybind/pybind11/master/docs/changelog.md and https://github.com/pybind/pybind11/commits/master.atom — retrieved 2026-12-26 — supports: 3.1.0 still the latest release, 3.2.0 in development, last_commit, releases_last_24mo, dropped free-threaded 3.13
- harvest of https://github.com/pybind/pybind11 — retrieved 2026-12-26 — supports: stars
- vcpkg.json and Conan config.yml (URLs as above) — retrieved 2026-12-26 — supports: vcpkg 3.1.0, Conan 3.1.0

## Unverified
- **notable_users for embedding specifically** — the README lists contributors, not adopters,
  and I found no official "used by" page. Named products that embed pybind11 (as opposed to
  using it for extension modules) could not be established from primary sources in this
  session. This is the field most likely to matter to someone weighing pybind11 against a
  purpose-built embedded engine, since "18k stars" measures the *extending* use case, which
  is not the one under evaluation.
- footprint as compiled binary size — pybind11 is header-only and publishes no binary-size
  figure of its own. nanobind publishes comparative numbers claiming pybind11 binaries are
  ~5x larger than nanobind's; those are recorded in the nanobind record as vendor-reported.
- The docs describe free-threading as targeting "the experimental free-threaded builds of
  Python versions 3.13+". As of CPython 3.14 (PEP 779) that build is no longer experimental,
  so the pybind11 wording is stale rather than wrong. I did not find an updated statement.
