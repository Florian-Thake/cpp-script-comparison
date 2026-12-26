# Jinx

**Status:** sporadic (computed as of 2026-12-26) · **Embed score:** 7 · [Overview](../README.md) · [Method](../METHOD.md)

- **id:** jinx
- **kind:** language
- **homepage:** https://jamesboer.github.io/Jinx/
- **repo:** https://github.com/JamesBoer/Jinx
- **license:** MIT
- **first_release:** 2019 (tag `v1.0.0`, 2019-01-01; first commit 2016-07-08)
- **latest_release:** v1.3.11 (tag dated 2026-08-09) — **tag only; the project has never published a GitHub Release object (0 releases), and the changelog was not updated for it (see Delta)**
- **last_commit:** 2026-09-02 (`development`) / 2026-08-09 (`master`)
- **releases_last_24mo:** 1 tag (v1.3.11), 0 GitHub Releases
- **status:** maintained — **re-measured 2026-10-06 under the revised rule: `sporadic`** — last commit 2026-09-02 on `development`, active in 1 of the last 4 quarters (Q3 2026: 6 commits), v1.3.11 is a bare tag with no notes; `dormant` from 2027-03-02 without a new commit (`status-2026-10-06.md`); unchanged on 2026-12-26
- **community:** 331 stars · 13 forks (observed 2026-12-26) · 21 watchers · **0 open issues** (23 issues ever filed, all closed) — observed 2026-09-06. Single author: `git shortlog -sn` over the whole history returns exactly two identities, "James Boer" (303) and "JamesBoer" (264) — 567 commits, **zero outside contributors**. No Discussions, no Discord, no forum, no mailing list. This is a one-person project with a small but non-zero audience, not a community.

## C++ integration
- **api_style:** modern-C++
- **cpp_standard_required:** C++17 (`CMAKE_CXX_STANDARD 17` + `CXX_STANDARD_REQUIRED ON` in CMakeLists.txt; README: "Jinx requires a C++ 17 compliant compiler"). Note the build now demands **CMake ≥ 3.31**, raised in the 2026 revival — a very recent minimum that will exclude most distro-packaged CMake.
- **distribution:** both — a traditional library (copy `Source/`, or point CMake at the repo root) or a single amalgamated header `Include/Jinx.hpp` compiled with `USE_HEADER_ONLY_LIB`.
- **packaging:** CMake (`add_subdirectory`-aware — it checks `PARENT_DIRECTORY` and skips tests/utilities when used as a subproject) · single-file header · stand-alone build scripts for several IDEs in `Bin/`. **Not in vcpkg** (no `versions/j-/jinx.json` — 404) and **not in conan-center** (no `recipes/jinx` — 404). Adding it means vendoring the repo or the header.
- **footprint:** amalgamated header `Include/Jinx.hpp` = 357,235 bytes / 13,686 lines (measured 2026-09-06). No compiled binary size is published. `GetMemoryStats()` exposes runtime allocation figures.
- **embed_score:** 7 — genuinely modern C++ (everything is a `shared_ptr` typedef, callbacks are `std::function` so lambdas register inline, values are a copy-constructible `Variant` with implicit conversions, user context is `std::any`, no manual lifetime anywhere), and registering a free function really is one line; what caps it below 9 is that **there is no class registration at all** — the only way to expose a C++ object is the opaque `UserObjectPtr` (`std::shared_ptr<IUserObject>`, no methods, no members, no overloads, no inheritance) or a `std::any` user-context pointer that each callback casts back by hand.
- **register_cpp_function:** One call. `library->RegisterFunction(Visibility::Public, "convert {} value", ConvertValue);` — and the "name" *is* the call syntax: a natural-language phrase where `{}` marks a parameter and `{integer}` additionally casts it. Callbacks are `Variant(ScriptPtr, Parameters)` where `Parameters` is a `std::vector<Variant>`; C++ lambdas work directly. Arity is guaranteed by the parser: "The number of parameters is guaranteed by the Jinx parser, so you don't have to worry about checking to see if parameters exist before using them." Also `RegisterProperty(Visibility, Access, name, value)` for exposed values. Functions/properties are grouped into named **libraries** that act as namespaces with `Public`/`Private` visibility, imported script-side with `import <lib>`.
- **register_cpp_class:** **None.** `ValueType` has a `UserObject` member backed by `using UserObjectPtr = std::shared_ptr<IUserObject>` where `IUserObject` declares nothing but a virtual destructor — scripts can hold and pass such an object but cannot call a method on it or read a field. The documented pattern for "calling a C++ member function from script" is to attach the object as script user context (`std::any`) and register a free function that does `std::any_cast<SomeObject*>(script->GetUserContext())->MemberFunction()`. No overload resolution, no inheritance mapping, no automatic binding. The tutorial explicitly warns: "care must be taken not to let any such script exceed the lifetime of the object holding it, as otherwise you will get a dangling pointer."
- **exceptions_across_boundary:** **No exceptions at all, by design.** "The Jinx library does not use C++ exceptions. This reflects the reality that many game developers and development platforms do not use or support exceptions, and Jinx was specifically designed with this particular audience in mind." Errors surface as a `false` return from `Execute()`/`Compile()` plus a message through the `LogFn` callback. A C++ exception thrown *inside* a registered callback is undocumented and unhandled.
- **engine_thread_safety:** Multiple independent `IRuntime` objects are supported ("If you wish to keep specific types of scripts completely isolated from each other, then you may wish to create multiple runtime objects"), and the split is documented precisely: "all library and runtime member functions are thread-safe, allowing both scripts and external code to safely access shared data and functions from independent threads. However, script member functions are **not** thread-safe, so you must take care to only access each individual script from a single thread or protect the script from simultaneous access from multiple threads with your own code." So: share a runtime across threads, pin each script to one thread.

### Minimal sample

Assembled from two official sources — the shape and every API call are verbatim from the tutorial and the project's own unit tests; only the specific `add` phrasing is mine.

```cpp
#include "Jinx.h"
using namespace Jinx;

// Native callback. Signature per the tutorial: Variant(ScriptPtr, Parameters).
static Variant AddValues(ScriptPtr script, Parameters params)
{
    return params[0] + params[1];
}

int main()
{
    // "This function should be called before any other functions are called."
    Jinx::Initialize(GlobalParams());

    auto runtime = CreateRuntime();                       // tutorial, "The Runtime Object"

    // Register into a named library, which doubles as the script-side namespace.
    auto library = runtime->GetLibrary("test");
    library->RegisterFunction(Visibility::Public, "add {integer} and {integer}", AddValues);

    // The registered phrase IS the call syntax.
    const char * scriptText = u8R"(

        import test

        set a to add 3 and 4

    )";

    auto script = runtime->ExecuteScript(scriptText);     // compiles + runs, returns the script
    auto result = script->GetVariable("a").GetInteger();  // 7
    return static_cast<int>(result);
}
```

Sources for each line: `Jinx::Initialize` / `CreateRuntime()` / `ExecuteScript` / `GetVariable` and the `Variant(ScriptPtr, Parameters)` callback shape are all from the official Tutorial (§ *The Runtime Object*, § *The Variant Class*, § *Registering Native Functions*, which shows `library->RegisterFunction(Visibility::Public, "convert {} value", ConvertValue);`). The `GetLibrary("test")` + `RegisterFunction` + `import test` + `script->GetVariable(...)` round-trip is exactly the structure of `Tests/UnitTests/TestNative.cpp` (`{"yet {} another {} function {}"}` registered against a script that calls `set c to yet "one" another "two" function "three"`, asserted with `REQUIRE(script->GetVariable("c") == "one two three")`). The equivalent lambda form is also official:

```cpp
library->RegisterFunction(Visibility::Public, "convert {} value",
    [](ScriptPtr script, Parameters params)->Variant
    {
        return params[0] * 2;
    });
```

## Language & runtime
- **paradigms:** procedural and imperative, with first-class functions and coroutines. Explicitly **not** object-oriented — "Jinx is largely a procedural language". Organisation is by *library* (namespace + visibility), not by class.
- **typing:** dynamic and strong, with explicit casts between types. "Variables are dynamically and strongly typed, and values are easily converted between types by explicit casts." Registered function signatures can pin a parameter's type (`{integer}`), which casts at the boundary.
- **modern_features:** first-class functions (added 1.3.0), coroutines (added 1.3.0), collections (ordered key/value, doubling as list and map, with initialiser lists and nesting), string index-pair extraction/insertion (1.3.3), UTF-8 strings throughout, GUIDs as a first-class type, `valuetype` reflection (a variable's type is itself a value), possessive decoration (`someone's health`) and multi-word/quoted variable names, alternate name-part spellings so one signature reads naturally for singular and plural. **No** classes, **no** inheritance, **no** pattern matching, **no** generics, **no** destructuring, **no** exceptions.
- **syntax_familiarity_to_cpp:** **low — deliberately.** This is the point of the language. It is designed "to look similar to traditional forms of pseudocode, eschewing complex symbols and functionality in favor of simplicity and straightforward syntax", "a cross between pseudo-code and natural language phrases". Identifiers and function names contain whitespace, so a call reads as a sentence:

```
set var1 to null                   -- null type
set var5 to "a string value"       -- string type
set var6 to "red", "green", "blue" -- collection type

function {integer x} is divisible by {integer y}
    return x % y = 0
end

loop i from 1 to 100
    if i is divisible by 3
        write "Fizz"
    end
    write newline
    wait
end
```

  The mechanism: a function signature is a sequence of name parts with `{}` placeholders, and **reserved keywords may appear inside a signature** so long as one part is not a keyword — hence `wait between 3.5 and 10 seconds` is a single legal function call even though `wait` and `and` are keywords. Ambiguity with a same-named variable is resolved by rule, not error: "The parser will always give precedence to matching function names first, and always favors the longest possible match." A signature may declare alternate spellings for a name part so `1 second` and `10 seconds` both bind. Case-insensitive; `--` comments; `end`-terminated blocks; no semicolons or braces. The core library itself is written this way: `write line {}`, `{} (is) empty`, `{coroutine} (is) finished`, `all (of) {collection} (are) finished` (parenthesised parts are optional words).
- **coroutines:** in-language *and* per-script. Two mechanisms: (1) every script is a coroutine by construction — "Every script has its own private execution stack by default, meaning each script runs as a co-routine"; (2) explicit coroutines via `set c to async call function hello`, polled with the core-library function `{coroutine} is finished` (and `all of {collection} are finished` / `any of {collection} is finished`). Polling is mandatory: "it is important to be aware that calling `{} is finished` or another related coroutine polling function is necessary for a coroutine to actually finish executing." From the host side, `IScript::CallAsyncFunction(id, params)` returns a `CoroutinePtr`.
- **suspendable_execution:** **Yes — this is the language's defining property, and the mechanism is the `wait` keyword, not the instruction budget.** "A script will pause execution and return from the `Execute()` function when it encounters the `wait` keyword." The host drives a script by calling `Execute()` repeatedly and testing `IsFinished()`; `Execute()` auto-resets a finished script on the next call (`JxScript.cpp`, `Script::Execute`). Sugar: `wait while <expr>` and `wait until <expr>` defer resumption while/until an expression holds, collapsing the common "empty loop across frames" into one statement. This is what the design is *for*: "This makes it incredibly simple to write a script that executes over a specified period of time, an important feature for real-time applications. Naturally, you can use Lua this way too, but it requires a significant amount of non-trivial boiler-plate code."

  **The instruction budget is a separate, second mechanism — and its default is abort, not suspend.** `GlobalParams::maxInstructions` (**default 2000**) caps opcodes executed per `Execute()` call. `GlobalParams::errorOnMaxInstrunctions` (**default `true`**, sic — the typo is in the shipped header) decides what happens on overrun, in `Script::Execute`:

  ```cpp
  ++tickInstCount;
  if (tickInstCount >= maxInstCount)
  {
      if (ErrorOnMaxInstrunction())
      {
          Error("Exceeded max instruction count");
          return false;          // script aborted
      }
      return true;               // script suspended; resumes on the next Execute()
  }
  ```

  So out of the box a script that runs 2000 opcodes without hitting `wait` is **killed**, not time-sliced; set `errorOnMaxInstrunctions = false` to convert the budget into preemptive suspension. This is why the official FizzBuzz sample carries a bare `wait` at the bottom of its 100-iteration loop. Two caveats worth stating plainly: the budget is **per `Execute()` call, not a total**, so a script yielding cooperatively can run forever across calls; and it lives in `GlobalParams`, applied once via `Jinx::Initialize()` — it is **process-global**, not per-runtime or per-script, so one budget governs every script in the host.
- **memory_model:** refcount — "Ref-counted memory management", "The language also uses no garbage collection, ensuring predictable CPU usage." Everything in the public API is a `std::shared_ptr` typedef, so "nothing of significance needs to be done for deallocation." Fully pluggable allocator: `AllocFn`/`ReallocFn`/`FreeFn` in `GlobalParams`, with `GetMemoryStats()` for accounting. The absence of a GC and of collection pauses is the explicit real-time argument. (Reference cycles are, correspondingly, not collected — unaddressed in the docs.)
- **bytecode_vm:** stack. `Script::Execute` is a `switch` over an `Opcode` byte stream with `Push`/`Pop` on an explicit stack. Compilation and execution are separable — `IRuntime::Compile()` returns a `BufferPtr` of bytecode you can cache and instantiate many times with `CreateScript()`, `ExecuteScript()` does both in one call, and `StripDebugInfo()` removes the opcode→line table. **Bytecode is 32/64-bit platform independent**, so it can be built once and shipped.
- **stdlib_richness:** **very small.** The `core` library is 14 functions and one property, in full: `write {}`, `write line {}`, `{} (get) size`, `{} (is) empty`, `{iterator} (get) key`, `{} (get) value`, `(get) call stack`, `call {function}`, `call {function} with {}`, `async call {function}`, `async call {function} with {}`, `{coroutine} (is) finished`, `all (of) {collection} (are) finished`, `any (of) {collection} (is) finished`, plus the `newline` property. Math/comparison/logic are language operators, not library calls. There is **no** file I/O, no date/time, no regex, no JSON, no string-formatting library. Everything else is the host's job.
- **modules_plugins:** libraries, not modules. Native code registers functions and properties into a named library; scripts `import <name>` to bring it into scope, and `Visibility::Public`/`Private` controls what escapes. There is **no script-side `import` of another script file** and no host-mediated module loader — a design consequence of the "no ambient I/O" stance.
- **web_network:** **none**, in the language, the core library and the repo. No HTTP, no sockets, no serialisation format. Anything networked is a function the host registers.
- **sandboxing:** strong on ambient authority, weak on isolation granularity. A script can reach *nothing* the host has not explicitly registered — no filesystem, no network, no syscalls, no `eval` — and the design goal is stated as "scripts themselves should never crash, even with potentially bad or corrupt input", backed by a fuzz-test target (`Tests/FuzzTests`) in the build. Memory is capped only indirectly, via the custom allocator callbacks. The runaway-script guard is the `maxInstructions` budget above, which is real but **process-global**, so per-script or per-tenant budgets are not expressible. Bytecode is validated at execution (`"Invalid operation in bytecode"` on an out-of-range opcode). No separate address space or capability model.
- **debug_tooling:** thin but present. Debug info (opcode→line table) is embedded by default (`enableDebugInfo`, and "Leaving debug info in the bytecode doesn't affect runtime performance"), and strippable. Built-in profiling: `IRuntime::GetScriptPerformanceStats()` returns a `PerformanceStats` struct including `instructionCount`, plus `GetMemoryStats()`. Optional lexer-symbol and bytecode dumps (`logSymbols`, `logBytecode`). A `(get) call stack` core function exists. **No debugger and no breakpoints.** Testing is the library's own Catch2 suite (UnitTests, HeaderTests, Features, FuzzTests, PerfTest), not a facility offered to script authors. `JinxPad` is a bundled GUI script editor with syntax highlighting — WPF-only until 2026, when a cross-platform Avalonia version was added.
- **diagnostics_quality:** good for a project this size, and unusually good at *pointing*. The parser re-prints the offending source line and writes a caret marker underneath at the failing symbol (`JxParser.cpp`, building `markerText` from spaces then `^`). Runtime errors carry script name and line: `LogWriteLine(LogLevel::Error, "Runtime error in script '%s' at line %i: %s", ...)` — e.g. `Exceeded max instruction count`, `Invalid variable for addition`, `Could not find function definition`. Compile-time messages are specific rather than generic: `Property is already defined`, `Unable to access private property`, `Ambiguous property name found`, `Property name cannot start with an import library name`, `Unable to call library function with private scope.` Improving error messages was itself the content of two releases (1.3.4, 1.3.8). All diagnostics go through the host's `LogFn`, so they can be routed anywhere.
- **docs_quality:** good content, dated delivery. A genuine prose **Tutorial** (~50 pages, covering the language then the native API through thread-safety and Unicode), a **Core Library** reference, a **Performance** paper and Doxygen-generated **API docs** — but they are Word exports (`.docx` → `.htm`/`.pdf`, UTF-16-encoded HTML) on a hand-built site, not a searchable docs site, and the site has no version stamp anywhere. The Tutorial documents 1.3.x and, like the changelog, was not touched in the 2026 revival.

*Published performance claims (vendor-reported, unverified):* single-threaded 12.64 / 10.41 / 22.32 million instructions per second on a 2009 desktop (Win10), a 2012 Mac Mini (Catalina) and a 2016 mini desktop (Ubuntu 20.04) respectively; scaling multi-threaded to 53.98 (8 threads), 24.22 (4) and 66.53 (4). The paper characterises this as "low range PC gaming hardware in 2021" and estimates 15 MIPS ≈ "4.41 million lines of scripting executed per second, or approximately 73,528 lines of scripting executed within 1/60th of a second." No comparison against another language is offered, and no version is stated for the measurements.

## Fit
- **best_for:** A real-time C++ host — a game, a simulation, an installation — that needs many small scripts running a slice per frame with no GC pauses, authored by designers or non-programmers who benefit from prose-like syntax, where the host is happy to expose a hand-picked set of free functions.
- **weak_for:** Exposing a real C++ object model (there is no class binding), untrusted multi-tenant scripting (the instruction budget is process-global), anything needing a stdlib, modules, file/network access, a debugger or a package-manager install, and any project that needs more than one person's occasional attention behind it.
- **notable_users:** **None found.** Neither the README, the website, the tutorial, the changelog nor a targeted search surfaced a single shipped product embedding Jinx. Given 330 stars, 12 forks and 23 lifetime issues, the realistic read is that adoption is very small. Recorded as a finding, not an omission — see *Unverified*.

## Delta since 2023-01
The headline reverses the premise: **Jinx was effectively dead for three and a half years and came back to life five weeks ago.** From a full clone on 2026-09-06, per-year commit counts on `development`: 2021 = 81, 2022 = 23, **2023 = 1**, **2024 = 0**, **2025 = 0**, 2026 = 6.

- **A 43-month silence.** The last commit of the old era was 2023-01-05 ("Correct error in tutorial about precedence of functions", tagged v1.3.10). Nothing followed for three years and seven months. Measured at any point between mid-2025 and mid-2026, Jinx was `dead` by the status rule.
- **Revived 2026-08-09.** Six commits landed that day on `development` and were merged to `master` the same day: "Update for VS 2026 support", "Fix issues with MSVC 2026 builds", "Updated required CMake min version for Linux build", "Add missing include for Linux build", "Update consolidated header". Tagged **v1.3.11** and the version constant in `Source/Jinx.h` bumped to `PatchNumber = 11`.
- **And still moving.** A further commit on `development` on **2026-09-02** — "Move WPF JinxPad project and add Avalonia JinxPad editor" — reorganises `Utils/` into `WPF/` and `Avalonia/` and adds a cross-platform AvaloniaUI editor with an AvalonEdit syntax-highlighting definition (`Jinx.xshd`). That is 4 days before this retrieval, which is what puts the project in `maintained`.
- **Quiet since.** On 2026-12-26 the commit of 2026-09-02 is still the last one on any branch, and v1.3.11 the last tag.
- **Nothing about the language changed.** The whole 2023→2026 diff is 49 files / +1,056 / −56, and it is entirely toolchain and tooling: MSVC 2019/2022 build scripts replaced by MSVC 2026 ones, `cmake_minimum_required` raised to **3.31**, one missing Linux `#include`, a CI workflow tweak, the regenerated amalgamated header, and the Avalonia editor. **No language feature, no API change, no bug fix to the VM, compiler or runtime.** Anyone on 1.3.10 gains nothing but the ability to build on a 2026 toolchain.
- **The revival is visibly hasty.** `Docs/Changelog.md` still tops out at `## [1.3.10] - 2023-01-05` on both `master` and `development` — **v1.3.11 has no changelog entry**. The Tutorial and the website were not updated either, and the website carries no version number at all. The tag also remains a bare git tag: the repo has published **zero GitHub Releases** in its entire ten-year history, so there is no release artifact and no release notes anywhere.
- **Licence, governance and scope: unchanged.** Still MIT, still `JamesBoer/Jinx`, still a single author, no organisation, no co-maintainers, no forks of consequence (12 forks total). The README's status paragraph is the one written for 1.0.0 and still says: "Since then, mostly minor language features and API enhancements have been edded [sic]. Additional work, for the immediate future, will be restricted to bug fixing or critical refinements, with the intention of retaining backwards compatibility." That statement, written years ago, describes 2026 accurately.
- **Issue tracker: empty and clean.** 23 issues filed over ten years, all closed, 0 open as of 2026-09-06 — consistent with both a responsive author and a very small user base.

## Sources
- https://api.github.com/repos/JamesBoer/Jinx — retrieved 2026-09-06 — supports: 330 stars, 12 forks, 21 watchers, 0 open issues, `archived: false`, default branch `master`, `pushed_at` 2026-09-02, created 2016-07-08, MIT, homepage
- https://github.com/JamesBoer/Jinx (full clone; `git log`, `git for-each-ref`, `git diff --stat`, 2026-09-06) — supports: last commits on `master` (2026-08-09) and `development` (2026-09-02), per-year commit counts, the 2023-01-05 → 2026-08-09 gap, all 27 tag dates (v1.0.0 2019-01-01 … v1.3.11 2026-08-09), the v1.3.10→v1.3.11 and v1.3.10→HEAD diffstats, branch list (`master`/`development`/`website`)
- https://api.github.com/repos/JamesBoer/Jinx/releases — retrieved 2026-09-06 — supports: 0 GitHub Releases
- https://api.github.com/search/issues?q=repo:JamesBoer/Jinx+type:issue — retrieved 2026-09-06 — supports: 23 issues total
- `git shortlog -sn origin/development` on the cloned repo — 2026-09-06 — supports: 567 commits from a single author, no outside contributors
- https://github.com/JamesBoer/Jinx/blob/master/README.md — retrieved 2026-09-06 — supports: "cross between pseudo-code and natural language phrases", identifiers with whitespace, C++17, library/header-only, CMake, no GC, thread-safe runtime, the Hello-World C++ snippet, the 1.0.0 status paragraph
- https://github.com/JamesBoer/Jinx/blob/master/Source/Jinx.h — retrieved 2026-09-06 — supports: `GlobalParams` (`maxInstructions = 2000`, `errorOnMaxInstrunctions = true`, alloc/realloc/free/log callbacks, `enableDebugInfo`, `logSymbols`, `logBytecode`), version constants, `ILibrary::RegisterFunction`/`RegisterProperty`, `IScript` (`Execute`, `IsFinished`, `GetVariable`, `SetVariable`, `CallFunction`, `CallAsyncFunction`, `GetUserContext`), `IRuntime` (`Compile`, `CreateScript`, `ExecuteScript`, `GetLibrary`, `GetScriptPerformanceStats`, `StripDebugInfo`), `PerformanceStats::instructionCount`, `Initialize()`
- https://github.com/JamesBoer/Jinx/blob/master/Source/JxScript.cpp — retrieved 2026-09-06 — supports: the verbatim instruction-budget branch in `Script::Execute`, the stack-machine opcode loop, auto-reset on re-execute, the runtime-error format string
- https://github.com/JamesBoer/Jinx/blob/master/Source/JxCommon.cpp and JxCommon.h — retrieved 2026-09-06 — supports: `MaxInstructions()` / `ErrorOnMaxInstrunction()` read `CommonData::globalParams`, i.e. the budget is process-global
- https://github.com/JamesBoer/Jinx/blob/master/Source/JxVariant.h — retrieved 2026-09-06 — supports: the `ValueType` enum (Null, Number, Integer, Boolean, String, Collection, CollectionItr, Function, Coroutine, UserObject, Buffer, Guid, ValType), `IUserObject` having only a virtual destructor, `UserObjectPtr = std::shared_ptr<IUserObject>`
- https://github.com/JamesBoer/Jinx/blob/master/Source/JxLibCore.cpp — retrieved 2026-09-06 — supports: the complete `core` library surface (14 functions + `newline`)
- https://github.com/JamesBoer/Jinx/blob/master/Source/JxParser.cpp — retrieved 2026-09-06 — supports: the caret-marker error renderer, the specific compile-error message strings
- https://github.com/JamesBoer/Jinx/blob/master/Tests/UnitTests/TestNative.cpp — retrieved 2026-09-06 — supports: the official registration round-trip (`GetLibrary` → `RegisterFunction` with `{}` placeholders → `import` → `GetVariable`), lambda registration, `JinxAnyCast` user-context pattern, property registration
- https://github.com/JamesBoer/Jinx/blob/master/CMakeLists.txt — retrieved 2026-09-06 — supports: `cmake_minimum_required (VERSION 3.31)`, C++17 required, header-only vs linked targets, subproject detection, the test/utility target list
- https://github.com/JamesBoer/Jinx/blob/master/Include/Jinx.hpp — retrieved 2026-09-06 (HEAD request + byte count) — supports: amalgamated header 357,235 bytes / 13,686 lines
- https://github.com/JamesBoer/Jinx/blob/master/Docs/Changelog.md (and the `development` copy) — retrieved 2026-09-06 — supports: newest entry is `[1.3.10] - 2023-01-05`, i.e. no 1.3.11 entry; feature history (1.3.0 first-class functions + coroutines, 1.3.2 optimisations, 1.3.3 string index pairs, 1.3.4/1.3.8 error messages, 1.3.5 async calls from native code)
- https://github.com/JamesBoer/Jinx/blob/master/.github/workflows/CI.yml — retrieved 2026-09-06 — supports: CI builds via `BuildMSVC2026.cmd` and runs the unit tests
- https://jamesboer.github.io/Jinx/ — retrieved 2026-09-06 — supports: MIT licensing statement, "designed from the ground up for use in realtime applications such as videogames", "asynchronous and thread-safe operation by default", site structure
- https://jamesboer.github.io/Jinx/examples.htm — retrieved 2026-09-06 — supports: the Hello World / assignments / FizzBuzz samples verbatim, "intentionally designed to look similar to traditional forms of pseudocode…"
- https://jamesboer.github.io/Jinx/documentation.htm — retrieved 2026-09-06 — supports: the documentation set and its URLs
- https://jamesboer.github.io/Jinx/Tutorial.htm — retrieved 2026-09-06 — supports: the feature list, the Lua comparison, "Every script has its own private execution stack by default", the `wait` / `wait while` / `wait until` semantics and examples, the `async call function` coroutine example and the polling requirement, `wait between 3.5 and 10 seconds` and the keyword-in-signature rule, longest-match precedence, alternate name-part spellings, the type list, ref-counting, `RegisterFunction`/`RegisterProperty` usage and the lambda form, the `std::any` user-context pattern and its dangling-pointer warning, the thread-safety split, "The Jinx library does not use C++ exceptions", bytecode caching / `StripDebugInfo`, `GetMemoryStats`
- https://jamesboer.github.io/Jinx/Performance.htm — retrieved 2026-09-06 — supports: the MIPS figures, machines, multi-threaded scaling and the lines-per-second estimate (all vendor-reported, unverified)
- https://raw.githubusercontent.com/microsoft/vcpkg/master/versions/j-/jinx.json — retrieved 2026-09-06 — supports: 404, not in vcpkg
- https://raw.githubusercontent.com/conan-io/conan-center-index/master/recipes/jinx/config.yml — retrieved 2026-09-06 — supports: 404, not in conan-center
- harvest of https://github.com/JamesBoer/Jinx, `git ls-remote`, vcpkg and Conan URLs as above — retrieved 2026-12-26 — supports: last_commit and latest tag unchanged, stars, forks, still in neither package manager

## Unverified
- **Notable users / shipped products.** Nothing found in the README, website, tutorial, changelog or a targeted web search; the search surfaced only aggregator pages (libhunt, kandi, freesourcelibrary) with no product evidence, and AI-generated summary pages are not used as sources. No statement was found anywhere that a shipped title embeds Jinx, so none is recorded. Absence of evidence here is weak evidence of absence given the project's size, but a real adopter could exist unlisted.
- **Whether the 2026 revival is sustained maintenance or a one-off refresh.** The six commits are all toolchain modernisation plus an editor rewrite, with no changelog entry, no release notes, no roadmap and no statement of intent. `maintained` is assigned mechanically from the 2026-09-02 commit date per the status rule; it should not be read as a claim about the next twelve months, and the 43-month gap immediately preceding it is the relevant prior.
- **Behaviour of a C++ exception thrown inside a registered callback.** Jinx compiles without exceptions by design and the docs never address it. Not tested here; would matter to anyone registering functions that call throwing C++ libraries.
- **Reference-cycle behaviour.** Memory is refcounted with no cycle collector; whether collections holding each other leak is not addressed in any document I found and was not tested.
- **Compiled binary size.** Only the amalgamated-header source size is measurable; no `.lib`/`.a`/`.so` figure is published, and the Performance paper explicitly contains no footprint data.
- **v1.3.8 tag.** The changelog documents a 1.3.8 release (2022-03-27) but no `v1.3.8` git tag exists (the sequence runs v1.3.7 → v1.3.9). Cosmetic, but it means the tag list is not a complete release history.
