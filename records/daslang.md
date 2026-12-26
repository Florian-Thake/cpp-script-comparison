# daslang

**Status:** maintained (computed as of 2026-12-26) · **Embed score:** 5 · [Overview](../README.md) · [Method](../METHOD.md)

- **id:** daslang
- **kind:** language
- **homepage:** https://daslang.io/
- **repo:** https://github.com/GaijinEntertainment/daScript
- **license:** BSD-3-Clause
- **first_release:** 2018 (LICENSE copyright reads "2018-2026, Gaijin Games Kft."; docs © 2018-2026)
- **latest_release:** 0.6.5 (2026-10-31)
- **last_commit:** 2026-12-26
- **releases_last_24mo:** final versions tagged: v0.5.9.x, v0.6.0, v0.6.4, v0.6.5 (exact dates of the older ones not checked), plus many release candidates; 0.6.6 - RC1 (2026-11-15) is the newest candidate
- **status:** maintained
- **community:** 1,231 stars, 132 forks (github.com/GaijinEntertainment/daScript, observed 2026-12-26; 41 open issues observed 2026-09-06).
  Vendor-run channels: daslang.io, a blog (borisbat.github.io/dascf-blog), an online playground
  (gaijinentertainment.github.io/try-dascript), a VSCode extension on the Marketplace, and a
  built-in package manager with a package index (`daspkg`).

## C++ integration
- **api_style:** modern-C++ (template/macro-based binding layer over a C++ VM; low-level call marshalling)
- **cpp_standard_required:** C++17 — `CMakeLists.txt` lines 18–19 set `CMAKE_CXX_STANDARD 17` as required (re-checked on `master` 2026-12-26); GETTING_STARTED.md only says "a C++ compiler (MSVC, clang, or gcc)"
- **distribution:** lib
- **packaging:** CMake — `find_package(DAS)` provides the `libDaScript` and `libDaScriptDyn` targets;
  also a first-party package manager (`daspkg`) for daslang packages and C++ native modules.
  No vcpkg/conan port (404 for `daslang` and `dascript` in both, 2026-12-26). Since 0.6.5 the SDK is also
  offered through scoop, Homebrew, pip (`daslang` 0.6.5 on PyPI), .deb and .rpm.
- **footprint:** not published — see Unverified
- **embed_score:** **5** — the binding *direction* is excellent (one `addExtern<DAS_BIND_FUN(f)>` line per
  function, type-safe via templates), but calling *into* script caps it: you build a `vec4f args[]`
  array by hand with `cast<int32_t>::from(...)`, call `ctx.evalWithCatch`, and convert the result back
  with `cast<int32_t>::to(...)` — plus a manual `verifyCall<int32_t,int32_t,int32_t>()` signature check,
  because nothing enforces the signature for you.
- **register_cpp_function:** `addExtern<DAS_BIND_FUN(name)>(*this, lib, "name", SideEffects::none, "name")`
  inside a `Module` subclass. Side effects are declared explicitly at registration
  (`none` / `modifyArgument` / `modifyExternal`), which the optimiser uses.
  Reference parameters work directly (`void double_it(int32_t & value)` mutates the script's variable).
  A `Context *` first parameter is injected if the C++ function declares one.
  *(Added 2026-10-09, from the source at `468ab9d`.)* **No lambda or `std::function` path:**
  `DAS_BIND_FUN(a)` expands to `decltype(&a), a` (`include/daScript/simulate/simulate.h`), and
  `addExtern<FuncT, FuncT fn>` takes the function as a non-type template argument
  (`include/daScript/ast/ast_interop.h`) — a named function, never a closure. `TLambda<>` in the C++
  API is for *receiving* a daslang lambda, not for registering a C++ one. **Lifecycle:** the
  `Program` is a smart pointer and the `Context` a stack object, but the process-wide module
  registry needs `Module::Initialize()` / `Module::Shutdown()` by hand, plus `NEED_ALL_DEFAULT_MODULES`
  (`tutorials/integration/cpp/01_hello_world.cpp`). **API stability (added 2026-12-26):** the C++
  interface moves between minor versions — 0.6.6 (release candidate) changes the arguments of
  `compileDaScript`, moves 30 headers out of `include/` and raises `DAS_ABI_VERSION` several times
  (to 17), and a shared module with a different ABI stamp is refused; an embedder rebuilds host and
  modules with every update.
- **register_cpp_class:** yes — "handled types". Docs carry a dedicated chapter (*Exposing C++ handled types*,
  `reference/embedding/handles.html`) plus tutorial 8.4.4 *Binding Types*. daslang struct layout is
  declared to be identical to C++ (minus bitfields), so a C++ struct can be returned by value into a
  matching C++ struct: `struct Vec2 { float x; float y; }; ctx.evalWithCatch(fnMakeVec2, args, &v);`
  *(Corrected 2026-10-09.)* **Overloads: yes** — several C++ functions can be registered under one
  daslang name and daslang's own overload resolution picks by signature: the built-in math module
  registers `float3x3` from both `float3x3_from_float44` and `float3x3_from_float34`, and the
  builtins register `fmt` ten times (`src/builtin/`). Each C++ overload must be a separately named
  function (see `DAS_BIND_FUN`). Const / non-const method pairs are tutorial 08's subject. C++
  inheritance mapping is still not verified.
- **exceptions_across_boundary:** script-side failures are caught, not thrown — `ctx.evalWithCatch(...)` is the
  documented call form, and a script `panic("...")` is surfaced through it rather than as a C++ exception.
  The language has `try`/`recover` and `panic` in-language.
- **engine_thread_safety:** not verified — see Unverified. (`Context` is a per-instance object constructed from
  `program->getContextStackSize()`, which is consistent with one context per thread, but no docs statement
  was located.)

### Minimal sample
Assembled from the official tutorials — **8.4.1 C++ Integration: Hello World**, **8.4.2 Calling
Functions**, and **8.4.3 Binding Functions**. Each fragment is quoted verbatim from those pages;
the assembly into one file is mine, because the docs present them as separate numbered snippets.

daslang script:
```
options gen2

[export]
def add(a : int; b : int) : int {
    return a + b
}
```

C++ host — create engine, compile, call, read result (tutorials 8.4.1 + 8.4.2):
```cpp
#include "daScript/daScript.h"

using namespace das;

int main(int, char * []) {
    NEED_ALL_DEFAULT_MODULES;
    Module::Initialize();

    TextPrinter tout;
    ModuleGroup dummyLibGroup;
    auto fAccess = make_smart<FsFileAccess>();

    auto program = compileDaScript(getDasRoot() + SCRIPT_NAME,
                                   fAccess, tout, dummyLibGroup);
    if (program->failed()) {
        for (auto & err : program->errors) {
            tout << reportError(err.at, err.what, err.extra,
                                err.fixme, err.cerr);
        }
        return -1;
    }

    Context ctx(program->getContextStackSize());
    if (!program->simulate(ctx, tout)) {
        // handle errors ...
    }

    auto fnAdd = ctx.findFunction("add");
    if (!verifyCall<int32_t, int32_t, int32_t>(fnAdd->debugInfo, dummyLibGroup)) {
        tout << "'add' has wrong signature\n";
        return -1;
    }

    vec4f args[2];
    args[0] = cast<int32_t>::from(17);   // int
    args[1] = cast<int32_t>::from(25);   // int

    vec4f ret = ctx.evalWithCatch(fnAdd, args);
    int32_t result = cast<int32_t>::to(ret);
    tout << result << "\n";
}
```

Registering a C++ function so the script can call it (tutorial 8.4.3, verbatim):
```cpp
class Module_Tutorial03 : public Module {
public:
    Module_Tutorial03() : Module("tutorial_03_cpp") {
        ModuleLibrary lib(this);
        lib.addBuiltInModule();
        // ... register functions and constants here ...
    }
};

REGISTER_MODULE(Module_Tutorial03);

// ---

float xmadd(float a, float b, float c, float d) {
    return a * b + c * d;
}

addExtern<DAS_BIND_FUN(xmadd)>(*this, lib, "xmadd",
    SideEffects::none, "xmadd");
```
Sources: https://daslang.io/doc/reference/tutorials/integration_cpp_01_hello_world.html ·
https://daslang.io/doc/reference/tutorials/integration_cpp_02_calling_functions.html ·
https://daslang.io/doc/reference/tutorials/integration_cpp_03_binding_functions.html
— all retrieved 2026-09-06.

## Language & runtime
- **paradigms:** imperative, procedural, OOP (structs with methods, classes with inheritance and
  visibility, stack-allocated classes), functional (lambdas, blocks, generators, comprehensions),
  data-oriented/ECS-first; compile-time macro system that can reshape syntax
- **typing:** static, strongly typed, with type inference (`auto`), generics, distinct types, variants,
  tuples, bitfields. **No implicit conversions at all — not even int→float.**
- **modern_features:** lambdas with capture, closures, generators/iterators (`yield`), pattern matching
  (`match` over enums, variants, structs, tuples, static and dynamic arrays, with guards), string
  interpolation, null-coalescing and `?.`, operator overloading (including `.` and accessors),
  smart pointers, `is`/`as`/`?as`, typedefs and generic type aliases, comprehensions, `finally`,
  compile-time macros/AST macros
- **syntax_familiarity_to_cpp:** medium — Gen2 syntax is brace-and-semicolon-optional with `def fn(a : int; b : int) : int`,
  closer to Swift/Python-with-types than to C++, but the type system, pointers, references, `const`
  widening and struct layout are deliberately C++-shaped
- **coroutines:** in-language — generators via `yield`; `Lambda` and `Block` types. *(Added 2026-10-09.)*
  The host consumes a generator step by step: `evalWithCatch` with a `Sequence` out-parameter, then
  `builtin_iterator_iterate` per value and `builtin_iterator_close` to finish early (tutorial 17,
  *Coroutines*).
- **suspendable_execution:** *(Corrected 2026-10-09.)* **script-initiated only** — a generator yields and the
  host resumes it value by value (tutorial 17). No host-side preemption — no instruction budget, time
  limit or interrupt callback — is documented in the embedding guide, the sandbox tutorial or
  `CodeOfPolicies`. (The hybrid AOT/interpreter mode swaps implementations per function via semantic
  hashing so a hotfix can ship without a full rebuild; that is hot-reload, not suspension.)
- **memory_model:** GC with an escape hatch — docs state "manual `delete` to reduce GC pressure"; the
  canonical list records it as "None (region-based + manual MM?)", which conflicts with the current
  README (see *Delta*). Treat as: region/arena allocation per context plus optional manual `delete`.
- **bytecode_vm:** **no** — a tree-based interpreter, deliberately. From the design philosophy:
  "A prototype interpreter - tree-based rather than bytecode-based - was already outperforming
  LuaJIT's interpreter by a wide margin, simply because it did not marshal data."
  (vendor-reported, unverified)
- **stdlib_richness:** substantial — `daslib/` in-tree standard library, plus optional modules; JSON,
  string builder with format specifiers, containers (array, table, tuple, variant), math
- **modules_plugins:** `require` with file-path, optional and shared requires; native (C++) modules;
  builtin modules; **`daspkg` package manager with an index**, handling pure-daslang and C++ native
  module packages
- **web_network:** *(Settled 2026-12-26.)* HTTP and WebSocket client and server through the in-tree `dasHV`
  module; the 0.6.5 changelog lists bounded request queues, checked HTTPS redirects and stricter TLS
  verification for it, and an optional OpenSSL-backed `dasCrypto` module, off by default. (A wasm
  build target exists too: `wasm_build.yml` CI job, `dastest_wasm/`, and a browser playground.)
- **sandboxing:** *(Corrected 2026-10-09 — the 2026-09-06 run missed this; the tutorial dates from
  2026-02-16.)* **partial, and documented.** The embedding guide has a *Sandboxing* section
  ("`CodeOfPolicies` controls what scripts are allowed to do": `no_unsafe`, `no_global_variables`,
  `no_global_heap`, `no_init`, `threadlock_context`; `FsFileAccess` can be locked against filesystem
  reads), and C++ tutorial 16, *Sandbox*, calls restriction "essential when running untrusted code
  (user mods, plugin…)" and shows **memory caps** — `max_heap_allocated`,
  `max_string_heap_allocated`, `stack` — plus a `FileAccess` subclass or a `.das_project` policy file
  that limits which modules a script may `require`. *(Added 2026-12-26.)* New opt-in guards against
  runaway recursion, which used to run into the native stack and kill the process:
  `max_fast_call_depth` (0.6.5), `max_framed_call_depth` and `jit_max_stack_size` (0.6.6, release
  candidate) turn it into a panic the script or host can recover from; all are 0 = unchecked by
  default. Missing: any instruction budget, time limit or
  interrupt (none in `code_of_policies.h` on 2026-12-26), so a script that loops forever is the host's problem. The compile-time safety model
  ("99% safe, not 100% … `unsafe` blocks exist for the remaining 1%") is a separate thing aimed at
  bugs; with `no_unsafe` it becomes part of the sandbox.
- **debug_tooling:** VSCode extension with language server, linting, debugging and snippets;
  a `debugapi/` module in-tree; `dastest` test runner; `options log` prints the full compiler output;
  an MCP server and an LSP server for AI assistants (`utils/mcp/`, `utils/lsp/`)
- **diagnostics_quality:** the host API surfaces structured errors — `program->errors` is a collection with
  `err.at` (location), `err.what`, `err.extra`, `err.fixme` (a suggested fix) and `err.cerr` (error code),
  rendered by `reportError(...)`. A dedicated `fixme` field is unusual and suggests deliberate
  investment. No rendered example message was located — see Unverified.
- **docs_quality:** **very high.** A Sphinx reference manual at daslang.io/doc/ running to at least 8 top-level
  parts, with a full *Embedding and Integration* part (Quick Start, C++ API Reference, modules,
  handled types, AOT) and 13+ numbered *C++ Integration* tutorials. Also `GETTING_STARTED.md`,
  `ARCHITECTURE_COMMON.md`, a design-philosophy chapter, and a self-contained language reference
  packaged as an AI-assistant skill with "every example verified against the compiler".

## Fit
- **best_for:** A C++ engine where script↔host calls happen thousands of times per frame and marshalling
  cost is the actual bottleneck — daslang's whole reason to exist is deleting that cost, and it is
  the only entrant here with a console-viable AOT path.
- **weak_for:** Untrusted scripts that may never return (memory and stack can be capped, but there is no
  instruction or time budget — corrected 2026-10-09), or a small dependency: this is a
  full toolchain (compiler, interpreter, AOT-to-C++, optional LLVM 16.0.6 JIT, package manager),
  not a library you drop into a build.
- **notable_users:** Gaijin Entertainment — the README states daslang "was created at Gaijin Entertainment
  to solve a real problem" in "their ECS game engine", and the design philosophy adds that Gaijin
  "had Lua (via LuaJIT) and their own fork of Squirrel integrated into a large C++ game engine" and
  that "daslang shipped its first production integration shortly after". No specific shipped title is
  named in the docs — see Unverified. Third-party: the docs cite edenspark.io ("currently in early
  beta") as a platform serving standalone users.

## Delta since 2023-01
1. **Renamed.** daScript → **daslang**. The docs devote a section to it: *"The original name
   'daScript' caused people to assume it was a scripting language in the traditional sense -
   interpreted, dynamically typed, slow. It is none of those things. The rename to daslang signals
   that this is a full programming language: statically typed, AOT-compiled, with JIT and standalone
   binary support."* The GitHub repo path is still `/daScript`; the binary is now `daslang`. **A
   2023-era comparison filed this under "daScript" and would now be citing a name the project has
   disowned.**
2. **Re-positioned out of the scripting category.** The docs now argue daslang is not a scripting
   language at all, and carry an explicit *Competitive Landscape* section naming Lua/LuaJIT
   ("interop overhead kills performance in ECS-heavy architectures"), C#/Mono/IL2CPP, and Zig/Odin.
3. **Gen2 syntax.** `options gen2` selects "the current syntax generation; all documentation and new
   code use it" — i.e. the syntax a 2023 reader saw is now the legacy generation. The docs list
   *"AI-Driven Syntax Evolution"* as a design-philosophy section.
4. **Three execution tiers matured**: tree-interpreter → AOT-to-C++ (required for consoles) → LLVM
   JIT, plus a hybrid mode using semantic hashing so unchanged functions stay AOT and changed ones
   fall back to the interpreter — ship a hotfix without a full rebuild.
5. **Tooling built out**: `daspkg` package manager with a package index; MCP and LSP servers;
   an in-repo Claude-skill language reference; a tree-sitter grammar (`tree-sitter-daslang/`);
   a browser playground and a wasm CI target.
6. **0.6.5 (2026-10-31) and 0.6.6-RC1 (2026-11-15)**: `match` as an expression with
   `pattern => body` arms and compile-time coverage checks, `Option` and `Result` as variants, a
   standalone `-exe` without the shared runtime, `daslang -lib` libraries with a generated C header,
   a module cache, and in 0.6.6 a second JIT of its own for x86-64 (dasAsm) beside LLVM. A large part
   of both changelogs is not about the language but about `dasLLAMA`, LLM inference written in
   daslang, and its GPU back ends.
7. **Release cadence**: version 0.6.x with RC tags; ≥9 tagged builds observed between 2026-06 and
   2026-09. The canonical community list still describes it with the pre-rename name, the old URL
   (dascript.org) and a GC guess of "None (region-based + manual MM?)" that the current README
   contradicts — evidence that third-party indexes have not kept up.

## Sources
- https://github.com/GaijinEntertainment/daScript — retrieved 2026-09-06 — supports: repo, stars (1,163), open issues (41), description
- https://raw.githubusercontent.com/GaijinEntertainment/daScript/master/README.md — 2026-09-06 — supports: rename, origins, core principles, three execution tiers, AOT/JIT usage, `find_package(DAS)`, daspkg, LLVM 16.0.6
- https://raw.githubusercontent.com/GaijinEntertainment/daScript/master/LICENSE — 2026-09-06 — supports: BSD-3-Clause, copyright 2018-2026 Gaijin Games Kft. (first_release year)
- https://raw.githubusercontent.com/GaijinEntertainment/daScript/master/GETTING_STARTED.md — 2026-09-06 — supports: build steps, `options gen2`, `[export]`, VSCode/MCP/LSP tooling, prerequisites
- https://daslang.io/doc/reference/design_philosophy.html — 2026-09-06 — supports: Origins (Lua/LuaJIT + Squirrel at Gaijin), Audience, tree-based interpreter claim, "99% safe", The Rename, Competitive Landscape
- https://daslang.io/doc/reference/tutorials/integration_cpp_01_hello_world.html — 2026-09-06 — supports: host program, compileDaScript, Context, findFunction, verifyCall
- https://daslang.io/doc/reference/tutorials/integration_cpp_02_calling_functions.html — 2026-09-06 — supports: vec4f arg marshalling, cast<>::from/to, evalWithCatch, struct-by-value return
- https://daslang.io/doc/reference/tutorials/integration_cpp_03_binding_functions.html — 2026-09-06 — supports: Module subclass, REGISTER_MODULE, addExtern/DAS_BIND_FUN, SideEffects, reference params, Context* injection
- https://daslang.io/doc/reference/embedding.html and .../embedding/quickstart.html, .../embedding/handles.html, .../embedding/modules.html, .../embedding/aot.html — 2026-09-06 — supports: existence and structure of the embedding documentation
- https://github.com/GaijinEntertainment/daScript/releases.atom, /commits/master.atom — 2026-09-06 — supports: last_commit, latest_release, release cadence
- https://github.com/dbohdan/embedded-scripting-languages — 2026-09-06 — supports: the stale third-party listing (old name, old URL, GC guess)

- https://github.com/GaijinEntertainment/daScript — shallow clone of `master` at `468ab9d`, retrieved 2026-10-09 — supports: `DAS_BIND_FUN` / `addExtern` template form, `Module::Initialize/Shutdown`, overload registrations in `src/builtin/`, `CodeOfPolicies` fields (`include/daScript/simulate/code_of_policies.h`), tutorials 01, 07, 08, 16, 17
- https://daslang.io/doc/reference/embedding/advanced.html — retrieved 2026-10-09 — supports: the *Sandboxing* section
- https://daslang.io/doc/reference/tutorials/integration_cpp_16_sandbox.html — retrieved 2026-10-09 — supports: memory caps, `no_unsafe`, module restriction, the "untrusted code" sentence
- https://daslang.io/doc/reference/tutorials/integration_cpp_17_coroutines.html — retrieved 2026-10-09 — supports: generators consumed step by step from C++
- https://github.com/GaijinEntertainment/daScript/commits/master/tutorials/integration/cpp/16_sandbox.cpp.atom — retrieved 2026-10-09 — supports: the sandbox tutorial's first commit, 2026-02-16
- https://github.com/GaijinEntertainment/daScript/releases/tag/v0.6.5 and .../v0.6.6-RC1 — retrieved 2026-12-26 — supports: latest_release, dates, package channels
- https://raw.githubusercontent.com/GaijinEntertainment/daScript/master/CHANGELIST.md — retrieved 2026-12-26 — supports: the 0.6.5 and 0.6.6 changes, recursion guards, ABI versions, `compileDaScript` change, dasHV/dasCrypto
- shallow clone of `master` at `a1dcfbc` (2026-12-25) — retrieved 2026-12-26 — supports: `include/daScript/simulate/code_of_policies.h` (no instruction or time limit), the embedding tutorials
- https://raw.githubusercontent.com/GaijinEntertainment/daScript/master/CMakeLists.txt — retrieved 2026-12-26 — supports: C++17
- https://pypi.org/pypi/daslang/json, vcpkg and Conan 404s — retrieved 2026-12-26 — supports: packaging

## Unverified
- `cpp_standard_required` — settled: C++17, see the field.
- `footprint` — no published binary or source size figure found in README, docs or release notes.
- `releases_last_24mo` — the GitHub releases Atom feed returns only 10 entries and they all fall in
  2026-06..2026-09, so the true 24-month count is higher but was not enumerated. Also: the feed's
  `<updated>` timestamps put "0.6.4 - RC2" (2026-08-19) *after* "0.6.4" (2026-08-18), which is an
  artifact of entry edits, not publication order.
- `engine_thread_safety` — no docs statement located on running N contexts in N threads, or on
  sharing a compiled `Program` across contexts.
- `register_cpp_class` inheritance — C++ inheritance mapping still not confirmed. (Overloads were
  confirmed 2026-10-09; see `register_cpp_class`.)
- `web_network` — settled 2026-12-26 (`dasHV`), see the field. (`suspendable_execution` was settled
  2026-10-09: script-initiated generators only.)
- `diagnostics_quality` — the error struct fields are confirmed from the host API, but I could not
  find a rendered example error message in the docs to quote.
- `notable_users` — no specific shipped Gaijin title (e.g. War Thunder, Enlisted) is named in any
  primary source I read. My prior belief that it ships in War Thunder is **unconfirmed** and is not
  stated in the body above.
- The canonical community list records the GC model as "None (region-based + manual MM?)" while the
  current README describes GC pressure and manual `delete`. **This is a direct conflict**; I have
  reported both rather than picking one, and did not find a docs chapter settling it.
