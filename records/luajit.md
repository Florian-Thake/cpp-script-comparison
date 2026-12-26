# LuaJIT

**Status:** maintained (computed as of 2026-12-26) · **Embed score:** 2 · [Overview](../README.md) · [Method](../METHOD.md)

- **id:** luajit
- **kind:** runtime
- **homepage:** https://luajit.org/
- **repo:** https://luajit.org/git/luajit.git (GitHub mirror: https://github.com/LuaJIT/LuaJIT)
- **license:** MIT
- **first_release:** 2005 ("LuaJIT has been in continuous development since 2005")
- **latest_release:** **none — there are no releases.** LuaJIT switched to rolling releases; the version string is `LuaJIT 2.1.ROLLING` and "the build process uses the POSIX time stamp of the latest commit as the release number". Head of `v2.1` on 2026-12-26 = commit 2026-11-28T14:57:30Z, relver **1795877850**.
- **last_commit:** 2026-11-28
- **releases_last_24mo:** 0 tagged releases (by policy); 119 commits to `v2.1` in 2026 up to 2026-12-26, 44 of them since 2026-09-07
- **status:** **maintained** — measured 2026-12-26 against a last commit of 2026-11-28 on the production branch `v2.1` (28 days).
- **community:** 5,885 stars / 1,224 forks (observed 2026-12-26); 245 watchers / **60 open issues** on the GitHub mirror (2026-09-07). Channels are the LuaJIT mailing list and the mirror's issue tracker. Downstream is enormous: OpenResty/nginx, Neovim (bundles LuaJIT as its default Lua engine — `cmake.deps/CMakeLists.txt` sets `LUA_ENGINE LuaJit` when `USE_BUNDLED_LUAJIT`), and the game industry (the platform list includes PlayStation 3/4/5/Vita, Xbox 360/One, Nintendo Switch).

> **The "is LuaJIT still maintained?" question, answered with dates.** Yes, and not marginally. 471 commits landed on `v2.1` between 2023-01-01 and 2026-12-26 (427 up to the first measurement on 2026-09-07). The forum-lore version of this story ("Mike Pall left, LuaJIT is abandoned") is **false as of 2026-12-26**. What *is* true, and is the real risk, is the bus factor: **all 471 of those commits were authored *and* committed by Mike Pall.** Not "mostly" — all of them. There is no second committer in the window.

## C++ integration
- **api_style:** **pure-C** — LuaJIT is "fully upwards-compatible with Lua 5.1. It supports all standard Lua library functions and the full set of Lua/C API functions", and is "also fully ABI-compatible to Lua 5.1 at the linker/dynamic loader level". Everything in `lua.md`'s C-API section applies: the hand-managed stack, `lua_CFunction`, manual metatables. The only C++ artefact shipped is `src/lua.hpp`, an `extern "C" { }` include shim — the same two-line device reference Lua ships. LuaJIT adds exactly one C API function of its own, `luaJIT_setmode(lua_State *L, int idx, int mode)`, to control the JIT from the host (turn the compiler on/off per function or globally, flush traces, install a C-call wrapper).
- **cpp_standard_required:** none (the API is C). `src/lua.hpp` compiles under any C++.
- **distribution:** **lib** — static or dynamic, built by LuaJIT's own makefile/`msvcbuild.bat`. Upstream is emphatic that you must not vendor the sources into your tree: "It's strongly suggested to build LuaJIT separately using the supplied build system. Please do not attempt to integrate the individual source files into your build tree. You'll most likely get the internal build dependencies wrong or mess up the compiler flags. Treat LuaJIT like any other external library."
- **packaging:** vcpkg (`luajit` port, **version-date 2026-11-28**, MIT — note vcpkg versions it by date, mirroring the rolling model), Conan (`luajit/2.1.1792527110`, i.e. by relver; both as of 2026-12-26), plus every mainstream distro. There is no upstream tarball at all: "LuaJIT is only made available as source code from a git repository ... There are no release tarballs available for download", and "Pre-built packages should only be installed via a trusted package manager", which "often carry old versions that miss important fixes".
- **footprint:** not published by upstream (no size figures on the install or status pages). The JIT's platform matrix is: x86, x64, ARM, ARM64, PPC, MIPS32, MIPS64, on Windows/Linux/BSD/macOS/POSIX/Android/iOS/embedded/consoles, with GCC, Clang/LLVM and MSVC.
- **embed_score:** **2** — the same Lua 5.1 C stack API as reference Lua with no C++ layer of any kind (`lua.hpp` is an `extern "C"` shim), and the one LuaJIT-specific addition, `luaJIT_setmode`, is itself a stack-index-taking C function; the ecosystem's C++ answer here is a third-party binding (sol2, which supports LuaJIT 2.0+ — see `sol2.md`).
- **register_cpp_function:** identical to reference Lua — write a `lua_CFunction`, `lua_pushcfunction`, `lua_setglobal`. No deduction, no arity checking. (The FFI goes the *other* direction: it lets Lua code call C functions without any host-side binding work at all, which is LuaJIT's distinctive answer — but it binds **C**, not C++: no name mangling, no overloads, no classes, no `extern "C++"`.)
- **register_cpp_class:** not provided, as reference Lua. Userdata + hand-built metatable, or a third-party binding.
- **exceptions_across_boundary:** **the best story of any Lua in this comparison, and it is explicitly tiered.** LuaJIT documents "built-in support for interoperating with C++ exceptions", with a platform/compiler matrix: *Full* interoperability on external-frame-unwinding targets (GCC, Clang, MSVC) means "It's safe to throw C++ exceptions across non-protected Lua frames on the C stack", "Lua errors can be caught on the C++ side with `catch(...)`", and "Throwing Lua errors across C++ frames is safe. C++ destructors will be called." *Limited* (internal frame unwinding + DWARF2 with GCC/Clang, and 64-bit Windows with non-MSVC toolchains) means C++ exceptions are caught by non-protected Lua frames and rethrown as a generic Lua error with the exception object destroyed, "Lua errors cannot be caught on the C++ side", and "Throwing Lua errors across C++ frames will not call C++ destructors." *No* interoperability on other platforms/compilers: "It's not safe to throw C++ exceptions across Lua frames." The `luaJIT_setmode(..., LUAJIT_MODE_WRAPCFUNC, ...)` hook exists precisely to install a global `try`/`catch` wrapper around all C functions; upstream ships the C++ snippet for it (quoted below).
- **engine_thread_safety:** as reference Lua — one `lua_State` per OS thread, no internal locking; Lua coroutines are cooperative. LuaJIT adds no thread-safety guarantees and (an embedding gotcha) the JIT's compiled traces belong to the state that produced them.

### Minimal sample
**Finding: LuaJIT publishes no complete embedding example of its own.** Its installation page's "Embedding LuaJIT" section gives configuration advice, then links out for the actual code: "Here's a » simple example for embedding Lua or LuaJIT into your application" — pointing at `http://lua-users.org/wiki/SimpleLuaApiExample`, a **third-party community wiki page, over plain HTTP**. For a runtime shipped inside Neovim, OpenResty and several console SDKs, the official onboarding path for a C or C++ embedder is a link to someone else's wiki. Practically, the reference-Lua-5.1 C API program is the LuaJIT program: LuaJIT is API- and ABI-compatible, so the `lua.md` minimal sample is what an embedder writes here too, subject to the upstream hints:

> - "Make sure you use `luaL_newstate`. Avoid using `lua_newstate`, since this uses the (slower) default memory allocator from your system (no support for this on 64 bit architectures)."
> - "Make sure you use `luaL_openlibs` and not the old Lua 5.0 style of calling `luaopen_base` etc. directly."
> - "Make sure the `jit` library is loaded, or the JIT compiler will not be activated."

The only **C++** code upstream publishes for embedders is the exception-wrapper recipe in the Lua/C API extensions page — quoted verbatim (https://luajit.org/ext_c_api.html, retrieved 2026-09-07). It is a useful demonstration of what LuaJIT's C++ surface actually is: a C callback you install to translate exceptions.

```cpp
#include <exception>
#include "lua.hpp"

// Catch C++ exceptions and convert them to Lua error messages.
// Customize as needed for your own exception classes.
static int wrap_exceptions(lua_State *L, lua_CFunction f)
{
  try {
    return f(L);  // Call wrapped function and return result.
  } catch (const char *s) {  // Catch and convert exceptions.
    lua_pushstring(L, s);
  } catch (std::exception& e) {
    lua_pushstring(L, e.what());
  } catch (...) {
    lua_pushliteral(L, "caught (...)");
  }
  return lua_error(L);  // Rethrow as a Lua error.
}

static int myinit(lua_State *L)
{
  ...
  // Define wrapper function and enable it.
  lua_pushlightuserdata(L, (void *)wrap_exceptions);
  luaJIT_setmode(L, -1, LUAJIT_MODE_WRAPCFUNC|LUAJIT_MODE_ON);
  lua_pop(L, 1);
  ...
}
```

Upstream's own caveat on that page: "Note that you can only define a single global wrapper function, so be careful when using this mechanism from multiple C++ modules."

## Language & runtime
The language is Lua 5.1 plus a curated set of later features and LuaJIT's own extensions. For everything not listed here, `lua.md` applies.

- **paradigms:** Lua's.
- **typing:** Lua's dynamic typing, **plus** the FFI's C type system (`cdata`) as a second, statically-declared type domain inside the script.
- **modern_features:** Lua 5.1 baseline, **plus** unconditional Lua 5.2 borrowings (`goto` and `::labels::`, hex escapes, `load` with a mode parameter, `math.log(x [,base])`, `string.rep(s, n [,sep])`, …), further 5.2 behaviour behind `-DLUAJIT_ENABLE_LUA52COMPAT` (`__len` for tables, the new `pairs`/`ipairs`, `table.pack`/`table.unpack`), and selected Lua 5.3 items (`\u{XX...}` escapes, `table.move`, `coroutine.isyieldable`). **Since 2026-07-20 it also has syntax of its own, "backported from LuaJIT 3.0"**: ternary `?:`, safe navigation `?.`, nil-coalescing `??`, compound assignment (`+=`, `..=`, …), `continue`, `const` declarations, a short function expression, native bit operators, `!`/`&&`/`||`/`!=` as alternative spellings, underscores in number literals, empty statements (2026-10-13) and a line-number directive (2026-10-20); not backported are `//`, named varargs and metamethods for the new operators. **It does not track Lua 5.2/5.3/5.4/5.5 as versions** — it tracks 5.1 and cherry-picks. An embedder wanting Lua 5.4's integers, `<close>` variables or 5.5's `global` declarations cannot get them here.
- **syntax_familiarity_to_cpp:** low (it is Lua, although the 2026 syntax extensions add C-like operators as options) — with the notable exception of the FFI, where you paste **actual C declarations** into `ffi.cdef[[ ... ]]` and use them directly.
- **coroutines:** in-language and from-host, as Lua 5.1, plus `coroutine.isyieldable`.
- **suspendable_execution:** as Lua (debug hooks, coroutines). JIT-compiled traces constrain where yields can happen (a long-standing LuaJIT limitation around yielding across C boundaries).
- **memory_model:** GC. LuaJIT 2.1 ships the Lua-5.1-lineage collector; the long-promised "new GC" is still not in the shipped branch. `LJ_GC64` mode (default on x64) changed the frame layout and "implies a different, incompatible bytecode format between 32 bit and 64 bit ports".
- **bytecode_vm:** register-based, LuaJIT's **own** bytecode — not compatible with PUC-Rio Lua bytecode in either direction ("Bytecode that uses a bit operator can only be loaded by LuaJIT 2.1.1784535649 or higher", 2026-07-20), and (per the GC64 note above) not portable between 32- and 64-bit LuaJIT builds either. Plus the trace-compiling JIT backend, which is the whole point.
- **stdlib_richness:** Lua 5.1's, plus built-ins that matter for embedders: `bit.*` (BitOp, built in — "There's no need to statically link Lua BitOp to your application"), the `ffi.*` library, `jit.*` (JIT control and introspection), a string-buffer library, and a built-in profiler (`ext_profiler`).
- **modules_plugins:** `require` as Lua 5.1. Loading C modules compiled for plain Lua works, but the host must export the public `lua_*` symbols (`-Wl,-E` on Linux; on Windows you must link the produced `lua51.dll` and "do not rename the DLL").
- **web_network:** none in core (as Lua). The FFI makes binding an existing C networking library a scripting-side task rather than a host-side one, which is why OpenResty exists.
- **sandboxing:** **the FFI is a hard, documented sandbox-breaker, and upstream says so plainly.** From the FFI semantics page: "The FFI library provides **no memory safety**, unlike regular Lua code. It will happily allow you to dereference a NULL pointer, to access arrays out of bounds or to misdeclare C functions"; "you can do anything you can do from C: access all memory, overwrite anything in memory, call machine code at any memory address and so on"; and decisively — "the FFI library is **not safe for use by untrusted Lua code**. If you're sandboxing untrusted Lua code, you definitely don't want to give this code access to the FFI library or to *any* cdata object (except 64 bit integers or complex numbers). Any properly engineered Lua sandbox needs to provide safety wrappers for many of the standard Lua library functions — similar wrappers need to be written for high-level operations on FFI data types, too." So: LuaJIT's headline feature and its untrusted-script story are mutually exclusive. Everything else is as `lua.md` (selective library opening, `_ENV`-style environments via 5.1's `setfenv`, instruction-count debug hooks, custom allocator caps), minus the 5.5-only conveniences.
- **debug_tooling:** better than reference Lua's out of the box — a **built-in statistical profiler** (`ext_profiler`, `-jp` from the command line and a C API), `jit.v`/`jit.dump` trace introspection, plus Lua 5.1's `debug` library. Still no official debugger.
- **diagnostics_quality:** Lua 5.1-class error messages (terse one-liners with a chunk name and line). FFI misdeclarations produce no diagnostic at all by design — they produce undefined behaviour, per the "No Hand-holding!" section above.
- **docs_quality:** precise, dense and honest — the exception-interoperability matrix and the FFI safety section are better hazard documentation than most engines publish. But it is *reference* documentation with a notable hole exactly where this comparison looks: no first-party embedding walkthrough, and the embedding link goes to a community wiki (see Minimal sample).

## Fit
- **best_for:** an embedder who needs Lua-5.1 semantics with the fastest available execution, and either controls the scripts completely or is willing to build a sandbox that removes the FFI; and for whom "the script calls into existing C libraries directly, without host-side binding code" (the FFI) is worth more than a modern C++ host API.
- **weak_for:** untrusted scripts (the FFI must be removed, and upstream tells you so), anyone who needs Lua ≥ 5.2 semantics as a *version*, anyone who wants a first-party C++ API, and anyone whose risk register cannot accept a single-maintainer runtime.
- **notable_users:** **Neovim** (bundles LuaJIT; `LUA_ENGINE LuaJit` is the default, with PUC Lua an explicit opt-out — verified in `neovim/neovim` master 2026-09-07). **OpenResty**/nginx. Upstream's platform list — PlayStation 3/4/5/Vita, Xbox 360/One, Nintendo Switch, Android, iOS — is itself evidence of shipped console/mobile use.

## Delta since 2023-01
The interesting deltas are about *process*, not language features — which is itself the finding.

- **2023-08-21: "Switch build system to rolling releases."** This is the change that retired version numbers. The version string became `LuaJIT 2.1.ROLLING`, `LUAJIT_VERSION_NUM 20199` was marked `/* Deprecated. */`, and a `.relver` file (containing the git-attribute placeholder `$Format:%ct$`) makes the build stamp the release number from the latest commit's POSIX timestamp; `.gitattributes` was added the next day "to dynamically resolve .relver". Practical consequence: **the GitHub mirror carries no tags at all** (`git ls-remote --tags` returns nothing, 2026-09-07), there are no download tarballs, and any tooling or article that says "the latest LuaJIT release is 2.1.0-beta3" is describing a policy that no longer exists. This alone invalidates a lot of what is written about LuaJIT's status online.
- **Development continued without interruption through the whole window.** Commits on `v2.1`: **187 in 2023, 91 in 2024, 74 in 2025, 119 so far in 2026** (to 2026-12-26). Recent work is ordinary compiler maintenance — "Compile `unpack()`", "Fix `next()` recording immediately after ITERN despecialization", "Handle OOM error during trace stitching", "x64/LJ_GC64: Fix XLOAD fusion", "Modernize `jit.*` Lua modules".
- **LuaJIT 3.0 has a language design, and part of it already ships in 2.1.** On 2026-06-22 Mike Pall opened issue #1475, "LuaJIT 3.0 Syntax Extensions", took feedback, and on 2026-07-20 committed "Backport some v3.0 syntax extensions" to `v2.1`; the *Extensions* page has a section *Backported Syntax Extensions from LuaJIT 3.0* (list under *modern_features*). *(Found 2026-12-26; the first run of this record, on 2026-09-07, missed it.)* This ends the state in which LuaJIT was plain Lua 5.1 plus library additions: scripts that use the new operators run on no other Lua. The C API and ABI stay those of Lua 5.1.
- **Authorship did not diversify.** Every one of the 471 commits in the window is authored and committed by Mike Pall. The much-discussed 2015-era search for a successor has not, on the public record of this repository, produced one.
- **The branch policy became explicit.** `luajit.org/status.html` now publishes a table: `v2.0` = "Compatibility only" (bugfixes, no breaking changes, no new features), `v2.1` = "Production" (maintained, no breaking changes, limited new features), and a future development branch marked "TBA" that will accept breaking changes and new features. `v2.0` is still receiving backports — its last commit was 2026-09-03 when measured on 2026-09-07. Upstream's summary sentence: **"LuaJIT is actively developed and maintained."**
- **Still no LuaJIT 3.0 code to run, and still no new GC.** The "TBA" development branch has not appeared in the mirror or the authoritative repository (branches `master`, `v2.0`, `v2.1` on 2026-12-26); `v2.1` remains the production line it has been since 2015.
- **Copyright dates moved to 2026** (`Copyright (C) 2005-2026 Mike Pall`), licence unchanged (MIT), governance unchanged (no foundation, no organisation, no co-maintainer).
- **Downstream now versions LuaJIT by date**: vcpkg's port carries `"version-date": "2026-11-28"` rather than a version number — a small but concrete sign the rolling model has been absorbed by the packaging ecosystem.

## Sources
- https://luajit.org/luajit.html — retrieved 2026-09-07 — supports: "in continuous development since 2005", MIT + "Copyright © 2005-2026 Mike Pall", platform and architecture lists, compilers
- https://luajit.org/status.html — retrieved 2026-09-07 — supports: branch table (v2.0 compatibility-only / v2.1 production / TBA development), "LuaJIT is actively developed and maintained.", rolling-release policy and the POSIX-timestamp release number
- https://luajit.org/download.html — retrieved 2026-09-07 — supports: "LuaJIT uses rolling releases. There are no release tarballs available for download.", git-only distribution, the package-manager caveat
- https://luajit.org/extensions.html — retrieved 2026-09-07 — supports: "fully upwards-compatible with Lua 5.1 ... full set of Lua/C API functions", ABI compatibility, the Lua 5.2/5.3 feature lists, LUAJIT_ENABLE_LUA52COMPAT, the LJ_GC64 bytecode-incompatibility note, and the full C++ exception interoperability matrix
- https://luajit.org/ext_c_api.html — retrieved 2026-09-07 — supports: `luaJIT_setmode` prototype and modes, the verbatim `wrap_exceptions` C++ snippet, the single-global-wrapper caveat, `lua.hpp` for C++
- https://luajit.org/ext_ffi.html and https://luajit.org/ext_ffi_semantics.html — retrieved 2026-09-07 — supports: FFI purpose, and the verbatim "No Hand-holding!" section (no memory safety, access/overwrite all memory, not safe for untrusted Lua code)
- https://luajit.org/install.html — retrieved 2026-09-07 — supports: "Embedding LuaJIT" section, the do-not-vendor-the-sources instruction, symbol-export requirements, the `luaL_newstate`/`luaL_openlibs`/`jit` hints, and the outbound link to `http://lua-users.org/wiki/SimpleLuaApiExample`
- `git clone --filter=blob:none --no-single-branch --shallow-since=2023-01-01 https://github.com/LuaJIT/LuaJIT.git` — run 2026-09-07 — supports: last commit 2026-09-03T18:27:37Z on v2.1 (relver 1788460057), 167 commits in 24 months, 427 commits since 2023-01-01 **all authored and committed by Mike Pall**, per-year commit counts, branch set (master/v2.0/v2.1, HEAD→v2.1), v2.0 last commit 2026-09-03, the 2023-08-21 "Switch build system to rolling releases" commit and the 2023-08-22 `.gitattributes` follow-up, `.relver` contents, `src/luajit_rolling.h` version macros, `src/lua.hpp` contents, COPYRIGHT text
- `git ls-remote --tags https://github.com/LuaJIT/LuaJIT.git` — run 2026-09-07 — supports: the mirror carries no tags
- https://api.github.com/repos/LuaJIT/LuaJIT — retrieved 2026-09-07 — supports: 5761 stars, 1180 forks, 245 watchers, 60 open issues, default branch v2.1, not archived
- https://raw.githubusercontent.com/microsoft/vcpkg/master/ports/luajit/vcpkg.json — retrieved 2026-09-07 — supports: vcpkg port `version-date` 2026-08-19, MIT
- https://raw.githubusercontent.com/neovim/neovim/master/cmake.deps/CMakeLists.txt and .../BUILD.md — retrieved 2026-09-07 — supports: Neovim bundles LuaJIT as default engine, PUC Lua as opt-out
- https://luajit.org/extensions.html — retrieved 2026-12-26 — supports: "Backported Syntax Extensions from LuaJIT 3.0", the not-backported list, the bit-operator bytecode note
- https://github.com/LuaJIT/LuaJIT/issues/1475 — retrieved 2026-12-26 — supports: the 3.0 syntax issue (2026-06-22), its goals and outcome
- `git clone --bare --filter=tree:0 -b v2.1` of the GitHub mirror and `git ls-remote --heads https://luajit.org/git/luajit.git` — run 2026-12-26 — supports: last_commit, relver, commit counts and sole authorship in 2026, the dates of the backport commits (2026-07-20, 2026-10-13, 2026-10-20), the branch list, no tags
- https://luajit.org/status.html — retrieved 2026-12-26 — supports: branch policy unchanged, development branch still "(TBA)"
- vcpkg.json (URL as above) and https://raw.githubusercontent.com/conan-io/conan-center-index/master/recipes/luajit/config.yml — retrieved 2026-12-26 — supports: packaging versions
- https://github.com/LuaJIT/LuaJIT — retrieved 2026-12-26 — supports: stars, forks

## Unverified
- **Succession.** No public statement in the repository, on luajit.org, or in the mirror about what happens to LuaJIT if Mike Pall stops. The status page asserts active maintenance; it does not name a second maintainer, a foundation, or a funding arrangement. **This is the field most likely to change an engine choice** — a runtime shipping in Neovim, OpenResty and multiple console SDKs has, on the public record, a bus factor of one.
- **Binary/source footprint.** Upstream publishes no size figures, and none were made for this comparison, of the kind that would fill this in meaningfully.
- **The "TBA" development branch.** The status page promises one; it does not exist in the mirror as of 2026-12-26 and no timeline is published.
- **Whether the historical `v2.1.0-beta3` tag still exists anywhere authoritative.** The GitHub mirror has no tags at all today; older articles and distro packages reference `2.1.0-beta3` (2017-era). This research could not establish where, if anywhere, that tag is still published — only that it is not on the mirror now.
- **Fork landscape.** OpenResty historically carried a patched LuaJIT branch and other forks exist (MoonJIT is named by sol2's README); this research did not date or assess them, since only upstream LuaJIT is in scope.
