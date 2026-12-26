# nanobind

**Status:** maintained (computed as of 2026-12-26) · **Embed score:** n/a · [Overview](../README.md) · [Method](../METHOD.md)

- **id:** nanobind
- **kind:** binding
- **homepage:** https://nanobind.readthedocs.io/
- **repo:** https://github.com/wjakob/nanobind
- **license:** BSD-3-Clause
- **first_release:** 2022 (v0.0.1, changelog dated Feb 21, 2022; v1.0.0 on Mar 28, 2023)
- **latest_release:** v3.1.0 (2026-09-18 per PyPI and the releases feed; the changelog heading says "Sep 28, 2026")
- **last_commit:** 2026-11-01
- **releases_last_24mo:** 19
- **status:** maintained
- **community:** 3,837 stars (observed 2026-12-26; 12 open issues, 20 open pull requests observed 2026-09-08). Written and
  led by Wenzel Jakob (EPFL), who also started pybind11 in 2015 — the two projects share an author,
  a syntax and a licence, but not a codebase. The README carries migration testimonials from IREE,
  XLA/MLIR, Apple MLX, JAX, FEniCS/DOLFINx and PennyLane, each linked to its primary source.

Date caveat: PyPI's upload date and the GitHub release feed agree on 2026-09-18 for v3.1.0, while the
project's own changelog heads it "Sep 28, 2026". The PyPI date is used here. (v3.0.1 had the same kind
of difference by one day: 2026-08-27 on PyPI, Aug 28 in the changelog.)

`releases_last_24mo` counted from PyPI upload dates over 2024-12-26 .. 2026-12-26: 2.5.0, 2.6.0,
2.6.1, 2.7.0, 2.8.0, 2.9.0, 2.9.1, 2.9.2, 2.10.0, 2.10.1, 2.10.2, 2.11.0, 2.12.0, 2.13.0, 2.14.0,
2.15.0, 3.0.0, 3.0.1, 3.1.0 = 19. There is no 2.3.0 — the changelog says so explicitly
("There is no version 2.3.0 due to a deployment mishap").

## C++ integration
- **api_style:** modern-C++
- **cpp_standard_required:** C++17. `nanobind_add_module()` applies `target_compile_features(... cxx_std_17)`
  to the user target in `cmake/nanobind-config.cmake`, and the rationale page names "key improvements
  in C++17 and Python 3.10" as the reason the project exists. Python floor is 3.10: the documented
  build system calls `find_package(Python 3.10 ...)`, and v3.0.1 added
  `requires-python = ">=3.10"` to the package metadata.
- **distribution:** lib — deliberately *not* header-only, and the docs say why: "pybind11 was designed as a
  header-only library... nanobind compiles a separate shared or static support library
  (*libnanobind*) and links it against the binding code to avoid redundant compilation."
  You get headers plus a compiled component; `nanobind_add_module()` automates it.
- **packaging:** pip (`pip install nanobind` — ships the C++ and CMake sources), conda-forge, git submodule,
  vcpkg (port at 3.1.0 as of 2026-12-26), Conan Center (recipe at 3.1.0 as of 2026-12-26). CMake is
  the only officially supported build system; Bazel and Meson have their own documentation pages.
- **footprint:** no absolute size is published. The claims are all comparative and vendor-reported
  (README + `docs/benchmark.rst`): "up to **~4x faster** compile time, **~5x smaller** binaries, and
  **~10x lower** runtime overheads compared to pybind11", and "3-12x binary size reduction, 1.6-4x
  compilation time reduction" versus Cython (vendor-reported, unverified). The per-instance wrapper
  overhead is given as 24 bytes vs pybind11's 56 (vendor-reported, unverified).
- **embed_score:** 0 — **not scoreable on this rubric, because the project refuses the use case.** The
  documentation's *Removed features* list contains "○ **Multi-intepreter, Embedding**: The ability to
  embed Python in an executable or run several independent Python interpreters in the same process is
  unsupported. Nanobind caters to bindings only", where "○" is defined two lines above as "This
  removal is a design choice. **Use pybind11 if you need this feature.**" There is no
  `nanobind/embed.h`, no `nb::scoped_interpreter`, no `nanobind::embed` CMake target, and no
  embedding page in the docs. Judged as an *extending* API — the job it is built for — the same
  surface would score high (single-line `m.def`, RAII object wrappers, automatic conversion); that is
  simply a different question from the one this table asks.
- **register_cpp_function:** `m.def("add", &add);` — one line. But `m` is the module object handed to
  `NB_MODULE(name, m)` by the *Python* interpreter when it imports the extension; the host does not
  create it. To hand C++ callables to script text at runtime the mechanism is injection into a
  namespace dict: `local["call_test"] = nb::cpp_function([&]() -> int { return 42; });`
  (`tests/test_eval.cpp`). Lambdas, free functions, member functions, keyword/default arguments and
  `nb::arg` annotations are all supported.
- **register_cpp_class:** `nb::class_<T>` with `.def(nb::init<...>())`, methods, properties, operators and
  enums. Overloads: yes — repeated `.def()` on one name "automatically creates a chain of function
  overloads that will be tried in sequence", with `nb::overload_cast<int>(&Pet::set)` (plus
  `nb::const_`) to disambiguate. Inheritance: **single only** (v3.1.0 lets a *Python* subclass combine
  one nanobind base with Python mixins; several nanobind bases stay unsupported) — `nb::class_<Dog, Pet>` works and
  virtual methods can be overridden from Python via `trampoline.h`, but *multiple inheritance was
  removed on purpose*: "this feature was a persistent source of complexity in pybind11 and it is one
  of the main casualties in creating nanobind". Custom holders (`std::shared_ptr`/`unique_ptr` as
  holder types), metaclasses, module-local bindings and classes with overloaded `operator new` are
  also removed.
- **exceptions_across_boundary:** yes, both directions. C++ exceptions escaping a bound function are
  translated (`std::runtime_error` → `RuntimeError`, `std::bad_alloc` → `MemoryError`,
  `std::out_of_range` → `IndexError`, and so on through a documented table); a Python error raised in
  code called from C++ becomes an `nb::python_error` carrying `.type()`, `.value()`, `.what()` and
  `.matches()`. One asymmetry: **type casters may not throw** — `from_python()` and `from_cpp()` must
  be `noexcept` and signal failure by return value, because a failed conversion is a normal event
  during overload dispatch.
- **engine_thread_safety:** **N engines in N threads: no, by design.** Independent interpreters in one
  process are the same removed feature as embedding, and the docs give the engineering reason:
  "Multi-interpreter support would require TLS lookups for nanobind data structures, which is
  undesirable." What nanobind does support is the opposite axis — one interpreter, many threads:
  free-threaded Python (3.13+) has been a target since v2.2.0 (2024-10-03), and the rationale page
  claims "better multi-core scaling using a localized locking scheme" than pybind11's central
  `internals` structure (vendor-reported, unverified). `docs/free_threaded.rst` is a dedicated
  chapter.

### Minimal sample
**The requested sample does not exist officially, and cannot: step one of it — "create engine" — is
the exact operation nanobind declines to provide.** Two official snippets bracket the gap.

1. What the project's own first example looks like (`docs/basics.rst`, *Creating your first
   extension*, https://nanobind.readthedocs.io/en/latest/basics.html). It is the `add(int, int)`
   function this comparison asks for — but wired the other way round: Python is the host, and the
   round trip is completed by typing at a Python prompt, not from C++.

```cpp
#include <nanobind/nanobind.h>

int add(int a, int b) { return a + b; }

NB_MODULE(my_ext, m) {
    m.def("add", &add);
}
```

```pycon
>>> import my_ext
>>> my_ext.add(1, 2)
3
```

2. The closest official code to the round trip, from the test suite —
   `tests/test_eval.cpp` (https://github.com/wjakob/nanobind/blob/master/tests/test_eval.cpp),
   verbatim. It registers a C++ callable into a namespace, runs script *text* that calls it, and
   reads the result back into C++ as an `int`. Note what encloses it: `NB_MODULE`. This code runs
   inside an extension module that a Python interpreter has already started.

```cpp
#include <nanobind/nanobind.h>
#include <nanobind/eval.h>

namespace nb = nanobind;

NB_MODULE(test_eval_ext, m) {
    auto global = nb::dict(nb::module_::import_("__main__").attr("__dict__"));

    m.def("test_eval_statements", [global]() {
        auto local = nb::dict();
        local["call_test"] = nb::cpp_function([&]() -> int { return 42; });

        // Regular string literal
        nb::exec("message = 'Hello World!'\n"
                 "x = call_test()",
                 global,
                 local);
        auto x = nb::cast<int>(local["x"]);
        return x == 42;
    });
}
```

`nanobind/eval.h` is real and undocumented-but-shipped: `nb::eval<>`, `nb::eval_expr` /
`eval_single_statement` / `eval_statements`, and `nb::exec`, with a header comment reading "Adapted by
Nico Schlömer from pybind11's eval.h". It has no counterpart to pybind11's `eval_file`, and it does
not appear in `docs/api_core.rst`. So the script-execution half of embedding exists in the API; the
interpreter-lifecycle half does not.

## Embedding support specifically — the headline result
**No. Not partially, not with caveats — as a documented design decision.** This is the single fact
this record exists to establish, and the sources are unambiguous:

- `docs/porting.rst`, §*Removed features*, lists "Multi-intepreter, Embedding" under the symbol
  defined as "○: This removal is a design choice. Use pybind11 if you need this feature."
- The word "embed" appears **nowhere** in `docs/changelog.rst` (2,589 lines, every release from
  0.0.1 in 2022 to 3.1.0-TBA) — it has never been added, requested-and-landed, or partially
  supported at any point in the project's life.
- The docs directory contains 33 `.rst` files and no `embedding.rst`; the header directory contains
  no `embed.h`. pybind11 has both.
- There is no `nanobind::embed` CMake target. `nanobind_add_module()` builds Python extension
  modules; that is the whole CMake surface.

What that means concretely for a C++ host:

- You cannot start, own, restart or shut down an interpreter through nanobind. `Py_Initialize()` is
  yours to call, and nanobind's internal state is not designed for a host that does so.
- You cannot run several isolated script environments — the TLS objection above is a statement about
  nanobind's internals, not a to-do item.
- `nb::eval`/`nb::exec` will run script text *if* an interpreter is already up, and
  `nb::cpp_function` will inject C++ callables into a namespace dict, so a determined embedder could
  drive CPython's C API by hand and use nanobind for the conversion layer only. That configuration
  is untested, undocumented and unsupported by the project, and it inherits every CPython embedding
  problem (see the cpython record) while giving up pybind11's `scoped_interpreter`,
  `PYBIND11_EMBEDDED_MODULE`, sub-interpreters and CMake link handling.

The practical consequence for this comparison: **for embedding Python in C++, nanobind is not a
candidate and its author says so.** pybind11 is the modern-C++ answer in this ecosystem; nanobind is
the faster answer to the *other* question (shipping a C++ library to Python users). Its speed and
size advantages, real as they are, are not available in the embedding direction at all.

## Language & runtime
The language is CPython's, unchanged — see the cpython record for paradigms, typing,
modern_features, syntax_familiarity_to_cpp, coroutines, memory_model, bytecode_vm, stdlib_richness
and web_network. Fields where nanobind specifically differs:

- **suspendable_execution:** nothing added. No host-driven suspension, no instruction budget, no step hook.
- **modules_plugins:** CPython's import system. Unlike pybind11 there is no host-declared builtin-module
  mechanism (`PYBIND11_EMBEDDED_MODULE` has no nanobind equivalent) — `NB_MODULE` defines a *loadable
  extension*, which requires an interpreter that imports it.
- **sandboxing:** **none, and the same "strictly worse" logic as pybind11 applies.** It is a real CPython
  underneath, so every point in the cpython record stands: no instruction limit, no memory cap, no
  syscall isolation, `os`/`subprocess`/`ctypes` reachable, and the CPython maintainers' own position
  that sandboxing inside the interpreter is not achievable. On top of that, bindings hand script code
  typed access to your C++ objects and raw pointers. The FAQ has since gained a section *What is
  nanobind's threat model?* that says it outright: "Code running in the process is assumed to be
  trusted... Python does not provide a security boundary between such code... nanobind makes no attempt
  to protect itself from deliberately adversarial Python or C++ code" (retrieved 2026-12-26). Two
  nanobind-specific notes for anyone tempted anyway: the removal of
  module-local bindings means every binding is process-global, so two components in one process
  cannot each expose their own private view of a type; and type casters must be `noexcept`, so a
  conversion cannot abort a hostile call by throwing. If scripts are untrusted, the boundary is a
  process, not a `nb::class_`.
- **debug_tooling:** CPython's on the script side; ordinary native debugging on the C++ side. The project
  ships a stub generator (`docs/typing.rst`) so bound extensions type-check under MyPy/PyRight, and a
  documented reference-leak-hunting workflow (`docs/refleaks.rst`).
- **diagnostics_quality:** good. Overload-resolution failures produce a `TypeError` listing the candidate
  signatures; `nb::python_error::what()` renders the Python traceback into a C++ exception message;
  `nb::eval` on bad source raises `nb::python_error` (the test suite's `test_eval_failure` asserts
  exactly that for the input `"nonsense code ..."`).
- **docs_quality:** strong — a tutorial track, a full API reference, a *Why another binding library?*
  rationale, a benchmark chapter, a porting guide that enumerates its own removals honestly, and PDF
  builds. The candour of the removed-features list is what makes this record short and certain.

## Fit
- **best_for:** shipping a C++ library *to* Python users — an extension module that must compile fast, load
  fast, stay small, and scale on free-threaded Python.
- **weak_for:** **embedding.** Also: binding legacy C++ that needs multiple inheritance, custom holders or
  metaclasses; and any host that wants several isolated script environments.
- **notable_users:** IREE, XLA/MLIR (LLVM), Apple MLX, JAX, FEniCS/DOLFINx and PennyLane/Catalyst, each
  with a primary-source link in the README (LLVM Discourse, GitHub PRs and commits, release notes).
  Every one of them is an *extension-module* user; none is evidence of embedding, which the library
  does not support.

## Delta since 2023-01
In January 2023 nanobind was at v0.1.0 — a three-week-old 0.x experiment. The whole project as it
exists today falls inside this window.
- **v1.0.0 (2023-03-28)** — first stable release.
- **v1.6.0 – v1.9.2 (Oct 2023 – Feb 2024)** — the `ndarray` interface (DLPack / buffer protocol,
  zero-copy exchange with NumPy, PyTorch, TensorFlow, JAX) matures.
- **v2.0.0 (2024-05-23)** — "entirely dedicated to *types*": an automatic stub generator wired into
  CMake, better default annotations, and `docs/typing.rst`. This is what made nanobind extensions
  legible to MyPy, PyRight and IDE autocompletion.
- **v2.2.0 (2024-10-03)** — free-threaded Python (PEP 703 builds) becomes a supported target.
- **v2.4.0 – v2.15.0 (Dec 2024 – Aug 2026)** — steady increments: Eigen sparse-map casters, chrono
  casters, `nb::foreign` cross-framework type sharing, stable-ABI performance work.
- **v3.0.0 (2026-08-22)** — the major release, and it is about *distribution*, not features:
  **split mode**. A nanobind extension can now be split into a frontend (your code, targeting the
  Python 3.10 stable ABI, one wheel per platform for all Python versions) and a tiny backend shipped
  from PyPI as `nanobind-backend` per Python version and platform — sidestepping the stable ABI's
  performance cost and its 3.12 floor. Released alongside a parallel `backend-v1.0.0` tag. Also in
  3.0.0: interned string keys (attribute lookup 30ns → 9ns on the author's machine,
  vendor-reported), fewer refcount operations, `nb::make_iterator` no longer throwing a C++ exception
  per loop end (5167ns → 125ns for a 4-element loop, vendor-reported), and
  `nb::tuple_builder`/`nb::list_builder`.
- **v3.0.1 (2026-08-27/28)** — bug fixes; declares `requires-python = ">=3.10"`.
- **v3.1.0 (2026-09-18)** — Python subclasses may combine one nanobind base with Python mixins, new
  low-level `keep_alive` and instance functions, casters that accept `std::flat_map`-like containers.
  Nothing on embedding: the porting guide's "Multi-intepreter, Embedding ... unsupported" entry is
  unchanged on 2026-12-26 and the changelog still never mentions the word. `master` has been quiet
  since 2026-11-01.
- Licence: BSD-3-Clause throughout, no change. Governance: still author-led (Wenzel Jakob). No fork.
- **The embedding stance has not moved once in the entire window** — it is stated as a design choice
  in the porting guide today, and the changelog shows no release ever touching it.

## Sources
- https://github.com/wjakob/nanobind — retrieved 2026-09-08 — supports: stars (3,705), open issues (12), open PRs (20), licence badge, description
- https://github.com/wjakob/nanobind/commits.atom — retrieved 2026-09-08 — supports: last_commit (2026-09-06T12:13:04Z)
- https://github.com/wjakob/nanobind/releases.atom — retrieved 2026-09-08 — supports: latest_release v3.0.1 (2026-08-27), v3.0.0 and the `backend-v1.0.0` parallel tag
- https://raw.githubusercontent.com/wjakob/nanobind/master/docs/porting.rst — retrieved 2026-09-08 — supports: **the embedding verdict** (§Removed features, "Multi-intepreter, Embedding"), multiple-inheritance removal, holders/metaclasses/module-local removals, the "○ = design choice, use pybind11" legend
- https://raw.githubusercontent.com/wjakob/nanobind/master/docs/changelog.rst — retrieved 2026-09-08 — supports: releases_last_24mo, first_release, the whole Delta section, the absence of any "embed" mention in 2,589 lines, the missing 2.3.0
- https://raw.githubusercontent.com/wjakob/nanobind/master/README.md — retrieved 2026-09-08 — supports: pitch, vendor-reported 4x/5x/10x claims, testimonials and their source links, BSD licence
- https://raw.githubusercontent.com/wjakob/nanobind/master/docs/why.rst — retrieved 2026-09-08 — supports: philosophy vs pybind11, libnanobind support library (distribution), compact objects 24 vs 56 bytes, stable ABI, free-threading scaling claim, C++17/Python 3.10 rationale
- https://raw.githubusercontent.com/wjakob/nanobind/master/docs/basics.rst — retrieved 2026-09-08 — supports: the official `add(int,int)` extension example
- https://raw.githubusercontent.com/wjakob/nanobind/master/docs/building.rst and docs/installing.rst — retrieved 2026-09-08 — supports: packaging (pip/conda/submodule), CMake-only support, `find_package(Python 3.10 ...)`
- https://raw.githubusercontent.com/wjakob/nanobind/master/cmake/nanobind-config.cmake — retrieved 2026-09-08 — supports: cpp_standard_required (`target_compile_features(... cxx_std_17)`)
- https://raw.githubusercontent.com/wjakob/nanobind/master/include/nanobind/eval.h — retrieved 2026-09-08 — supports: `nb::eval`/`nb::exec` exist, adapted from pybind11, no `eval_file`
- https://raw.githubusercontent.com/wjakob/nanobind/master/tests/test_eval.cpp — retrieved 2026-09-08 — supports: the minimal sample, `nb::cpp_function` injection, reading a result back with `nb::cast<int>`
- https://raw.githubusercontent.com/wjakob/nanobind/master/docs/classes.rst — retrieved 2026-09-08 — supports: register_cpp_class, overload chains, `nb::overload_cast`, single inheritance, trampolines
- https://raw.githubusercontent.com/wjakob/nanobind/master/docs/exceptions.rst — retrieved 2026-09-08 — supports: exceptions_across_boundary, the translation table, `nb::python_error`
- https://github.com/wjakob/nanobind/tree/master/docs and .../include/nanobind — retrieved 2026-09-08 — supports: no `embedding.rst`, no `embed.h`, presence of `eval.h`
- https://raw.githubusercontent.com/microsoft/vcpkg/master/ports/nanobind/vcpkg.json — retrieved 2026-09-08 — supports: packaging (vcpkg at 3.0.0), licence BSD-3-Clause
- https://raw.githubusercontent.com/conan-io/conan-center-index/master/recipes/nanobind/config.yml — retrieved 2026-09-08 — supports: packaging (Conan Center at 2.13.0)
- https://pypi.org/pypi/nanobind/json — retrieved 2026-12-26 — supports: latest_release 3.1.0 (2026-09-18), releases_last_24mo
- https://raw.githubusercontent.com/wjakob/nanobind/master/docs/changelog.rst, .../docs/porting.rst and .../docs/faq.rst — retrieved 2026-12-26 — supports: 3.1.0 contents, the unchanged embedding verdict, the threat-model section
- harvest of https://github.com/wjakob/nanobind — retrieved 2026-12-26 — supports: stars, last_commit
- vcpkg.json and Conan config.yml (URLs as above) — retrieved 2026-12-26 — supports: vcpkg 3.1.0, Conan 3.1.0

## Unverified
- **footprint in absolute terms** — nanobind publishes only ratios against pybind11 and Cython, never
  a byte count for a reference binding. Every size figure in this record is vendor-reported and

- **Whether the "drive CPython by hand, use nanobind for conversions only" configuration actually
  works** — no official statement either way, and no test or example exercises it. I found no
  primary source describing a shipping product that embeds Python through nanobind. This is the one
  Unverified item with real decision weight, but it points the same direction as everything else:
  even if it works, it is unsupported, so a team choosing it is maintaining a private fork of an
  unstated contract.
- **fork count** — not extractable from the repo HTML in this session; stars and issue counts were.
- **`releases_last_24mo` boundary precision** — counted from changelog headings, which give dates to
  the day but occasionally disagree with the GitHub release timestamp by one day (see the v3.0.1
  caveat). The count is exact for the window either way; no release sits within a day of the
  2024-09-08 boundary (nearest are 2.2.0 on 2024-10-03 inside and 2.1.0 on 2024-08-11 outside).
