# sol2

**Status:** dormant (computed as of 2026-12-26) · **Embed score:** 9 · [Overview](../README.md) · [Method](../METHOD.md)

- **id:** sol2
- **kind:** binding
- **homepage:** https://sol2.readthedocs.io/
- **repo:** https://github.com/ThePhD/sol2
- **license:** MIT
- **first_release:** 2016 (repo created 2016-01-07; sol2 is ThePhD's reboot of Rapptz's earlier `sol`, per the project's own `origin.rst`)
- **latest_release:** v3.5.0 (2025-02-25)
- **last_commit:** 2025-03-07
- **releases_last_24mo:** 1
- **status:** **dormant** — measured 2026-12-26 against a last commit of 2025-03-07 on the default branch `develop` (21 months; becomes `dead` on 2027-03-07 without a new commit). The `main` branch has the identical last-commit timestamp, so no work has moved elsewhere in the repo.
- **community:** 5,196 stars / 624 forks (observed 2026-12-26); 134 watchers / **308 open issues** (GitHub API, 2026-09-07). The repo is *not* archived and the author has not declared it unmaintained — it simply stopped. Issue traffic continues (five new issues between 2026-10-07 and 2026-12-02; newest Lua-5.5 issue filed 2026-02-26), but nothing has been merged since 2025-03-07.

> **Scope note.** sol2 ships **no engine**. It is a header-only C++17 layer over a Lua you supply and build yourself (reference Lua 5.1–5.4, LuaJIT 2.0+, MoonJIT). Everything in `lua.md` about the VM, GC, stdlib and sandbox primitives applies unchanged; this record scores only the C++ layer and its own maintenance risk.

## C++ integration
- **api_style:** **modern-C++** — `sol::state` is an RAII owner of a `lua_State*`; values move across the boundary by template deduction (`lua["x"] = 5`, `int y = lua["x"]`); functions, lambdas, member function pointers and `std::function` are all registerable; the Lua C stack is never touched by the caller. sol2's own README calls it "a Simple API that completely abstracts away the C stack API".
- **cpp_standard_required:** **C++17** ("sol2 makes use of C++17 features. GCC 7.x.x and Clang 3.9.x ... or higher"). Officially CI-tested on GCC 7+, Clang 3.9+, VS2017 (VC++ 15.0)+.
- **distribution:** **header-only** — either the modular `include/sol/` tree (114 headers, 31,342 lines / ~1.10 MB, counted from a clone of `develop` on 2026-09-07) or a generated single header. `single/single.py` regenerates it; running it on 2026-09-07 produced `sol.hpp` at **29,260 lines / 984,509 bytes**. Note the prebuilt single header is **no longer committed** to `develop` (only `single/single.py` and a CMake target are there), although `getting-started.rst` still links to `single/include/sol/sol.hpp` in the repo — a stale doc link.
- **packaging:** vcpkg (`sol2` port, version **3.5.0**, port-version 1), Conan Center (`sol2`, newest recipe **3.5.0**), CMake (`find_package`/`add_subdirectory`, `sol2_single_header` target), Meson (`meson.build` + `subprojects/`), pkg-config (`sol2.pc.in`), or drag-and-drop of the single header. You must supply Lua separately in every case.
- **footprint:** source only (984,509 B single header). No binary-size figure is published; the compiled cost is whatever the instantiated templates cost, and heavy template instantiation is the known price of the design (the project's own docs page is titled "Compile Fast, Run Faster" in a talk, but publishes no numbers).
- **embed_score:** **9** — registering a C++ callable is one line (`lua.set_function("add", [](int a, int b){ return a + b; })`), reading a result back is one line (`int r = lua["result"];`), classes with overloads and inheritance register declaratively via `new_usertype`, and a competent C++ dev is productive in minutes; what keeps it off 10 is that it ships no engine and hard-caps the engines it accepts — an `#error` for any Lua newer than 5.4 (see below), so the very first thing a new user must get right is a Lua version constraint that the library will not negotiate.
- **register_cpp_function:** `lua["my_func"] = my_function;` / `lua.set("my_func", my_function);` / `lua.set_function("my_func", my_function);` — three equivalent spellings, per the official tutorial example. Free functions, lambdas (capturing included), member function pointers and member *variable* pointers all work; overloads are built with `sol::overload(...)`; function templates must be instantiated explicitly before binding ("Function templates ... cannot be registered because they do not exist until you instantiate them in C++").
- **register_cpp_class:** `lua.new_usertype<T>("T", "member", &T::member, ...)` — **yes, with overloads** (`sol::overload`) **and inheritance** (`sol::base_classes`/`sol::bases<...>`). The README's own second snippet registers a struct and round-trips a field in five lines. sol2 also supports types used from Lua *without* registering them at all, `std::unique_ptr`/`std::shared_ptr` ownership, and container types (`std::map`, `std::vector`, C arrays) as first-class Lua values.
- **exceptions_across_boundary:** **yes, by design, with documented caveats.** sol2 wraps every bound function in a trampoline that catches C++ exceptions and turns them into Lua errors; `sol::protected_function` turns Lua errors back into a checked C++ result, and `sol::exception_handler_function` lets the host format exceptions escaping bound functions. `#define SOL_NO_EXCEPTIONS` disables all of it (and with it `protected_function`'s ability to catch C++ errors). The documented caveat is engine-dependent: "LuaJIT's exception promises are flaky at best on x64 (64-bit) platforms, and entirely terrible on non-x64 (32-bit, ARM, etc.) platforms" — sol2's trampolines protect functions bound *through sol2*, but "If you stray outside the realm of sol's protection, however... Good luck."
- **engine_thread_safety:** **none added; N states in N threads is the documented pattern.** Verbatim: "Lua has no thread safety. sol does not force thread safety bottlenecks anywhere. Treat access and object handling like you were dealing with a raw `int` reference (`int&`) (no safety or order guarantees whatsoever)." The recommendation is one `sol::state` per C++ thread with serialization at the boundaries; `lua_xmove`-based constructors and the `sol::main_*` reference types exist for moving values between states/threads.

### Minimal sample
sol2 ships complete, compilable tutorial programs in `examples/source/tutorials/`, and the documentation `literalinclude`s them, so the snippets in the docs *are* the compiled examples. The closest official program to the required shape — create engine → register a C++ function → run a script that calls it → read the result back into C++ — is `writing_functions.cpp`, quoted here in full and verbatim (https://github.com/ThePhD/sol2/blob/develop/examples/source/tutorials/writing_functions.cpp, included in the docs as https://sol2.readthedocs.io/en/latest/tutorial/functions.html, retrieved 2026-09-07):

```cpp
#define SOL_ALL_SAFETIES_ON 1
#include <sol/sol.hpp>

std::string my_function(int D_count, std::string original) {
	// Create a string with the letter 'D' "D_count" times,
	// append it to 'original'
	return original + std::string(D_count, 'D');
}

int main() {

	sol::state lua;

	lua["my_func"] = my_function;             // way 1
	lua.set("my_func", my_function);          // way 2
	lua.set_function("my_func", my_function); // way 3

	// This function is now accessible as 'my_func' in
	// lua scripts / code run on this state:
	lua.script("some_str = my_func(1, 'Da')");

	// Read out the global variable we stored in 'some_str' in
	// the quick lua code we just executed
	std::string some_str = lua["some_str"];
	SOL_ASSERT(some_str == "DaD");

	return 0;
}
```

That is the whole program: nine lines of body, no stack indices, no metatables, no `lua_CFunction` signature. The exact `add(int,int)` signature does not appear in that shape in the official examples (the tutorial's `functions_easy.cpp` uses `add`-like arithmetic only in the *other* direction, calling a Lua-defined `g(a,b)` from C++ via `int is_three = lua["g"](1, 2);`). For calibration against the other records, the `add(int,int)` form written from the same documented API is:

```cpp
// NOT an official snippet — adapted for this record from the API used in
// writing_functions.cpp above. Compiled clean with
// g++ -std=c++17 -fsyntax-only -Isol2/include -Ilua-5.4.8/src  (2026-09-07)
#define SOL_ALL_SAFETIES_ON 1
#include <sol/sol.hpp>
int main() {
	sol::state lua;
	lua.open_libraries(sol::lib::base);
	lua.set_function("add", [](int a, int b) { return a + b; });
	lua.script("result = add(2, 3)");
	int result = lua["result"];
	return result == 5 ? 0 : 1;
}
```

Compare with the equivalent hand-written Lua C API program in `lua.md`: same task, no stack discipline, no `lua_CFunction` arity protocol, no `-1` indices.

## Language & runtime
The language is Lua — see `lua.md` for paradigms, typing, syntax, coroutines, memory model, bytecode VM, stdlib and networking. What sol2 changes at the C++ seam:

- **paradigms:** unchanged (Lua's).
- **typing:** unchanged (dynamic Lua), but C++-side types are deduced statically at the binding site.
- **modern_features:** unchanged in the script language. On the C++ side sol2 adds `sol::optional<T>` (including reference-carrying), `std::variant` support, `sol::overload`, `sol::as_table`, customization points for pushing/getting user types, and `operator[]` proxies with `exists()`-style checking.
- **syntax_familiarity_to_cpp:** unchanged (low — it is Lua).
- **coroutines:** `sol::coroutine` / `sol::thread` wrap Lua's coroutines with a C++ call syntax; the docs warn the concurrency is still cooperative ("**unconfirmed and likely untrue, do not gamble on this**" about parallelism).
- **suspendable_execution:** as Lua. sol2 adds no scheduler.
- **memory_model:** as Lua (GC). sol2 adds RAII lifetime for the *state* and for references (`sol::reference` and derivatives hold registry references and release them in their destructors), plus `std::unique_ptr`/`std::shared_ptr` ownership transfer into Lua userdata.
- **bytecode_vm:** as Lua (register VM). sol2 exposes `sol::bytecode` / `dump` for precompiled chunks.
- **stdlib_richness:** as Lua; `lua.open_libraries(sol::lib::base, sol::lib::package, ...)` selects which standard libraries to open.
- **modules_plugins:** as Lua (`require`); sol2 documents a cross-platform "require DLL" example.
- **web_network:** none — as Lua.
- **sandboxing:** sol2 exposes Lua's primitives with a C++ face — `sol::environment` (per-chunk `_ENV`, the basis of the community's sol2 sandboxing write-ups), selective library opening, and an allocation-limit example (`examples/source/allocation_limit.cpp`) showing a custom allocator that caps memory. **What sol2 adds is ergonomics, not isolation**: it is in-process, in the host's address space, with the host's privileges, exactly like reference Lua. Its own `SOL_ALL_SAFETIES_ON` / `SOL_SAFE_*` defines are about *not crashing on bad script input* (nil userdata, wrong argument types), not about containing hostile scripts — "sol was designed to be correct and fast, and in the pursuit of both uses the regular `lua_to{x}` functions of Lua rather than the checking versions ... The API defaults to paranoidly-safe alternatives if you have a `#define SOL_ALL_SAFETIES_ON`". Note the default: **safety checks are off unless you define them**, "even in debug mode".
- **debug_tooling:** none of its own. Lua's `debug` library, third-party debuggers, and the host's C++ debugger (sol2 ships `sol2.natvis` for MSVC visualisation of its types).
- **diagnostics_quality:** two very different faces. *Runtime*: good — `sol::protected_function` returns an error object carrying Lua's message, and the exception handler hook lets the host format C++ exception text into the Lua error. *Compile time*: this is sol2's well-known weak point; a mis-bound type produces deep template instantiation errors. The library's own defence is a documented `#error` for the one thing it can detect cheaply, e.g. `#error "unsupported Lua version (i.e. not Lua 5.1, 5.2, 5.3, or 5.4)"`.
- **docs_quality:** **high** — a full Sphinx site (tutorial, per-API reference, safety/config, exceptions, threading, containers, performance, origin), with tutorial code `literalinclude`d from real compiled examples rather than retyped. Rot is visible at the edges: the ReadTheDocs "latest" build is stamped *sol 3.2.3* in places, and `getting-started.rst` still points at a `single/include/sol/sol.hpp` that is no longer committed.

## Fit
- **best_for:** a C++17 host that wants Lua with a genuinely modern binding — one-line function registration, declarative class registration, container and smart-pointer round-tripping — and that can pin its Lua to **5.4 or older** and accept a currently-dormant third-party dependency.
- **weak_for:** anyone who needs Lua 5.5 (it does not compile at all), anyone who cannot vendor and patch a 30,000-line header dependency themselves, and anyone who needs the *engine* vendor and the *binding* vendor to be the same party with the same support lifetime.
- **notable_users:** **MAME** — the emulator vendors sol2 at `3rdparty/sol2` in `mamedev/mame` master (verified 2026-09-07) and, per sol2's own docs, "switched from using LuaBridge to sol2". sol2's `mentions.rst` also names **Perforce**, **OpenMPT**, and HPC research use. (Treat the non-MAME entries as vendor-reported: the page is the author's own collection of mentions and its links are mostly 2016–2018 tweets and blog posts.)

## Delta since 2023-01
The single most consequential change in the Lua-for-C++ story since 2023, and it is not a feature.

- **Release cadence collapsed.** In the whole window there has been **one** release: **v3.5.0 on 2025-02-25** (the previous one, v3.3.1, predates the window at 2022-06-25 — so a 32-month gap, and no `v3.4.x` line ever existed; the tag list goes v3.3.1 → v3.5.0). Caveat per the harvesting note: the release feed's `<updated>` is the entry's last edit, so 2025-02-25 is an upper-bound-ish date for v3.5.0's publication, not a certified publish date.
- **Development stopped on 2025-03-07.** Last commit on `develop` (and `main`): 2025-03-07T21:01:35Z, by ThePhD. By the status rule, measured on 2026-09-07, that is **dormant** (18 months) — not dead, but 6 months from it. The repo is not archived and carries no notice; there is no public statement of hand-over, hiatus or successor that this research could find.
- **v4.0.0-alpha remains an alpha from 2021-03-06.** It has not moved in the window; the shipped line is still 3.x.
- **sol2 does not support Lua 5.5, and the failure is a hard compile error.** Reference Lua 5.5 released 2025-12-22 (see `lua.md`) with `LUA_VERSION_NUM == 505`. sol2 v3.5.0 contains, in `include/sol/compatibility/compat-5.3.h`:

  ```c
  /* other Lua versions */
  #if !defined(LUA_VERSION_NUM) || LUA_VERSION_NUM < 501 || LUA_VERSION_NUM > 504
  #  error "unsupported Lua version (i.e. not Lua 5.1, 5.2, 5.3, or 5.4)"
  #endif /* other Lua versions except 5.1, 5.2, 5.3, and 5.4 */
  ```

  **Reproduced 2026-09-07** on this machine (g++ 13.3.0, Ubuntu 24.04), compiling the minimal sample above against headers from the official `lua-5.5.1.tar.gz`:

  ```
  sol2/include/sol/compatibility/compat-5.3.h:410:4: error: #error "unsupported Lua version (i.e. not Lua 5.1, 5.2, 5.3, or 5.4)"
  ```

  The same file compiles cleanly against `lua-5.4.8` headers. Beyond the guard, the break is real and not merely a version check: Lua 5.5 changed `lua_newstate` to `lua_State *(lua_newstate)(lua_Alloc f, void *ud, unsigned seed)` (three parameters), while sol2's `state.hpp:42` calls `lua_newstate(alfunc, alpointer)` with two.
- **The fix exists but is unmerged.** Issue **#1721 "Support Lua 5.5"** was opened 2025-07-17 and is **open**; PR **#1723 "Add lua 5.5 support"** was opened 2025-07-21, last touched 2026-10-12, and is **open and unmerged** (state re-checked 2026-12-26; users report that the patch works for them); a further issue **#1747 "Issues with Lua 5.5"** was filed 2026-02-26 and is open. Downstream is already tripping over it: Microsoft vcpkg issue **#49587 "[sol2] Incompatible with lua 5.5"** (2026-01-25, now closed) reports exactly this — "sol2-3.5.0 only supports lua 5.4".
- **Packaging still tracks 3.5.0** in both vcpkg (3.5.0, port-version 1) and Conan Center (newest recipe 3.5.0) as of 2026-12-26 — i.e. the distribution channels are current with upstream, because upstream has not moved.
- **What this means for the "modern C++ Lua binding" claim.** sol2's *API* is unchanged and still excellent. Its *risk profile* changed completely inside this window: the ecosystem's default answer for "Lua from modern C++" is a third-party, single-maintainer header library that has been silent for 21 months (2026-12-26) and cannot compile against the engine's current major version — while the engine itself (`lua.md`) has closed the 5.4 line ("There will be no further releases of Lua 5.4"). A team adopting sol2 in 2026 is choosing to sit on Lua 5.4 indefinitely, or to carry patches.
- **The users have noticed.** Issue #1750 "[question] is there a fork of this?" (2026-04-10) has no answer from the author; the reply there and issue #1754 "Active alternative look here" (2026-04-24) are LuaBridge3's maintainer pointing at his own project (see `luabridge3.md`).

## Related: Pluto
Pluto (https://github.com/PlutoLang/Pluto) is a **superset of Lua 5.5** that keeps the ordinary Lua C API, so it embeds the way Lua does.

- **status: maintained** — last commit on `main` 2026-12-16 (measured 2026-12-26); active releases throughout the window (0.11.0 2025-05-24, 0.12.0 2025-09-10, 0.12.2 2025-12-29, 0.13.0 2026-06-09, 0.13.2 2026-10-16, 0.13.3 2026-11-11, 0.14.0 2026-12-10).
- **licence: MIT** (`LICENSE`: "MIT License. Copyright (C) 2022-2025 PlutoLang.org, Ryan Starrett, Sainan. Copyright (C) 1994-2024 Lua.org, PUC-Rio.").
- **latest_release: 0.14.0 (2026-12-10)** — mostly standard library (compression, sockets, FFI, canvas), an ESM wrapper for the Emscripten build and `PLUTO_SAFE_DEBUG_LIB` for integrators; no change to the C API relationship. 705 stars (2026-12-26); 41 forks / 24 open issues (2026-09-07).
- What it is: "Pluto is a unique dialect of Lua with a focus on general-purpose programming" — switch statements, compound operators, ternaries, an enlarged standard library, and it "actively rebases with Lua's main repository ... Initially starting on Lua 5.4, Pluto has successfully performed a gradual rebase onto Lua 5.5". It is Lua-5.5-bytecode-compatible for most features, with new keywords as the documented compatibility hazard (a "Compatibility Mode" exists for that).
- **Does sol2 work with it? No — verified, not inferred.** Pluto's `src/lua.h` sets `LUA_VERSION_MAJOR_N 5` / `LUA_VERSION_MINOR_N 5`, i.e. `LUA_VERSION_NUM == 505`, so sol2 hits the same `#error` as reference 5.5. Compiled 2026-09-07 against a fresh clone of `PlutoLang/Pluto` `main`:

  ```
  sol2/include/sol/compatibility/compat-5.3.h:410:4: error: #error "unsupported Lua version (i.e. not Lua 5.1, 5.2, 5.3, or 5.4)"
  sol2/include/sol/types.hpp:688:22: error: 'LUA_ERRGCMM' was not declared in this scope; did you mean 'LUA_ERRMEM'?
  ```

  The second error shows the incompatibility is not only the version guard — Pluto, tracking 5.5, has dropped `LUA_ERRGCMM`, which sol2 still references. Pluto is a live Lua-5.5-family engine; sol2 is a Lua-≤5.4 binding; today they do not meet. *(Re-checked 2026-12-26 without compiling: Pluto `main` still reports 5.5 — `LUA_VERSION_MINOR_N 5`, release 1 — and sol2 has not changed.)*

## Sources
- https://github.com/ThePhD/sol2 — retrieved 2026-09-07 — supports: repo, description, default branch `develop`, licence badge
- https://api.github.com/repos/ThePhD/sol2 — retrieved 2026-09-07 — supports: created_at 2016-01-07, pushed_at 2025-03-07, 5136 stars, 609 forks, 134 watchers, 308 open issues, archived=false, MIT
- https://github.com/ThePhD/sol2/commits/develop.atom and .../commits/main.atom — retrieved 2026-09-07 — supports: last_commit 2025-03-07T21:01:35Z on both branches, author ThePhD
- https://github.com/ThePhD/sol2/releases.atom — retrieved 2026-09-07 — supports: v3.5.0 2025-02-25, v3.3.1 and v3.3.0 2022-06-25, v4.0.0-alpha 2021-03-06, releases_last_24mo
- https://github.com/ThePhD/sol2/tags — retrieved 2026-09-07 — supports: no v3.4.x tag; 2.x history
- `git clone --depth 1 https://github.com/ThePhD/sol2.git` (develop @ 2025-03-07) — 2026-09-07 — supports: header count/line count, `single/single.py` output size, absence of a committed single header, and every quoted source line below
- `include/sol/compatibility/compat-5.3.h` L407-411 — retrieved 2026-09-07 — supports: the `#error` for LUA_VERSION_NUM > 504
- `include/sol/state.hpp` L37-42 — retrieved 2026-09-07 — supports: `luaL_newstate()` / two-argument `lua_newstate(alfunc, alpointer)`
- `include/sol/version.hpp` L31-35 — retrieved 2026-09-07 — supports: SOL_VERSION_STRING "3.5.0"
- https://github.com/ThePhD/sol2/blob/develop/README.md — retrieved 2026-09-07 — supports: "supports all Lua versions 5.1+ (LuaJIT 2.0+ and MoonJIT included)", header-only, C++17 + supported compilers, MIT, feature list, single-header generation, usertype snippet
- https://sol2.readthedocs.io/en/latest/tutorial/getting-started.html (source: `documentation/source/tutorial/getting-started.rst`) — retrieved 2026-09-07 — supports: build line `g++ -std=c++17 ... -llua`, single-header advice, the stale `single/include/sol/sol.hpp` link
- https://sol2.readthedocs.io/en/latest/tutorial/functions.html (source: `documentation/source/tutorial/functions.rst`) — retrieved 2026-09-07 — supports: the Minimal sample, three registration spellings, `sol::overload`, function-template limitation
- https://github.com/ThePhD/sol2/blob/develop/examples/source/tutorials/writing_functions.cpp — retrieved 2026-09-07 — supports: the verbatim Minimal sample
- https://github.com/ThePhD/sol2/blob/develop/examples/source/tutorials/quick_n_dirty/functions_easy.cpp — retrieved 2026-09-07 — supports: `int is_three = lua["g"](1, 2);` (the other call direction)
- https://sol2.readthedocs.io/en/latest/threading.html (source: `documentation/source/threading.rst`) — retrieved 2026-09-07 — supports: engine_thread_safety, verbatim "Lua has no thread safety..." quote, one-state-per-thread advice
- https://sol2.readthedocs.io/en/latest/exceptions.html (source: `documentation/source/exceptions.rst`) — retrieved 2026-09-07 — supports: exceptions_across_boundary, `SOL_NO_EXCEPTIONS`, LuaJIT exception caveat quotes
- https://sol2.readthedocs.io/en/latest/safety.html (source: `documentation/source/safety.rst`) — retrieved 2026-09-07 — supports: `SOL_ALL_SAFETIES_ON` semantics and the default-off statement
- https://sol2.readthedocs.io/en/latest/mentions.html (source: `documentation/source/mentions.rst`) — retrieved 2026-09-07 — supports: notable_users (MAME/LuaBridge switch, Perforce, OpenMPT, HPC)
- https://github.com/mamedev/mame/tree/master/3rdparty — retrieved 2026-09-07 — supports: MAME vendors `3rdparty/sol2`
- https://github.com/ThePhD/sol2/issues/1721 · /pull/1723 · /issues/1747 (via https://api.github.com/search/issues and https://api.github.com/repos/ThePhD/sol2/pulls/1723) — retrieved 2026-09-07 — supports: #1721 open 2025-07-17, #1723 open + unmerged (created 2025-07-21, updated 2026-04-30), #1747 open 2026-02-26
- https://api.github.com/repos/microsoft/vcpkg/issues/49587 — retrieved 2026-09-07 — supports: vcpkg "[sol2] Incompatible with lua 5.5", 2026-01-25, closed, body quote
- https://raw.githubusercontent.com/microsoft/vcpkg/master/ports/sol2/vcpkg.json — retrieved 2026-09-07 — supports: vcpkg version 3.5.0 port-version 1, MIT
- https://raw.githubusercontent.com/conan-io/conan-center-index/master/recipes/sol2/config.yml — retrieved 2026-09-07 — supports: Conan versions up to 3.5.0
- Local compile test, g++ 13.3.0 (Ubuntu 24.04), `g++ -std=c++17 -fsyntax-only -Isol2/include -I<lua>/src` — run 2026-09-07 — supports: the reproduced `#error` against lua-5.5.1 headers, clean compile against lua-5.4.8 headers, and the Pluto result
- https://www.lua.org/ftp/lua-5.5.1.tar.gz and lua-5.4.8.tar.gz (`src/lua.h`) — retrieved 2026-09-07 — supports: LUA_VERSION_NUM == 505 for 5.5, the three-parameter `lua_newstate` in 5.5 vs two in 5.4
- https://github.com/PlutoLang/Pluto (+ `commits/main.atom`, `releases.atom`, `api.github.com/repos/PlutoLang/Pluto`) — retrieved 2026-09-07 — supports: Pluto status, last commit 2026-08-07, 0.13.1 2026-08-07, stars/issues, MIT
- https://raw.githubusercontent.com/PlutoLang/Pluto/main/README.md and `src/lua.h`, `LICENSE` — retrieved 2026-09-07 — supports: Pluto's Lua 5.5 rebase claim, compatibility-mode caveat, `LUA_VERSION_NUM == 505`, licence text
- https://sol2.readthedocs.io/en/latest/benchmarks.html (source: `documentation/source/benchmarks.rst`) — retrieved 2026-09-07 — supports: the performance claim below
- `documentation/source/origin.rst` — retrieved 2026-09-07 — supports: sol2 as ThePhD's fork/reboot of Rapptz's `sol`
- harvest of https://github.com/ThePhD/sol2 (`commits.atom`, `releases.atom`, HTML) — retrieved 2026-12-26 — supports: last_commit and latest_release unchanged, 5,196 stars, 624 forks, not archived
- https://github.com/ThePhD/sol2/pull/1723, /issues/1750, /issues/1754 and the issue list — retrieved 2026-12-26 — supports: PR still open, the fork questions, new issues
- https://github.com/PlutoLang/Pluto/releases/tag/0.13.2, .../0.13.3, .../0.14.0 and `src/lua.h` on `main` — retrieved 2026-12-26 — supports: Pluto's latest release, contents, Lua 5.5.1 base
- vcpkg.json and Conan config.yml (URLs as above) — retrieved 2026-12-26 — supports: both still at 3.5.0

Published performance claim: sol2's README calls the library "Fastest in the land" and its benchmarks page states "As of the writing of this documentation (**May 17th, 2018**), sol seems to take the cake in most categories for speed!", measured against Lua 5.3.3 via the author's own `lua-bindings-shootout` and satoren's `lua_binding_benchmarks` **(vendor-reported, unverified)** — note the measurement is eight years old and predates the current release.

## Unverified
- **Why development stopped, and whether it will resume.** The repo is not archived, has no hiatus notice, and the author (ThePhD / JeanHeyd Meneide) has posted no statement in-repo. The README routes feature requests to a SUPPORT.md offering paid "Custom Solution" work, which is a funding model, not a maintenance commitment. This research found no successor, no co-maintainer hand-over and no designated fork. **This is the field most likely to change a reader's engine choice** — the entire "modern C++ API for Lua" answer rests on one dormant single-maintainer repository.
- **Whether any fork has become the de-facto continuation.** 609 forks exist and PR #1723 carries a Lua-5.5 patch, but this research found no fork with a release, a package-manager entry or downstream adoption that would make it the live project. Searched GitHub and the web on 2026-09-07 and again on 2026-12-26; absence of evidence only.
- **Compile-time cost.** No published figures for build-time or binary-size impact of sol2's templates, and none were measured for this comparison. Widely discussed in the wild but not measured by the project.
- **v3.5.0's true publication date.** Taken from the release feed's `<updated>` (2025-02-25), which is the entry's last edit; the GitHub release page itself failed to render on fetch (2026-09-07). Consistent with the repo's `pushed_at` and the surrounding commits, so the error is at most days.
- **The non-MAME `notable_users`** (Perforce, OpenMPT, HPC research) come from sol2's own `mentions.rst` and were not independently confirmed against those projects' source trees in this research.
