# AngelScript

**Status:** maintained (computed as of 2026-12-26) · **Embed score:** 6 · [Overview](../README.md) · [Method](../METHOD.md)

- **id:** angelscript
- **kind:** language
- **homepage:** https://www.angelcode.com/angelscript/
- **repo:** https://github.com/anjo76/angelscript
- **license:** Zlib
- **first_release:** 2003
- **latest_release:** 2.39.0 (2026-11-09)
- **last_commit:** 2026-12-23
- **releases_last_24mo:** 2
- **status:** maintained
- **community:** GitHub `anjo76/angelscript` 318 stars / 78 forks / 3,314 commits (observed 2026-12-26; 21 open issues / 7 open PRs / 9 watchers as of 2026-09-06). Official forum moved to gamedev.net (`/forums/forum/34-angelcode/`); activity level not measurable (Cloudflare bot wall — see Unverified). The 2.39.0 release notes credit ~45 named outside contributors by name, which is the strongest available community signal.

Author: Andreas Jönsson, sole maintainer since 2003 (license copyright line "© 2003-2025 Andreas Jönsson"). Single-maintainer bus factor, but with heavy community bug-report throughput.

## C++ integration
- **api_style:** **official C++ class API in pre-C++11 style** (a C interface also ships, "for other languages"). None of the three usual labels (pure C, C with a C++ wrapper, modern C++) fits exactly — it is neither pure-C nor a third-party wrapper over a C core; the C++ API *is* the primary and only official interface, but it is deliberately dated. See embed_score.
- **cpp_standard_required:** **C++98**
- **distribution:** lib (source-drop, static lib, or DLL — not header-only)
- **packaging:** vcpkg (`angelscript` 2.39.0, with an `addons` feature) · Conan (`angelscript/2.38.0`, one release behind on 2026-12-26) · CMake + SCons + per-compiler project files under `sdk/angelscript/projects/`
- **footprint:** compiled library "approximately 450KB to 1.3MB depending on compiler flags, platform (32/64-bit), and included features"; SDK zip 2.49 MB (2.39.0, 2,487,715 bytes)
- **embed_score:** **6** — a complete, first-class, well-documented *official* C++ registration API (classes, overloads, operators, templates, inheritance casts), capped squarely in the 5–6 band by pre-C++11 idioms: raw `asIScriptEngine*`/`asIScriptContext*` with manual `Release()`, `asFUNCTION`/`asMETHODPR` macros instead of type deduction, `int` return codes instead of exceptions, and signatures passed as runtime-parsed strings — all a consequence of the core being kept C++98-compatible on purpose (2.39.0 release notes: "Made the core library code compatible with C++98 again").

- **register_cpp_function:**
  ```cpp
  r = engine->RegisterGlobalFunction("void globalFunc()", asFUNCTION(globalFunc), asCALL_CDECL);
  // overloaded — must disambiguate with the PR ("pointer to a specific overload") macro:
  r = engine->RegisterGlobalFunction("void globalFunc2(int)", asFUNCTIONPR(globalFunc2, (int), void), asCALL_CDECL);
  ```
  The declaration is a **string parsed by the engine at registration time**; nothing checks that it matches the C++ signature, so a mismatch is a runtime `r < 0`, not a compile error. This is the single largest ergonomic cost of the API.

- **register_cpp_class:** **yes, first-class, and the most complete of any small embeddable engine surveyed here.**
  - Two object-type models: **reference types** (dynamic memory, support `@` handles, need factory + addref/release behaviours) and **value types** (stack/member, pass-by-value, no handles).
  - Methods: `RegisterObjectMethod("mytype", "void ClassMethod()", asMETHOD(MyClass,ClassMethod), asCALL_THISCALL)`; **overloads** via `asMETHODPR`; virtual and non-virtual register identically.
  - A free function can be registered *as* a method (`asCALL_CDECL_OBJLAST`) to extend a C++ class for scripts "without actually changing the C++ implementation of the class".
  - **Composite members**: a method of a contained object registers directly on the outer type via `asOFFSET(Object, comp)`.
  - Operator behaviours, object properties, registrable factory functions taking initialization lists, template types with multiple subtypes.
  - **Inheritance**: C++ class hierarchies are exposed by registering `opCast` / `opImplCast` ref-cast behaviours (typically `opImplCast` derived→base, `opCast` base→derived, with const overloads); "Hierarchies can currently only be registered for reference types, not for value types." AngelScript "cannot automatically determine relationships between registered classes" — the hierarchy is hand-wired. Script classes themselves have single inheritance plus multiple interfaces.
  - **Access masks**: `engine->SetDefaultAccessMask(0x1)` at registration + `mod->SetAccessMask(...)` at compile time gives per-module visibility of functions, properties, types, individual methods and behaviours — i.e. two script kinds (game logic vs. GUI) can see different subsets of the same host API without a second engine.

- **exceptions_across_boundary:** **yes, both directions, by default.** "Application functions and class methods registered with the script engine are allowed to throw C++ exceptions. The virtual machine will automatically catch any C++ exception, abort the script execution, and return control to the application." The context then reports `asEXECUTION_EXCEPTION` with the generic string "Caught an exception from the application"; a translation callback can be registered to map the C++ exception type to a real message via `ctx->SetException()`. Can be compiled out with `AS_NO_EXCEPTIONS`. The script language also has `try`/`catch` (since 2.33.0, 2018).

- **engine_thread_safety:** **multiple engines in multiple threads, yes — with host discipline.** Call `asPrepareMultithread()` before the first engine and `asUnprepareMultithread()` after the last; "Always call asThreadCleanup before terminating a thread that accesses the script engine". Contexts of one engine may execute in separate threads, but "The engine will only allow one thread to build scripts at any one time"; shared objects need thread-safe refcounters, and "Resources that are shared by script modules such as registered properties and objects must be protected by the application". Many add-ons are not thread-safe. Also supports **cooperative concurrency without threads**: N contexts round-robined with a per-context timeout, each yielding on `asEXECUTION_SUSPENDED`.

### Minimal sample
**Finding: no single official example does all four steps.** The official "Your first script" tutorial registers a `void`-returning function (`print`) and calls a `void main()`, so it never reads a value back; retrieving a return value is documented separately under "Calling a script function". The tutorial also states outright: "The code in this article is not complete, it only contains the relevant parts". The sample below is assembled from those two official pages plus the official `RegisterGlobalFunction` example — each line is quoted from the source cited beside it; it is **not** a single copied official snippet.

```cpp
// --- source A: doc_hello_world.html (includes + engine creation + message callback) ---
#include <angelscript.h>
#include <scriptstdstring/scriptstdstring.h>
#include <scriptbuilder/scriptbuilder.h>

int add(int a, int b) { return a + b; }          // the C++ function to expose

// Create the script engine
asIScriptEngine *engine = asCreateScriptEngine();

// Set the message callback to receive information on errors in human readable form.
int r = engine->SetMessageCallback(asFUNCTION(MessageCallback), 0, asCALL_CDECL); assert( r >= 0 );

// --- source B: doc_register_func.html (registration form; declaration is a string) ---
r = engine->RegisterGlobalFunction("int add(int, int)", asFUNCTION(add), asCALL_CDECL); assert( r >= 0 );

// --- source A: doc_hello_world.html (build a module from a script file) ---
// script (test.as):   int main() { return add(2, 3); }
CScriptBuilder builder;
r = builder.StartNewModule(engine, "MyModule");
r = builder.AddSectionFromFile("test.as");
r = builder.BuildModule();

// --- source C: doc_call_script_func.html (execute and read the return value) ---
asIScriptContext *ctx = engine->CreateContext();
asIScriptFunction *func = engine->GetModule("MyModule")->GetFunctionByDecl("int main()");
ctx->Prepare(func);
r = ctx->Execute();
if( r == asEXECUTION_FINISHED )
{
    // The return value is only valid if execution finished successfully
    asDWORD ret = ctx->GetReturnDWord();      // == 5
}
ctx->Release();
engine->ShutDownAndRelease();
```
Sources: `doc_hello_world.html` (A), `doc_register_func.html` (B), `doc_call_script_func.html` (C) — all under https://www.angelcode.com/angelscript/sdk/docs/manual/, retrieved 2026-09-06. Note the engine has no filesystem access of its own ("The AngelScript engine itself doesn't have access to the filesystem so the loading the files has to be done by the application") — `CScriptBuilder` is an *add-on*, not core.

## Language & runtime
- **paradigms:** imperative, object-oriented (classes, single inheritance, multiple interfaces, mixins), some functional (first-class funcdefs, anonymous functions, delegates)
- **typing:** **static, strongly typed** — "the same static types as C++"; `auto` for deduction since 2.29.0
- **modern_features:** `auto` type deduction · anonymous functions (2.30.2) · function pointers/funcdefs incl. child funcdefs (2.31.0) · delegates (2.26.3) · weak references (2.27.0) · named arguments (2.29.0) · namespaces (2.22.2) · mixins (2.25.0) · try/catch + explicit constructors (2.33.0) · initialization lists · **foreach, variadic arguments, template functions (2.38.0, 2025)** · number separators `1'000'000` and enums with a declared underlying type (2.39.0, 2026). No pattern matching, no destructuring.
- **syntax_familiarity_to_cpp:** **high** — "similar to that of C or C++, with only a few differences". Object handles `@` replace raw pointers; reference parameters carry direction keywords `&in` / `&out` / `&inout`.
- **coroutines:** **from-host** — no `yield` in the core language. The *context manager* add-on provides co-routines; concurrency is normally done by the host round-robining several `asIScriptContext`s with per-context timeouts.
- **suspendable_execution:** **yes, and serializable.** `ctx->Suspend()` from a line callback or a watchdog thread; resume by calling `Execute()` again. Since 2.36.0 the **context stack can be serialized** (the `serializer` add-on), i.e. a running script can be saved and restored.
- **memory_model:** **reference counting + an iterative, incremental garbage collector** for cycles (automatic since 2.21.0, can be driven manually)
- **bytecode_vm:** **stack** — compiled to bytecode, and the bytecode is **saveable/loadable and platform-independent**. A JIT *interface* exists (since 2.17.0, interface reworked in 2.37.0) but AngelScript ships no JIT; third-party JITs exist and are stale (BlindMindStudios' last commit 2016-06-28).
- **stdlib_richness:** **deliberately minimal core, add-ons for everything.** Script extensions shipped in the SDK: string, array (template), any, ref, weakref, dictionary, file, filesystem, math, grid (template), datetime, **socket**, exception routines. Application modules: script builder (`#include` preprocessing), context manager, **debugger**, **serializer**, helper functions, automatic wrapper functions. Even `string` is an add-on: "AngelScript doesn't have a built-in string type".
- **modules_plugins:** **yes** — named script modules, dynamically linked; `shared` and `external` entities let modules share compiled types; `#include` via the script-builder add-on.
- **web_network:** **socket add-on only**; no HTTP client, no async I/O, no JSON in the SDK. Emscripten builds are listed as supported.
- **sandboxing:** **the strongest story of any target here, by design.** "Being an embedded scripting library there isn't much that AngelScript allows the scripts to do by themselves" — scripts "can only access what the application explicitly exposes"; the engine has no filesystem access at all. Version 2.0 (2005) was a ground-up redesign specifically because "the script language wasn't properly sand-boxed"; object handles `@` and `&in`/`&out` direction keywords exist so the *compiler* can guarantee object lifetime rather than trusting the script author. Instruction/time limits: a **line callback** fires "for every script statement" and calls `Suspend()`, or a watchdog thread calls `Suspend()`. **Access masks** partition the exposed API per module. No published memory cap or syscall isolation (memory is bounded only via a custom allocator).
- **debug_tooling:** official **debugger add-on** since 2.21.0 (breakpoints, stepping, call stack and variable inspection); `SetLineCallback`; "Step by step execution"; `asIScriptFunction::GetLineEntryCount`/`GetLineEntry` added in 2.39.0, where the debugger add-on already uses them to move a breakpoint to the next valid line. Rich third-party tooling exists in the Unreal fork (VS Code language server + debug adapter). No official profiler; no official test framework.
- **diagnostics_quality:** **very good and clearly a priority.** The engine reports through a registered message callback carrying section/row/col/type/message. The core has **313 distinct `TXT_*` compiler diagnostic strings** in `as_texts.h`, e.g.
  > `"Base class doesn't have copy constructor or default constructor and assign operator. Make explicit call to base constructor"`
  > `"Can't find unambiguous implicit conversion to make both expressions have the same type"`
  > `"Rejected due to type mismatch at positional parameter %i"` (emitted under `"Candidates are:"` for failed overload resolution)

Four separate entries in the 2.39.0 release notes are error-message *improvements* (function-matching failure reasons, lambda conversion failures, mismatching shared declarations, `opCast` returning by value) — diagnostics get maintained as a feature, not an afterthought.
- **docs_quality:** **high.** A single Doxygen-generated manual covering getting started, the script language, every registration case, add-ons, and advanced topics (multithreading, access masks, timeouts, class hierarchies, C++ exceptions, JIT). Every registration form is shown with runnable code. Weaknesses: no end-to-end runnable "hello world" on the page itself (it says so), and the tutorial's example does not exercise return values.

## Fit
- **best_for:** A C++ codebase that wants **statically typed, C++-shaped scripts with compiler-enforced sandboxing and fine-grained control over exactly what the script can touch** — game gameplay logic and modding above all, where the host is prepared to write registration boilerplate once in exchange for type safety and deterministic, suspendable execution.
- **weak_for:** Anyone who wants to be productive in fifteen minutes, wants modern-C++ ergonomics (RAII, deduction, exceptions instead of `int r`), needs a batteries-included stdlib (no HTTP, no JSON, not even a built-in string), or needs raw speed without writing/finding a JIT.
- **notable_users:** Primary-source evidence is unusually strong.
  - **Hazelight's UnrealEngine-Angelscript** (UE5 engine fork + plugin): *It Takes Two* (2021) and *Split Fiction* (2025) "were shipped with the majority of their gameplay written in angelscript" (Hazelight docs repo, primary). Also listed there: *The Talos Principle 2* (Croteam, 2023), *THE FINALS* (Embark Studios, 2023), *Archons* (BulletHell, 2024), *The Talos Principle: Reawakened* (Croteam, 2025), **ARC Raiders** (Embark, 2025), *LORT* (Big Distraction, 2026).
  - angelcode.com's own users page lists ~45 shipped games incl. the *Amnesia*/*SOMA* series (Frictional Games), *Overgrowth* (Wolfire), *SuperTuxKart*, *Sven Co-op*, *Urho3D*, *ezEngine*, *Rigs of Rods*, *Beyond All Reason*, and — with **Nintendo** named in the companies column — **Paper Mario: The Thousand-Year Door (Switch)**.

## Delta since 2023-01
Steady, unhurried, and still shipping — roughly one release a year, each with a real language feature.

- **2.36.1 (2023-05-21)** — the only 2023 release; a maintenance/bugfix point release.
- **2.37.0 (2024-07-21)** — "the JIT compiler interface was enhanced to enable better global optimizations in JIT compiled code"; auto-generated copy constructors for script classes, plus the ability to suppress compiler-generated default ctor / copy ctor / value-assign.
- **2.38.0 (2025-08-08)** — the biggest language jump of the period: **`foreach` loops, variadic arguments, and template functions**.
- **Repository moved from SourceForge to GitHub in 2025** (`github.com/anjo76/angelscript`). Stated on the WIP page: "Before the move to github in 2025 I used SourceForge.net to hold the repository. It still has the source code up until the release 2.38.0." The SourceForge SVN's last activity is "Tagging 2.38.0" on 2025-08-08; GitHub has carried all development since (last commit 2026-12-23). **This is the single most likely stale fact in any pre-2025 write-up of AngelScript** — sources that point at SourceForge as "the repo" are now wrong, and a project that looked SVN-bound now takes PRs.
- **2.39.0 (2026-11-09)** — mostly a stabilisation release: about 60 bug fixes, many of them in the 2.38.0 features (`foreach`, variadic and template functions, and crashes after loading saved bytecode that uses them); on the language side number separators (`1'000'000`) and enums with a declared underlying type; on the interface side `GetLineEntryCount`/`GetLineEntry`, enum underlying-type reflection, Windows Fiber Local Storage support, and `asCALL_THISCALL_OBJFIRST/LAST` for addref/release behaviours. `FindNextLineWithCode` and `GetTypedefTypeId` deprecated. The registration API itself is unchanged in style.
- **2.40.0 is in active WIP as of 2026-12-23**: bug fixes, Windows arm64 with MSVC, and "Added validation when loading saved bytecode to ensure instructions do not attempt access outside of the variable space" — i.e. up to 2.39.0 loaded bytecode is not fully validated, so a host should not load bytecode from an untrusted source.
- **No licence change** (still Zlib), **no governance change** (still Andreas Jönsson solo), **no fork drama**. Packaging: vcpkg is at 2.39.0, Conan still at 2.38.0 (2026-12-26).
- Ecosystem: the Unreal integration matured from "Hazelight's internal thing" into a multi-studio dependency across this window — Talos 2 and THE FINALS (2023) through ARC Raiders (2025) and LORT (2026) all shipped on it. That, not angelcode.com, is where AngelScript's 2023–2026 growth actually happened.
- Counter-signal for the same window: the third-party **JIT compilers remain dead** (BlindMindStudios' last commit 2016), so the 2.37.0 JIT-interface work has no maintained open-source consumer.

## Sources
- https://www.angelcode.com/angelscript/ — retrieved 2026-09-06 — supports: homepage, latest_release 2.38.0 (2025/08/08)
- https://www.angelcode.com/angelscript/downloads.html — retrieved 2026-09-06 — supports: latest_release date, full release list by year, oldest SDK (1.10.1d, 2005)
- HTTP `Last-Modified` headers on `https://www.angelcode.com/angelscript/sdk/files/angelscript_<v>.zip` — retrieved 2026-09-06 — supports: exact release dates 2.36.0 = 2022-09-25, 2.36.1 = 2023-05-21, 2.37.0 = 2024-07-21, 2.38.0 = 2025-08-08 (and therefore releases_last_24mo = 1)
- https://www.angelcode.com/angelscript/wip.php — retrieved 2026-09-06 — supports: 2.39.0 WIP dated 2026/09/01, the SourceForge→GitHub move in 2025, official repo URL, C++98 compatibility, contributor credits, 2.39 feature list
- https://github.com/anjo76/angelscript — retrieved 2026-09-06 — supports: repo, community counts (273/49/21/9, 3,233 commits)
- https://github.com/anjo76/angelscript/commits/master.atom — retrieved 2026-09-06 — supports: last_commit 2026-09-02, status
- https://sourceforge.net/p/angelscript/code/feed — retrieved 2026-09-06 — supports: SVN history ends at "Tagging 2.38.0", 2025-08-08
- https://www.angelcode.com/angelscript/sdk/docs/manual/doc_license.html — retrieved 2026-09-06 — supports: license (zlib/libpng text), copyright 2003–2025 Andreas Jönsson
- https://www.angelcode.com/angelscript/sdk/docs/manual/doc_versions.html — retrieved 2026-09-06 — supports: first_release 2003 (public 1.0 June 2003), the dated feature history incl. 2.36.0 context serialization, 2.37.0 JIT+copy ctors, 2.38.0 foreach/variadic/template functions, and the 2005 sandbox redesign rationale
- https://www.angelcode.com/angelscript/features.html — retrieved 2026-09-06 — supports: static typing, sandboxing claim, object handles, bytecode save/load, concurrent scripts, memory model, portability, "execution time is deterministic and doesn't vary" (vendor-reported, unverified)
- https://www.angelcode.com/angelscript/sdk/docs/manual/doc_hello_world.html — retrieved 2026-09-06 — supports: minimal sample parts A, no-filesystem statement, message-callback rationale, "code in this article is not complete"
- https://www.angelcode.com/angelscript/sdk/docs/manual/doc_register_func.html — retrieved 2026-09-06 — supports: register_cpp_function, asFUNCTION vs asFUNCTIONPR
- https://www.angelcode.com/angelscript/sdk/docs/manual/doc_call_script_func.html — retrieved 2026-09-06 — supports: minimal sample part C, GetReturnDWord
- https://www.angelcode.com/angelscript/sdk/docs/manual/doc_register_type.html — retrieved 2026-09-06 — supports: reference vs value types
- https://www.angelcode.com/angelscript/sdk/docs/manual/doc_reg_objmeth.html — retrieved 2026-09-06 — supports: asMETHOD/asCALL_THISCALL, free-function-as-method, composite members via asOFFSET
- https://www.angelcode.com/angelscript/sdk/docs/manual/doc_adv_class_hierarchy.html — retrieved 2026-09-06 — supports: opCast/opImplCast hierarchy registration, reference-types-only limitation
- https://www.angelcode.com/angelscript/sdk/docs/manual/doc_adv_access_mask.html — retrieved 2026-09-06 — supports: access masks
- https://www.angelcode.com/angelscript/sdk/docs/manual/doc_cpp_exceptions.html — retrieved 2026-09-06 — supports: exceptions_across_boundary, AS_NO_EXCEPTIONS
- https://www.angelcode.com/angelscript/sdk/docs/manual/doc_adv_multithread.html — retrieved 2026-09-06 — supports: engine_thread_safety
- https://www.angelcode.com/angelscript/sdk/docs/manual/doc_adv_timeout.html — retrieved 2026-09-06 — supports: line callback + Suspend, watchdog thread
- https://www.angelcode.com/angelscript/sdk/docs/manual/doc_adv_concurrent.html — retrieved 2026-09-06 — supports: cooperative concurrency without threads
- https://www.angelcode.com/angelscript/sdk/docs/manual/doc_compile_lib.html — retrieved 2026-09-06 — supports: not header-only, build options, footprint 450KB–1.3MB
- https://www.angelcode.com/angelscript/sdk/docs/manual/doc_addon_application.html and doc_addon_script.html — retrieved 2026-09-06 — supports: add-on inventory incl. debugger, serializer, socket, filesystem
- https://raw.githubusercontent.com/anjo76/angelscript/master/sdk/angelscript/source/as_texts.h — retrieved 2026-09-06 — supports: diagnostics_quality, 313 TXT_* strings, verbatim message examples
- https://www.angelcode.com/angelscript/users.html — retrieved 2026-09-06 — supports: notable_users (self-reported list incl. Nintendo / Paper Mario TTYD Switch)
- https://raw.githubusercontent.com/Hazelight/Docs-UnrealEngine-Angelscript/master/content/_index.md and .../content/project/resources.md — retrieved 2026-09-06 — supports: It Takes Two + Split Fiction shipped on it, the dated list of other studios' shipped titles, the "approaches native C++ performance when using transpiled scripts" claim (vendor-reported, unverified)
- https://raw.githubusercontent.com/microsoft/vcpkg/master/ports/angelscript/vcpkg.json — retrieved 2026-09-06 — supports: vcpkg 2.38.0, SPDX `Zlib`
- https://raw.githubusercontent.com/conan-io/conan-center-index/master/recipes/angelscript/config.yml — retrieved 2026-09-06 — supports: Conan 2.38.0
- https://github.com/BlindMindStudios/AngelScript-JIT-Compiler/commits/master.atom — retrieved 2026-09-06 — supports: third-party JIT last commit 2016-06-28
- https://github.com/anjo76/angelscript/releases/tag/v2.39.0 — retrieved 2026-12-26 — supports: latest_release 2.39.0 ("Version 2.39.0 - 2026/11/09"; the GitHub entry was published 2026-11-10), its full change list
- https://www.angelcode.com/angelscript/ — retrieved 2026-12-26 — supports: "Current version: AngelScript 2.39.0 (November 9th, 2026)"
- https://www.angelcode.com/angelscript/wip.php — retrieved 2026-12-26 — supports: 2.40.0 WIP dated 2026/12/23, bytecode validation, Windows arm64
- https://github.com/anjo76/angelscript and /commits/master.atom — retrieved 2026-12-26 — supports: last_commit 2026-12-23, 318 stars / 78 forks / 3,314 commits
- HTTP headers of https://www.angelcode.com/angelscript/sdk/files/angelscript_2.39.0.zip — retrieved 2026-12-26 — supports: SDK size
- vcpkg.json and Conan config.yml (URLs as above) — retrieved 2026-12-26 — supports: vcpkg 2.39.0, Conan 2.38.0

## Unverified
- **Forum activity level** — https://www.gamedev.net/forums/forum/34-angelcode/ (where angelcode.com/forums/ now redirects) is behind a Cloudflare "Just a moment…" interstitial; both the HTML page and two guessed RSS endpoints returned 403. Topic/post counts and last-post dates could not be observed. The 2.39.0 WIP contributor credits are used as the community proxy instead.
- **`github.com/Hazelight/UnrealEngine-Angelscript` repo metadata** (stars, last commit) — returns 404 to anonymous fetches, as Unreal Engine forks require the fetcher's GitHub account to be linked to the EpicGames organisation. The docs repo `Hazelight/Docs-UnrealEngine-Angelscript` is public and is what the shipped-games list is sourced from.
- **Benchmarked performance** — none produced, per brief. The only published claims are angelcode's "execution time is deterministic and doesn't vary" and Hazelight's "Angelscript performs significantly better than blueprint for game scripting, and approaches native C++ performance when using transpiled scripts in a shipping build" (both vendor-reported, unverified).
- **Memory caps** — no documented per-context or per-engine memory ceiling was found; only a replaceable global allocator. Would matter for genuinely untrusted scripts.
