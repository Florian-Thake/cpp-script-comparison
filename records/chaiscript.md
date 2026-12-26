# ChaiScript

**Status:** dormant (computed as of 2026-12-26) · **Embed score:** 9 · [Overview](../README.md) · [Method](../METHOD.md)

- **id:** chaiscript
- **kind:** language
- **homepage:** https://chaiscript.com/
- **repo:** https://github.com/ChaiScript/ChaiScript
- **license:** BSD-3-Clause
- **first_release:** 2009
- **latest_release:** v6.1.0 (2018-05-29) — no stable release since; see *Delta*
- **last_commit:** 2026-05-02 (`origin/develop` @ f635b51e3f8e95868210edfc66fdbd8e475710f5)
- **releases_last_24mo:** 0 stable (1 automated rolling prerelease, `wasm-latest`, 2026-05-02)
- **status:** dormant — **measured 2026-12-26 under the revised rule (brief §5)**: last commit 2026-05-02 (238 days, past the 6-month line since 2026-11-02); no release with notes since 2018. It was `sporadic` on 2026-10-06 (`status-2026-10-06.md`) after the burst of 60 commits in April and May 2026
- **community:** 3,144 stars · 367 forks (observed 2026-12-26) · 112 watchers · 73 open issues+PRs (63 issues, 10 PRs)
  — observed 2026-09-06 via GitHub API. Official Discourse forum
  (`discourse.chaiscript.com`) is **offline**: its CNAME target
  `chaiscript.discoursehosting.net` does not resolve; HTTPS returns no response
  (checked 2026-09-06). The site's Support page now routes to GitHub Issues and
  StackOverflow instead. 73 issues closed and 47 PRs merged in April–May 2026.

**Status note (mechanical rule applied).** Last commit to the main development
branch (`develop`) is 2026-05-02, 4 months and 4 days before the retrieval date
→ under 6 months → `maintained`. That label is correct but thin: activity is
extremely bursty, and the project was by any reading dead or dormant from 2022
to early 2026. *(2026-12-26: nothing has landed since 2026-05-02, almost eight months; the
label is now `dormant`.)* Commits per year on `develop` (`git log origin/develop`,
clone taken 2026-09-06): 2019: 27 · 2020: 15 · 2021: 64 · **2022: 0** · 2023: 7 ·
2024: 1 · 2025: 6 · **2026: 60, all in April (53) and May (7)**. Nothing has
landed in the four months since.

## C++ integration
- **api_style:** modern-C++
- **cpp_standard_required:** **C++20** per `CMakeLists.txt:4` (`set(CMAKE_CXX_STANDARD 20)`,
  set 2023-06-18 by "Add C++20 support"). `readme.md` still says C++17; the
  homepage still says C++14 — both stale. Verified locally: current `develop`
  compiles clean as C++20 and the 2018 v6.1.0 release compiles as C++17.
- **distribution:** header-only
- **packaging:** vcpkg · Conan Center · CMake install · build2 (community)
  — **both vcpkg and Conan Center ship 6.1.0**, i.e. the 2018 code, not any of
  the 2026 work (`vcpkg/ports/chaiscript/vcpkg.json` → `"version": "6.1.0"`,
  `port-version: 3`; `conan-center-index/recipes/chaiscript/config.yml` lists
  only `"6.1.0"`). Legacy `biicode.conf` / `buckaroo.json` / `BUCK` files remain
  in-tree for long-dead package managers.
- **footprint:** 52 headers, 808 KB, 18,846 lines under `include/` (measured on the
  cloned tree at HEAD). WASM build: `chaiscript.wasm` 1,584,837 B +
  `chaiscript.js` 76,626 B (`wasm-latest` assets, 2026-05-02). No official
  binary-size figure is published.
- **embed_score:** **9** — one-line registration of free functions, methods, members,
  constructors, overloads (`fun<Sig>(&f)`), inheritance (`base_class<B,D>()`),
  and bidirectional `std::function` and exception conversion, all through an
  RAII value object with type-deduced `eval<T>()`; capped below 10 only by
  per-member manual registration (no reflection) and a documented
  undefined-behaviour trap — taking a non-const reference to a `shared_ptr` out
  of `eval` (`cheatsheet.md` § *Conversion Caveats*).
- **register_cpp_function:** `chai.add(chaiscript::fun(&f), "f");` — same call shape for
  free functions, member functions, data members, bound member functions and
  lambdas (`cheatsheet.md` § *Adding a Function / Method / Member*).
- **register_cpp_class:** `chai.add(chaiscript::user_type<T>(), "T")` +
  `constructor<T(Args...)>()` + one `fun(&T::member)` per member.
  **Overloads:** `fun<Ret(A,B)>(&overloaded)` (preferred) or a `static_cast`.
  **Inheritance:** `base_class<Base, Derived>()`, declared per edge — every
  relationship in a multi-level graph must be registered explicitly.
  `chaiscript::utility::add_class<T>(module, "T", {ctors}, {funcs})` bundles the
  three calls (`include/chaiscript/utility/utility.hpp:46`).
- **exceptions_across_boundary:** **both directions.** Script errors surface as
  `chaiscript::exception::eval_error` (derived from `std::runtime_error`);
  C++ exceptions propagate into script; a script `throw` is routed to a C++
  `catch` via `chaiscript::exception_specification<...>` listing the types to
  let through (`cheatsheet.md` §§ *Catching Eval Errors*, *Catching Errors
  Thrown From Script*).
- **engine_thread_safety:** thread-safe by default — "Objects can be added and scripts
  executed from multiple threads. For each thread that executes scripts, a new
  context is created and managed by the engine"
  (`include/chaiscript/chaiscript.hpp:420`). Disable with `CHAISCRIPT_NO_THREADS`
  for speed. Caveat: a `ChaiScript` object **cannot be a global/static** unless
  built with `CHAISCRIPT_NO_THREADS` (`cheatsheet.md` § *Initializing ChaiScript*).
  CI runs a TSAN matrix on Linux and macOS (`.github/workflows/ci.yml`).
  **Exception on `develop` (checked in the source 2026-12-26):** the class inheritance added in
  2026 keeps its derived→base relation in a function-local `static std::map` without a lock
  (`Dynamic_Object::inheritance_map()`, `include/chaiscript/dispatchkit/dynamic_object.hpp`), so
  script classes with a base class are shared by all engines in the process. v6.1.0 has no class
  inheritance and is not affected.

### Minimal sample

No official example uses literally `add(int,int)`. The canonical one is the
README's "shortest complete example possible", which is the same shape
(create engine → register a C++ function → eval a script that calls it → read
the result back as a C++ value):

```cpp
/// main.cpp

#include <chaiscript/chaiscript.hpp>

double function(int i, double j)
{
  return i * j;
}

int main()
{
  chaiscript::ChaiScript chai;
  chai.add(chaiscript::fun(&function), "function");

  double d = chai.eval<double>("function(3, 4.75);");
}
```
Source: `readme.md` § *The shortest complete example possible*, at develop HEAD —
https://github.com/ChaiScript/ChaiScript/blob/develop/readme.md

The integer round-trip appears verbatim in the official test suite
(`unittests/compiled_tests.cpp:1385-1396`, *Test returning by const non-reference*):

```cpp
const int add_3(const int &i) {
  return i + 3;
}

TEST_CASE("Test returning by const non-reference") {
  chaiscript::ChaiScript_Basic chai(create_chaiscript_stdlib(), create_chaiscript_parser());
  chai.add(chaiscript::fun(&add_3), "add_3");
  auto v = chai.eval<int>("add_3(12)");
  CHECK(v == 15);
}
```

Both were confirmed to work as written — see *Local verification* below.

## Language & runtime
- **paradigms:** imperative/procedural; object-oriented (script-defined classes with
  block and open syntax, operator overloading, cloning, `method_missing`,
  `Dynamic_Object`); functional elements (first-class functions, lambdas with
  explicit capture lists, `bind` partial application, `map`/`filter`/`foldl`/`join`
  in the prelude).
- **typing:** dynamic, with **optional** parameter types and guards —
  `def myfun(x, int y) : y > 5 { ... }` — plus `set_explicit(true)` to forbid
  dynamic member creation on a class, and strong typedefs (new in 2026) for
  non-interchangeable distinct types (`cheatsheet.md` §§ *Functions*,
  *Option Explicit*, *Strong Typedefs*).
- **modern_features:** lambdas with capture, closures, partial application (`bind`),
  guard clauses, range-based `for`, `switch`, **enums** (2026, incl. `enum struct`,
  explicit values, underlying type, `to_underlying`, type-safe dispatch),
  **strong typedefs** (2026), **nested namespaces** (2026), **const variables**
  (2026), **reflection/introspection** (2026), raw strings (2026), string
  interpolation, JSON in/out, `method_missing`. No pattern matching, no
  destructuring, no user-defined generics.
- **syntax_familiarity_to_cpp:** **high** — ECMAScript-derived with C++-friendly
  affordances: braces, `def`, `Type::method` definition syntax, `var`,
  C++-style `switch` and range-`for`. The stated design goal is "Never surprise
  the C++ developer … Familiar syntax to C++ developers" (`DesignGoals.md`).
- **coroutines:** **none.** No `yield`, no coroutine keyword anywhere in the sources or
  cheatsheet. `async(f)` exists but runs the function on a real `std::thread`,
  not a coroutine. Missing coroutines was named as the single biggest pain point
  vs. sol2/Squirrel in the roadmap issue (#498, 2019-10-01).
- **suspendable_execution:** no — no way to pause and resume a running script.
- **memory_model:** **refcount** — values are `Boxed_Value` over `std::shared_ptr`;
  "Object lifetimes managed by the stack" (`DesignGoals.md`). No tracing GC, so
  reference cycles are not collected.
- **bytecode_vm:** **no** — AST tree-walking interpreter (`AST_Node::eval`), with a
  pluggable compile-time optimizer and tracer as template parameters on the
  parser (`chaiscript_basic.hpp:31`, `Optimizer_Default` / `Noop_Tracer`).
- **stdlib_richness:** prelude (`print`, `puts`, `filter`, `map`, `foldl`, `join`),
  STL containers (vector, map, string) with conversions, numeric tower, JSON
  (`from_json`/`to_json`, plus 2026's `object_from_json`/`map_to_object`/
  `object_to_map`), reflection and introspection, IO redirection, custom file
  loading. **No networking, no sockets, no filesystem API** beyond `eval_file`
  and `use` (grep of `bootstrap*.hpp` finds no socket/http/network binding).
- **modules_plugins:** `load_module()` loads dll/so modules at runtime (disableable).
  Official add-on repo **ChaiScript_Extras** (math, string, string_id modules;
  34 stars; last pushed 2026-04-17). The loadable stdlib exists but the author
  explicitly recommends against using it — it requires a build matching every
  compile option of the host project exactly.
- **web_network:** nothing in-tree. New in 2026: an **Emscripten/WebAssembly build**
  and a browser **playground** at https://chaiscript.com/playground.html, with
  `chaiscript.js`/`.wasm` auto-published to the rolling `wasm-latest` release by
  `.github/workflows/emscripten.yml`.
- **sandboxing:** **coarse but real, and newly documented.** Engine `Options`:
  `No_Load_Modules`, `No_External_Scripts` (kills `use`/`eval_file`).
  `Library_Options`: `No_Stdlib`, `No_IO`, `No_Prelude`, `No_JSON`.
  `CHAISCRIPT_MAX_CALL_DEPTH` bounds recursion (default 256; 32 on MSVC debug
  builds, because the depth check must fire before the native stack overflows —
  `chaiscript_defines.hpp:84-94`). **No instruction/step limit, no memory cap,
  no syscall isolation, no wall-clock timeout** — an untrusted script can still
  spin forever or allocate without bound. `RUN_FUZZY_TESTS` and a
  `src/libfuzzer_client.cpp` exist for AFL/libFuzzer parser fuzzing.
- **debug_tooling:** weak. A `Tracer` is a **compile-time template parameter** on the
  parser (`Noop_Tracer` by default), reachable only through the
  `ChaiScript_Basic` interface; `AST_Node::to_string()` dumps the tree. There is
  **no interactive debugger, no breakpoints, no profiler, and no script-level
  test framework**. Catch2 is vendored for the engine's own C++ tests only.
- **diagnostics_quality:** good for a tree-walker — the message carries the reason,
  the argument types actually passed, the filename and a (line, column), and
  `eval_error::detail` lists the candidate overloads that failed to match;
  `pretty_print()` renders the offending AST. Format assembled in
  `chaiscript_common.hpp:529-578`. Real messages, produced locally from current
  develop HEAD:

  ```
  Error: "Can not find appropriate '+' operator." With parameters: (const double, const string)
  Error: "Can not find object: nosuchfunc"
  ```

  (from `chai.eval("2.3 + \"String\"")` and `chai.eval("nosuchfunc(1)")`.)
- **docs_quality:** **much improved in 2026, but internally inconsistent.**
  `cheatsheet.md` is now 1,169 lines and covers engine/library options, all
  registration forms, error handling, and a full language reference including
  the new enum, strong-typedef, namespace and reflection features. There is a
  Doxygen `@mainpage` in `chaiscript.hpp`, an EBNF grammar
  (`grammar/chaiscript.ebnf`) with railroad-diagram instructions, and a live
  playground. Against that: the homepage advertises **C++14** and "MSVC2013"
  while the build requires C++20; `readme.md` tells the reader to look at
  `samples/example.cpp`, **which does not exist** in the tree; `releasenotes.md`
  is headed "Current Version: 6.1.1" while `chaiscript_defines.hpp` declares
  7.0.0; and the README's CI badges still point at Travis and AppVeyor, which
  the project left in April 2026.

## Fit
- **best_for:** C++ codebases that want script-side access to real C++ types,
  overloads, inheritance and exceptions with almost no glue code, and where the
  scripts are trusted, short-running and written by the same team.
- **weak_for:** hot loops, large scripts, untrusted input, and anything needing
  coroutines, suspendable execution or a debugger — it is an AST interpreter
  with no bytecode, no step limit and no wall-clock timeout, and the project's
  own `DesignGoals.md` sends performance-sensitive readers elsewhere: "If you
  are looking for the fastest performing scripting language and don't mind Lua,
  you might want to consider sol2."
- **notable_users:** **no verifiable commercial users found.** There is no official
  "who uses this" page, and `supporters.md` in the repo is an empty file. The
  only demonstrable users are open-source and hobby projects, the closest to
  first-party being `ChaiScript/Spiced`, the org's own tile-based game engine
  (21 stars, last pushed 2015-08-17), which the author points to as the
  reference for splitting up ChaiScript compilation. Treat any claim of major
  commercial adoption as unsupported.

## Compile warnings, compile time, header size

This was historically ChaiScript's most-cited practical complaint, and it is the
area where 2026 changed the most.

**Compile warnings — fixed, but only on `develop`.** On 2026-04-28 Jason Turner
landed "Enable warnings as errors (#694)", which put `-Werror -Wall -Wextra
-Wconversion -Wshadow -Wnon-virtual-dtor -Wold-style-cast -Wcast-align
-Wcast-qual -Wunused -Woverloaded-virtual -Wpedantic` on GCC/Clang, `/WX /W4`
plus a curated `/w1…/w4` list on MSVC, and `-Weverything` with an explicit
suppression list on Clang (`CMakeLists.txt:158-181`; dated by
`git log -S'-Werror -Wall -Wextra' -- CMakeLists.txt`). Earlier warning cleanups
are visible throughout the history (2025-02-19, Clemens Terasa, three `noexcept`
and lambda warning fixes, merged as #626). Locally verified, see below: current
`develop` produces **zero** warnings for a consumer even under the project's own
strict flag set, whereas the released 6.1.0 that vcpkg and Conan ship still
produces warnings on a modern compiler.

**Compile time — a long-standing, acknowledged cost with no structural fix.**
The author's own pinned forum answer (Jason Turner, 2015-07-22) opens: "This is
by far the biggest comment I get from users," and explains it as inherent:
"ChaiScript is a header-only library. This means that every time you compile a
project using it you are compiling an entire scripting language and all of its
supporting libraries… Most of ChaiScript is lots and lots of C++ template
magic." He states the policy that "any increase in build times is considered a
regression" and recommends splitting the build into three translation units
(the engine object, the stdlib, the application's bindings), demonstrated in the
Spiced engine; he reports 28 s to build all of Spiced and 16 s for the bindings
file alone on a 7-core machine (gcc 4.8.4, debug). A user in the same thread
reports 40–45 s for a small example and calls it the difference between "almost
instant feedback" and "just long enough to lose your train of thought."
*(All figures author- and user-reported, unverified; and the thread survives only
in the Internet Archive — the forum itself is offline.)* `releasenotes.md`
records repeated compile-time and compile-size work across 5.x and 6.0.0, but
nothing in the 2026 burst targets build time.

**Header size:** 52 headers, 808 KB, 18,846 lines under `include/`, of which
`chaiscript_parser.hpp` (106 KB) and `chaiscript_eval.hpp` (87 KB) dominate.

### Local verification (reproducible; not a performance benchmark)
Toolchain: g++ (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, Linux x86-64,
run 2026-09-06 against the cloned tree. Test program: the README example shape
with `int add(int,int)` registered, evaluated, and read back.

- `develop` HEAD, `-std=c++20 -Wall -Wextra` → **0 warnings**.
- `develop` HEAD, `-std=c++20` plus the project's own strict set
  (`-Wconversion -Wshadow -Wnon-virtual-dtor -Wold-style-cast -Wcast-align
  -Wcast-qual -Wunused -Woverloaded-virtual -Wpedantic`) → **0 warnings**.
- Tag `v6.1.0` (what vcpkg/Conan ship), `-std=c++17 -Wall -Wextra` →
  **1 warning** (`-Wdangling-reference` in `chaiscript_eval.hpp:530`).
- Tag `v6.1.0`, `-std=c++20 -Wall -Wextra` → **5 warnings**: deprecated
  `std::is_pod` ×2, deprecated implicit `this` capture via `[=]` ×2
  (fixed upstream by #495, listed in the unreleased 6.1.1 notes), and the
  dangling reference.
- Single-TU compile of that program against `develop`: ~30 s wall clock.
  Reported only as context for the build-time discussion above; one machine, one
  compiler, no comparison drawn.

Both official examples ran correctly: `add(3, 4)` returned 7 to C++.

## Delta since 2023-01

**Short version: it was dead, and in April 2026 the original author came back
and cleared the backlog with a bot — but has still not tagged a release.**

**2023 → early 2026: effectively dead.** `develop` took 7 commits in 2023
(typo fixes to the cheatsheet, `.gitignore`, and one substantive change —
"Add C++20 support", FellowTraveler, 2023-06-18, which set
`CMAKE_CXX_STANDARD 20`), **1 commit in 2024** (a merge), and 6 in 2025
(three `noexcept`/lambda warning fixes by Clemens Terasa in February, a Catch2
bump to v2.13.9 in July). Almost all of these were merged by **Rob Loach**, who
held commit access but was acting as a caretaker, not a developer. The year
2022 saw **zero** commits.

**The "unmaintained" claim was accurate — and it predates 2023.** Jason Turner
said it himself on 2020-08-03 in issue #532 ("Is ChaiScript alive?"):

> "Correct, I'm not actively maintaining this, but @RobLoach has commit access.
> The C++17 work on develop could probably be merged into master at some point.
> I last interest after 10+ years of working on it followed by 2+ years of
> waiting for compilers to support C++17 features."

A contributor's 2022-10-07 assessment in #602 ("The project still alive?") was
"the project is currently only in maintenance mode." So a 2023 source calling it
unmaintained was reporting the maintainer's own position, not speculating.

**April 2026: revival.** 53 commits landed in April and 7 more on 2026-05-02;
73 issues were closed and 47 pull requests merged across those two months.
Jason Turner returned — merged the PRs and, closing the
2019 roadmap issue #498 on 2026-04-13, wrote:

> "closing issue, I'm actively trying to catch up on things right now."

**Maintainership did not change hands.** Jason Turner (`lefticus`) remains the
owner and is again the one merging; Rob Loach retains commit access and is still
contributing (#695, 2026-04-28). No new maintainer or organisation took over.

**The work is largely bot-authored.** 45 of the 60 commits in 2026 are authored
by **`leftibot`** — `(e-mail address removed)`, i.e. an account on Jason Turner's
own EmptyCrate domain — in a distinctive one-issue-per-PR pattern
("Fix #NNN: …", #637–#701) that reads as an AI coding agent driven through the
issue backlog, with Turner reviewing and merging. The issues closed are very old
(#12, #17, #19, #61, #116, #146, #201, #256, #284), which is what a backlog
sweep looks like. The project has published no statement about how this work was
produced; the inference is from the commit authorship and cadence, not from an
announcement.

**What actually landed (all 2026-04 → 2026-05):**
- *Language:* enums, incl. `enum struct`, explicit values, underlying types,
  `to_underlying`, comparison, `switch` integration (#19) · strong typedefs
  (#677) · nested namespaces (#552) · `const` variables (#17) · class
  inheritance (#201) · raw strings, avoiding `instring_eval` (#284) ·
  assignment expressions in `return` (#473) · `[]` overloading on
  `Dynamic_Object` subtypes (#398).
- *C++ API:* `fun<Signature>(&overloaded)` for overload disambiguation (#612) ·
  `std::vector` of non-copyable types such as `unique_ptr` (#524) ·
  `shared_ptr` arguments through `std::function` callbacks (#493) ·
  `std::string_view` assignment (#458) · nested vector conversions (#374) ·
  conversions filled out for all POD types (#459) · `find()` for associative
  containers (#470) · a `set_file_reader` callback for custom file loading
  (#116) · a switch to bypass registration of built-in functions (#146) ·
  IO redirection for `print`/`cout` (#571).
- *Correctness:* fixes for a stack overflow on recursive user-defined operators
  (#633), a dangling-pointer segfault in `async` results (#635), dangling map
  keys pushed into vectors (#594), a strict-weak-ordering violation in
  `function_less_than` (#625), objects compared after destruction in `switch`
  with type conversion (#421), threads outliving the engine (#655), silently
  swallowed exceptions (#61), and a divide-by-zero check for `%=` (#634).
- *Infrastructure:* migration from Travis/AppVeyor to **GitHub Actions** (#615)
  with Linux/macOS/Windows × Debug/Release × threads-on/off, plus ASAN, UBSAN
  and TSAN matrices · TSAN builds fixed to actually use threads (#666) ·
  `-Werror` and MSVC `/WX` enabled (#694) · clang-format enforced in CI (#690)
  with an auto-formatting bot · an **Emscripten/WebAssembly build** (#472) with
  a rolling `wasm-latest` release, WASM exception support (#678) and embind
  bindings for `get_state`/`set_state` (#693) · a **browser playground** on
  chaiscript.com · Windows build repairs (#660) · C++20 build failures from
  stray forward declarations removed (#607).
- *Docs:* the cheatsheet roughly doubled — reflection and introspection (#12),
  class documentation (#591), the `add`/`add_global`/`set_global` distinction
  (#554) — plus an EBNF grammar with railroad diagrams (#628). The website repo
  `chaiscript.github.io` was pushed the same day as the code (2026-05-02).

**No fork became the de-facto continuation.** A stars-sorted search for
repositories named `chaiscript` puts the upstream repo at 3,126 stars and the
next entry at 34 — `ChaiScript/ChaiScript_Extras`, which is the same
organisation's own bindings repo. Every other hit is a language-mode, editor
plugin, third-party binding or a stale experiment; the highest non-official
project is `jdavidberger/chaiScriptPlugin` at 12 stars, untouched since 2016.
No community fork, no rename, no successor.

**No licence or governance change.** BSD-3-Clause throughout
(`LICENSE`, unchanged). Still a single-owner project under the ChaiScript org.
The README still carries a Patreon banner for `lefticus`.

**The thing that has not changed — and it is the important one.** There has been
**no tagged release since v6.1.0 on 2018-05-29**. `develop` is now **307 commits
ahead of the v6.1.0 tag** and 91 ahead of `master`, which itself has not been
touched since 2021-05-24. The in-tree version constants have read **7.0.0** since
roughly 2019 (`chaiscript_defines.hpp:101-103`), a 7.0.0 that has never shipped,
while `releasenotes.md` is still headed "Current Version: 6.1.1". The practical
consequence: **anyone installing ChaiScript through vcpkg or Conan today gets the
2018 code and none of the 2026 work** — no enums, no strong typedefs, no
namespaces, no warning cleanup, no C++20 fixes. Closing the "Version on vcpkg is
quite old" issue (#620) on 2026-04-11, Turner wrote:

> "I'm going to close this, since it just requires tagging a new release and
> I'll do that in the near future."

Eight months later, as of 2026-12-26, no tag has been cut; issue #708 "Please make a release"
(2026-09-28) is open without an answer from the maintainer. The only artefact
published since 2018 is the automated `wasm-latest` prerelease.

**After the revival: silence again on `develop`.** It has had no commit since 2026-05-02. The one
sign of life is on the maintenance branch: on 2026-10-04 Rob Loach merged "Fix configure failure
with CMake 4" (#710) into `release-6.x`. No release was tagged from it. New issues keep coming
(#705 to #711, 2026-09-23 to 2026-10-04): among them a hang on cyclic class inheritance (#705)
and the process-global inheritance registry (#706), both open without a visible
maintainer reply. (#705, #706 and #707 were filed by Florian Thake, who maintains this comparison
and TeaScript. The statement about the registry was checked in ChaiScript's source code, the hang was
not reproduced for this record.)

**Conflict with prior belief.** Going in, the expectation
was that ChaiScript remained unmaintained. That was true through 2025 and is no
longer true: there is a substantial, author-led 2026 revival. But the revival is
almost eight months stale as of 2026-12-26 and has not produced a release, so
"unmaintained" and "actively developed" both mislead. The accurate statement is:
*revived in April 2026 by its original author after four dormant years, with a
large body of unreleased improvements sitting on `develop` and package managers
still distributing the 2018 release.*

## Sources
- https://api.github.com/repos/ChaiScript/ChaiScript — retrieved 2026-09-06 — supports: stars (3126), forks (365), watchers (112), open issues (73), default branch `develop`, created_at, pushed_at, not archived, homepage
- https://github.com/ChaiScript/ChaiScript (git clone of `develop`, HEAD f635b51, taken 2026-09-06) — supports: last_commit, per-year and per-month commit counts, all 2023–2026 commit messages and authors, header count/size/LOC, CMake flags, C++ standard, version constants, 307-commits-ahead figure, `master` staleness, first commit 2009-05-25
- https://api.github.com/repos/ChaiScript/ChaiScript/releases?per_page=100 — retrieved 2026-09-06 — supports: latest_release v6.1.0 (2018-05-29), full release list, `wasm-latest` prerelease (2026-05-02, author github-actions[bot], asset sizes)
- https://github.com/ChaiScript/ChaiScript/blob/develop/readme.md — retrieved 2026-09-06 — supports: minimal sample, header-only claim, C++17 statement, vcpkg instructions, stale Travis/AppVeyor badges, missing `samples/example.cpp`
- https://github.com/ChaiScript/ChaiScript/blob/develop/cheatsheet.md — retrieved 2026-09-06 — supports: registration forms, overloads, `base_class`, sandboxing options, error handling, typing, lambdas, guards, enums, strong typedefs, Option Explicit, conversion caveats
- https://github.com/ChaiScript/ChaiScript/blob/develop/DesignGoals.md — retrieved 2026-09-06 — supports: design goals, refcount/stack lifetime, the project's own sol2 recommendation for performance
- https://github.com/ChaiScript/ChaiScript/blob/develop/CMakeLists.txt — retrieved 2026-09-06 — supports: `CMAKE_CXX_STANDARD 20`, warning flags, `-Werror`, build options (MULTITHREAD_SUPPORT_ENABLED, DYNLOAD_ENABLED, RUN_FUZZY_TESTS)
- https://github.com/ChaiScript/ChaiScript/blob/develop/releasenotes.md — retrieved 2026-09-06 — supports: "Current Version: 6.1.1", unreleased 6.1.1 change list, historical compile-time/size work
- https://github.com/ChaiScript/ChaiScript/blob/develop/include/chaiscript/chaiscript_defines.hpp — retrieved 2026-09-06 — supports: version 7.0.0, `CHAISCRIPT_MAX_CALL_DEPTH` 256/32
- https://github.com/ChaiScript/ChaiScript/blob/develop/include/chaiscript/chaiscript.hpp — retrieved 2026-09-06 — supports: threading model documentation, Doxygen mainpage
- https://github.com/ChaiScript/ChaiScript/blob/develop/include/chaiscript/language/chaiscript_common.hpp — retrieved 2026-09-06 — supports: `eval_error` structure and message format
- https://github.com/ChaiScript/ChaiScript/blob/develop/unittests/compiled_tests.cpp — retrieved 2026-09-06 — supports: the official int round-trip test example
- https://github.com/ChaiScript/ChaiScript/blob/develop/.github/workflows/ci.yml and emscripten.yml — retrieved 2026-09-06 — supports: GitHub Actions matrices, ASAN/UBSAN/TSAN, WASM build and auto-publish
- https://github.com/ChaiScript/ChaiScript/issues/532 — retrieved 2026-09-06 — supports: Jason Turner's 2020-08-03 "I'm not actively maintaining this" statement; Rob Loach's commit access
- https://github.com/ChaiScript/ChaiScript/issues/602 — retrieved 2026-09-06 — supports: 2022 "maintenance mode" assessment; Rob Loach's caretaker role
- https://github.com/ChaiScript/ChaiScript/issues/498 — retrieved 2026-09-06 — supports: Jason Turner's 2026-04-13 "actively trying to catch up on things right now"; the 2019 coroutines pain-point comment
- https://github.com/ChaiScript/ChaiScript/issues/620 — retrieved 2026-09-06 — supports: Jason Turner's 2026-04-11 "it just requires tagging a new release and I'll do that in the near future"; the outdated-vcpkg complaint
- https://api.github.com/search/issues (repo:ChaiScript/ChaiScript, closed/merged 2026-04-01..2026-05-31) — retrieved 2026-09-06 — supports: 73 issues closed, 47 PRs merged, 63 open issues
- https://api.github.com/search/repositories?q=chaiscript+in:name&sort=stars — retrieved 2026-09-06 — supports: no fork became the de-facto continuation; ChaiScript_Extras and website repo activity dates
- https://raw.githubusercontent.com/microsoft/vcpkg/master/ports/chaiscript/vcpkg.json — retrieved 2026-09-06 — supports: vcpkg ships 6.1.0 (port-version 3)
- https://raw.githubusercontent.com/conan-io/conan-center-index/master/recipes/chaiscript/config.yml — retrieved 2026-09-06 — supports: Conan Center ships only 6.1.0
- https://chaiscript.com/ — retrieved 2026-09-06 — supports: stale C++14/MSVC2013 claims, "stable releases since 2009", thread-safety and BSD claims, Playground/Grammar nav
- https://chaiscript.com/playground.html — retrieved 2026-09-06 — supports: live WebAssembly playground exists
- https://chaiscript.com/support.html — retrieved 2026-09-06 — supports: support routed to GitHub Issues and StackOverflow
- http://web.archive.org/web/20190915002451/http://discourse.chaiscript.com:80/t/slow-build-times/94 — retrieved 2026-09-06 — supports: Jason Turner's pinned build-time explanation and mitigation advice; the 28 s/16 s Spiced figures; the user-reported 40–45 s (all vendor-/user-reported, unverified)
- https://raw.githubusercontent.com/ChaiScript/ChaiScript_Extras/master/README.md — retrieved 2026-09-06 — supports: official add-on modules (math, string, string_id)
- Local build verification, 2026-09-06, g++ 13.3.0 (Ubuntu 24.04), against the cloned tree at develop HEAD and tag v6.1.0 — supports: warning counts, the two real error messages, the working official examples
- harvest of https://github.com/ChaiScript/ChaiScript, `git ls-remote --heads`, and its issue list — retrieved 2026-12-26 — supports: last_commit unchanged (f635b51), stars, forks, no new tag, issues #705–#711
- https://github.com/ChaiScript/ChaiScript/pull/710 and /commits/release-6.x.atom — retrieved 2026-12-26 — supports: the CMake 4 fix merged into `release-6.x` on 2026-10-04, its first commit since 2022-11
- `git clone --bare --filter=tree:0 --shallow-since=2026-01-01 -b develop` — 2026-12-26 — supports: the `Co-Authored-By: Claude` trailers
- https://raw.githubusercontent.com/ChaiScript/ChaiScript/develop/include/chaiscript/dispatchkit/dynamic_object.hpp — retrieved 2026-12-26 — supports: the static, unsynchronised inheritance map
- vcpkg.json and Conan config.yml (URLs as above) — retrieved 2026-12-26 — supports: both still ship 6.1.0

## Unverified
- **Whether `leftibot` is an AI coding agent, and which one.** The evidence is
  circumstantial but strong: 45 of 60 commits in 2026, an account on the
  maintainer's own `emptycrate.com` domain, a rigid one-issue-per-PR title
  format, and 47 PRs merged in three weeks against a backlog untouched for four
  years. No project statement, README note, or issue comment explains the
  account. Searched the repo, the release notes, the website and the issue
  threads; found nothing. *(Resolved 2026-12-26 from the commit messages: 41 of the commits on
  `develop` since 2026-01-01 carry a `Co-Authored-By: Claude Opus 4.6` or `4.7` trailer, so it is
  an AI coding agent.)*
- **Whether a 7.0.0 release is actually imminent.** The only signal is Turner's
  2026-04-11 "in the near future" in #620. No milestone, no release branch, no
  release-tracking issue exists, and nothing has landed since 2026-05-02. This
  materially changes the choice: the difference between "use vcpkg" and "vendor
  the develop branch yourself" is the entire 2026 feature set.
- **Binary/footprint size of an embedded engine.** No official figure is
  published. The WASM artefact sizes are the only measured numbers available and
  are not comparable to a native static link.
- **Any commercial or large-scale production user.** No official user list;
  `supporters.md` is empty; searches surfaced only hobby and open-source
  projects. Absence of evidence here is worth stating plainly rather than
  filling in.
- **Runtime performance.** Deliberately not gathered, per brief rule 3. The only
  published positioning claim is the project's own `DesignGoals.md` pointer to
  sol2 for "the fastest performing scripting language", and its stated goal of
  performing "well enough to not get in the way" — both vendor-reported,
  unverified.
