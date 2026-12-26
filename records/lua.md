# Lua (PUC-Rio)

**Status:** maintained (computed as of 2026-12-26) · **Embed score:** 2 · [Overview](../README.md) · [Method](../METHOD.md)

- **id:** lua
- **kind:** language
- **homepage:** https://www.lua.org/
- **repo:** https://github.com/lua/lua (official mirror of the team's repo)
- **license:** MIT
- **first_release:** 1994 (Lua 1.1, 8 Jul 1994; Lua 1.0 ran 28 Jul 1993 but was never released publicly)
- **latest_release:** 5.5.1 (2026-08-03)
- **last_commit:** 2026-12-16
- **releases_last_24mo:** 4
- **status:** maintained
- **community:** GitHub mirror `lua/lua` 10,540 stars / 2,043 forks (observed 2026-12-26), **0 open issues** — the mirror has issues disabled by policy ("All communication should be through the Lua mailing list"), so GitHub issue counts say nothing about Lua's health. Real channels are the `lua-l` mailing list (https://www.lua.org/lua-l.html) and the lua-users wiki. 224 commits to `master` in the last 24 months, **every one authored by Roberto Ierusalimschy** — development is a small PUC-Rio team, effectively one committer on the public mirror. LuaRocks is the package index (lua-cjson 24m downloads, LuaFileSystem 15m, lua-resty-http 10m). Commit and rock counts observed 2026-09-06.

> **Note on scope.** This record scores **Lua's own C API only**. The ecosystem's usual answer for C++ is the third-party binding **sol2**, scored separately in `sol2.md`. sol2 is not affiliated with PUC-Rio and ships no engine of its own — it is a header-only layer over this same VM.

## C++ integration
- **api_style:** pure-C
- **cpp_standard_required:** none (the API is C89/ISO C; `lua.hpp` is a two-line `extern "C" { }` wrapper shipped in the official distribution's `include/`)
- **distribution:** lib (static `liblua.a` built from ~32,000 lines of C; no header-only mode)
- **packaging:** vcpkg (`lua` port, version **5.5.1**, with a `cpp` feature "Builds Lua for C++ linkage"); the upstream distribution is a tarball + hand-rolled `make`, with no official CMake. Also in Conan (recipe at 5.5.1, 2026-12-26), Debian/Ubuntu, Homebrew, Alpine, etc.
- **footprint:** upstream publishes: tarball "390K compressed and 1.5M uncompressed", "around 32000 lines of C", and on 64-bit Linux the interpreter "takes 293K and the Lua library takes 484K". *(Reproduced locally 2026-09-06: `make` of lua-5.5.1 on Linux x86-64 / gcc gave `lua` = 336,488 bytes and `liblua.a` = 549,418 bytes; `size(1)` reports 285,629 text for the interpreter.)*
- **embed_score:** **2** — everything crosses a hand-managed virtual stack with positive/negative/pseudo indices, and the caller is responsible for push/pop discipline and stack-slot accounting on every single call; there is no official C++ layer beyond an `extern "C"` include shim.
- **register_cpp_function:** write a `lua_CFunction` (`int f(lua_State*)`) that pulls its arguments off the stack by index, pushes results, and returns the result count; then `lua_pushcfunction` + `lua_setglobal`. There is no type deduction, no arity checking, no automatic conversion — a C++ lambda with captures cannot be registered at all without a manual userdata/upvalue trampoline.
- **register_cpp_class:** **not provided.** There is no class-registration facility. A C++ type is exposed as a `lua_newuserdatauv` block plus a hand-built metatable with `__index`/`__gc`/etc. wired up one metamethod at a time. Overloads, inheritance and conversions are entirely on the host.
- **exceptions_across_boundary:** "Internally, Lua uses the C `longjmp` facility to handle errors. (Lua will use exceptions if you compile it as C++; search for `LUAI_THROW` in the source code for details.)" So with a C build, a Lua error `longjmp`s **past** C++ destructors between the `lua_pcall` and the erroring frame; compiling Lua as C++ (`lua.hpp` + a C++ compiler) converts that to a real `throw` and restores unwinding. Unprotected errors call a panic function and then `abort()`, "thus exiting the host application".
- **engine_thread_safety:** "The Lua library is fully reentrant: it has no global variables. It keeps all information it needs in a dynamic structure, called the Lua state." N independent `lua_State`s in N OS threads is supported and is the intended pattern. There is **no** lock inside a single state: coroutines created by `lua_newthread` are cooperative, not OS threads. Cross-state C code "should use them only in API calls that cannot raise errors."

### Minimal sample
**Finding: no complete embed-and-call-back example exists in the official Lua 5.5 documentation.** The reference manual gives only fragments — the `lua_CFunction` entry shows a `sum` function body with no surrounding program. The one complete C program on lua.org is in the free online *Programming in Lua* (1st ed., §24.1), and it is **written for Lua 5.0**: it calls `lua_open()` and `luaopen_base(L)`, both removed in 5.1. It does not compile against 5.5. That stale-first-example problem is itself a docs finding.

The manual's actual `lua_CFunction` example, verbatim (https://www.lua.org/manual/5.5/manual.html §4.2, retrieved 2026-09-06):

```c
static int sum (lua_State *L) {
  int n = lua_gettop(L);    /* number of arguments */
  lua_Number sum = 0.0;
  int i;
  for (i = 1; i <= n; i++) {
    if (!lua_isnumber(L, i)) {
      lua_pushstring(L, "incorrect argument");
      lua_error(L);
    }
    sum += lua_tonumber(L, i);
  }
  lua_pushnumber(L, sum);
  return 1;             /* number of results */
}
```

Because no official whole-program version exists, here is the smallest complete program built **only** from functions documented in the Lua 5.5 manual (`luaL_newstate`, `luaL_openlibs`, `lua_pushcfunction`, `lua_setglobal`, `luaL_dostring`, `lua_getglobal`, `lua_tointeger`, `lua_close`). It was compiled and run against a local build of the official `lua-5.5.1.tar.gz` on 2026-09-06 and prints `result = 5`; it also compiles unchanged with `g++ -std=c++17 -include lua.hpp`.

```c
#include <stdio.h>
#include <lua.h>
#include <lualib.h>
#include <lauxlib.h>

static int l_add (lua_State *L) {            /* a lua_CFunction */
  lua_Integer a = luaL_checkinteger(L, 1);   /* args arrive on the stack */
  lua_Integer b = luaL_checkinteger(L, 2);
  lua_pushinteger(L, a + b);
  return 1;                                  /* number of results */
}

int main (void) {
  lua_State *L = luaL_newstate();
  luaL_openlibs(L);
  lua_pushcfunction(L, l_add);
  lua_setglobal(L, "add");
  if (luaL_dostring(L, "result = add(2, 3)") != LUA_OK) {
    fprintf(stderr, "%s\n", lua_tostring(L, -1));
    lua_close(L); return 1;
  }
  lua_getglobal(L, "result");
  printf("result = %lld\n", (long long)lua_tointeger(L, -1));
  lua_close(L);
  return 0;
}
```

Note what the 15-line program already demands: knowing that arguments are stack slots 1..n, that a `lua_CFunction` returns a *count*, that `lua_getglobal` leaves its value on the stack, and that the error message is at index -1. That is the 0–2 band of the rubric.

## Language & runtime
- **paradigms:** imperative / procedural, functional (first-class closures, proper tail calls), prototype-style OO built by hand from tables + metatables. No classes in the language.
- **typing:** dynamic, strong-ish, 8 types (nil, boolean, number, string, function, userdata, thread, table). Since 5.3 numbers are integer *or* float subtypes. No static types, no annotations, no gradual typing.
- **modern_features:** closures with proper lexical upvalues · varargs and multiple return values · metatables/metamethods (operator overloading, `__index`, `__close`) · integer division `//` and full bitwise operators (5.3) · `goto`/labels · `<const>` and `<close>` (to-be-closed) attributes (5.4) · **`global` declarations (new in 5.5)** · **named vararg tables (new in 5.5)** · `table.create` (5.5). **No** pattern matching, **no** destructuring, **no** generics, **no** modules keyword (modules are just tables returned from a chunk), **no** string interpolation, **no** classes.
- **syntax_familiarity_to_cpp:** **low** — `--` comments, `then`/`end`/`do` blocks, `~=` for inequality, `..` for concatenation, `nil` not `null`, 1-based indexing, `local` for scoping (variables are global by default outside a `global` declaration), no braces, no semicolons required, `#t` for length. Almost nothing carries over from C++ except operator precedence.
- **coroutines:** **in-language** (`coroutine.create/resume/yield/wrap/close/isyieldable`) **and from-host** (`lua_newthread`, `lua_resume`, `lua_yield`, `lua_yieldk`, `lua_callk` for continuation-passing across the C boundary). Asymmetric, stackful, cooperative; "Lua threads are not related to operating-system threads."
- **suspendable_execution:** yes — a coroutine can be yielded from and resumed later, including across the C boundary via the `k`-continuation functions (5.2+). A debug hook (`lua_sethook` with `LUA_MASKCOUNT`) can also interrupt a running chunk every N VM instructions, which is the mechanism for pre-emptive script termination. *(Added 2026-10-09.)* The hook may also **pause** rather than stop: "Hook functions can yield under the following conditions: Only count and line events can yield; to yield, a hook function must finish its execution calling `lua_yield` with `nresults` equal to zero" (manual §4.7 `lua_Hook`, identical in 5.4 and 5.5) — so a chunk running in a coroutine can be preempted every N instructions and resumed later with `lua_resume`.
- **memory_model:** GC. Incremental *and* generational modes since 5.4; 5.5 makes "major garbage collections done incrementally". Tunable at runtime from C (`lua_gc`, new `LUA_GCPARAM` option in 5.5) or Lua (`collectgarbage`). Allocation is entirely routed through a host-supplied `lua_Alloc` (`lua_newstate(f, ud, seed)`), so the embedder can impose a hard memory ceiling by returning NULL.
- **bytecode_vm:** **register-based** (since Lua 5.0) — this is the design Lua is famous for. Precompiled chunks are not portable across versions ("precompiled chunks are not compatible between different Lua versions").
- **stdlib_richness:** **deliberately small.** basic, coroutine, package, string (with Lua patterns, not regex), utf8, table, math, io, os, debug. That is the whole thing. No containers beyond the table, no date/time beyond `os.date`/`os.time`, no JSON, no HTTP, no filesystem walk, no threads.
- **modules_plugins:** `require` + `package.path`/`package.cpath` searchers; C modules are shared libraries exporting `luaopen_<name>`. **LuaRocks** is the de-facto package manager (luarocks.org). New in 5.5: `luaL_openselectedlibs(L, load, preload)` lets an embedder open a chosen bitmask of standard libraries instead of all-or-nothing — a meaningful sandboxing convenience.
- **web_network:** **none in the core.** No sockets, no HTTP, no TLS, no JSON. Everything comes from LuaRocks (LuaSocket, lua-http, lua-cjson) or from a host that embeds Lua in a server (OpenResty/nginx).
- **sandboxing:** the raw materials are there, assembly required. (a) *Library exposure* — open only what you want, now easier with `luaL_openselectedlibs`; leaving out `io`, `os` and `package` removes filesystem/process access. (b) *Environments* — every chunk's free names resolve through its `_ENV` upvalue, and `load(chunk, name, mode, env)` takes an explicit environment table, so a chunk can be given a curated globals table. (c) *Instruction limits* — `lua_sethook` with `LUA_MASKCOUNT` fires "after the interpreter executes every `count` instructions", which is how you kill a runaway loop. (d) *Memory caps* — supply a `lua_Alloc` to `lua_newstate` that refuses above a budget. (e) *Bytecode* — `load` accepts a `mode` string; pass `"t"` to reject precompiled bytecode, which is **essential**, since the VM does not verify bytecode and malformed chunks can crash it. (f) *Syscall isolation* — **none**; Lua runs in-process with full host privileges. There is no capability system, no seccomp, no separate address space. A memory-safety bug in a C module or in the host's own bindings is a host compromise.
- **debug_tooling:** the `debug` library (hooks, `getinfo`, `getlocal`, `sethook`, `traceback`) and its C mirror give everything a debugger needs — but **PUC-Rio ships no debugger, no profiler and no test framework.** Third-party: ZeroBrane Studio, `mobdebug`, `luacov`, `busted`, `luacheck`. All community, none official.
- **diagnostics_quality:** good for a language this small — messages name the offending *variable* and its kind, and a stack traceback is standard. Verified against a local build of lua-5.5.1 on 2026-09-06:

```
lua: t.lua:2: attempt to index a nil value (field 'missing')
stack traceback:
	t.lua:2: in main chunk
	[C]: in ?

lua: s.lua:2: unexpected symbol near 'if'

lua: g.lua:2: variable 'print' not declared     -- new in 5.5, inside a `global` declaration's scope
```

Syntax errors are terse one-liners with no column, no caret and no source excerpt — noticeably behind a modern compiler.
- **docs_quality:** the **reference manual is excellent and complete** (single page, precise, every C function annotated with its stack effect `[-n, +m, e]`) — but it is a *specification*, not a tutorial: there is not one runnable embedding program in it. The tutorial half of the docs is the *Programming in Lua* book, whose free online edition is **for Lua 5.0** and is now three major versions stale, including its C API chapter. Current editions are paid. That gap — rigorous spec, no current free tutorial for embedders — is the weakest part of Lua's documentation story.

## Fit
- **best_for:** an embedder who wants the smallest, most portable, most predictable script engine that exists (32k lines of ISO C, MIT, no dependencies), and who is willing to hand-write or generate the entire C++ binding layer — or to adopt sol2 and accept a third-party dependency.
- **weak_for:** teams that expect the engine to hand them class registration, static typing, a standard library with networking or JSON, an official debugger, or any C++ ergonomics at all out of the box.
- **notable_users:** lua.org's own list names "Adobe Photoshop Lightroom, World of Warcraft, Angry Birds, Ginga middleware for digital TV in Brazil, and numerous embedded systems applications". lua.org/uses.html declines to keep a full list ("The full list is too long for us to keep track"). Neovim embeds a Lua (LuaJIT — see `luajit.md`). Redis embeds Lua for `EVAL` scripting.

## Delta since 2023-01
This is the biggest window of change in a decade, and the headline is that **Lua 5.5 landed**.

- **2023-04-18 / 2023-05-02** — Lua 5.4.5 and 5.4.6 released (file dates on lua.org/ftp).
- **2024-06-13** — Lua 5.4.7 released.
- **2025-05-21** — Lua 5.4.8 released.
- **2025-12-22 — Lua 5.5 released.** Main new features per lua.org: *declarations for global variables*, *named vararg tables*, *more compact arrays* ("large arrays use about 60% less memory"), and *major garbage collections done incrementally*. New library function `table.create`. New C functions `luaL_openselectedlibs` and `luaL_makeseed`.
  - The `global` declaration is the notable language change and the first real answer to Lua's global-by-default footgun. Per the manual §2.2: "All chunks start with an implicit declaration `global *`, which declares all free names as global variables; this preambular declaration becomes void inside the scope of any other `global` declaration." So `global` opts a scope into declare-or-error. `global` is now a **reserved word** (`LUA_COMPAT_GLOBAL` restores it as an identifier). Grammar gained `global function`, `global attnamelist`, and `global [attrib] '*'`.
  - Also breaking in 5.5: for-loop control variables are read-only; `__call` metamethod chains cap at 15; a `nil` error object is replaced by a string message; GC parameters move from `"incremental"`/`"generational"` options to a new `"param"` option (C side: `LUA_GCINC`/`LUA_GCGEN` → `LUA_GCPARAM`).
  - **C API breaks in 5.5**: `lua_newstate` gained a **third parameter** (a string-hashing seed) — this breaks every existing embedder's `lua_newstate` call site. `lua_resetthread` and `lua_setcstacklimit` are deprecated. `lua_call`'s `nresults` is now capped at 250. `lua_dump` changed its stack discipline and now calls the writer one extra time to signal end-of-dump. `lua_pushvfstring` now *reports* errors instead of raising them.
- **2026-08-03** — Lua 5.5.1, the current release.
- **2026-08-25** — Lua 5.4.9 released, and lua.org states plainly: "**There will be no further releases of Lua 5.4.**" The 5.4 line is closed; 5.5 is the maintained branch.
- **Ecosystem lag is the real story of this delta.** Downstream C++ bindings have not followed. vcpkg's `lua` port is already at 5.5.1, but **sol2 does not support Lua 5.5** and has no commits since 2025-03-07 (see `sol2.md`). An embedder moving to 5.5 today either drops sol2 or stays on 5.4.
- No licence change (MIT throughout), no governance change (still PUC-Rio / LabLua, still Roberto Ierusalimschy as sole public committer), no fork of consequence.
- Observed but not announced: an HTML comment on lua.org/versions.html reads "We are getting ready to release Lua 5.5.2." — i.e. a 5.5.2 is staged but not out as of 2026-09-06. **Still not out on 2026-12-26**: 5.5.1 is the current release and lua.org/work lists no release candidate, while `master` (last commit 2026-12-16) carries fixes for bugs found since 5.5.1 — among them "Finalizer can close file while it is being read", "Coroutine cannot close itself unrestrictedly" and "'debug.getlocal' can do invalid memory access".

## Sources
- https://www.lua.org/manual/5.4/manual.html and https://www.lua.org/manual/5.5/manual.html (`lua_Hook`) — retrieved 2026-10-09; also `manual/manual.of` in https://github.com/lua/lua at `0b29f40` — supports: count and line hooks may yield
- https://www.lua.org/versions.html — retrieved 2026-09-06 — supports: latest_release, all release dates, 5.4 end-of-life statement, 5.5 feature list, first_release (1.0/1.1 history), staged 5.5.2 comment
- https://www.lua.org/about.html — retrieved 2026-09-06 — supports: footprint (390K/1.5M tarball, ~32000 lines of C, 293K interpreter + 484K library), license, developers (PUC-Rio/LabLua), notable_users, performance claim
- https://www.lua.org/manual/5.5/manual.html — retrieved 2026-09-06 — supports: api_style, stack model, `lua_CFunction` example, longjmp-vs-C++-exceptions statement, reentrancy/thread-safety statement, `lua_sethook`/`LUA_MASKCOUNT`, `lua_setallocf`/`lua_newstate` allocator+seed, `luaL_openselectedlibs`, `_ENV`/`load` env, §2.2 `global` declaration semantics, §8 incompatibilities (full C API break list), §9 grammar
- https://www.lua.org/manual/5.5/readme.html — retrieved 2026-09-06 — supports: build process, MIT licence, distribution contents (`lua.hpp` in include/), 5.5 change summary
- https://www.lua.org/pil/24.1.html — retrieved 2026-09-06 — supports: the finding that the only complete C example on lua.org is the Lua-5.0-era `lua_open()` program
- https://www.lua.org/ftp/ (+ HTTP `Last-Modified` on each tarball) — retrieved 2026-09-06 — supports: 5.4.5 2023-04-18, 5.4.6 2023-05-02, 5.4.7 2024-06-13, 5.4.8 2025-05-21 file dates; releases_last_24mo
- https://api.github.com/repos/lua/lua — retrieved 2026-09-06 — supports: stars/forks/watchers, open_issues=0, mirror description, default branch
- `git clone --bare --filter=blob:none --shallow-since=2024-09-01 https://github.com/lua/lua.git` — run 2026-09-06 — supports: last_commit 2026-07-23, 224 commits in 24 months, sole author Roberto Ierusalimschy
- https://raw.githubusercontent.com/microsoft/vcpkg/master/ports/lua/vcpkg.json — retrieved 2026-09-06 — supports: packaging (vcpkg `lua` 5.5.1, `cpp` feature)
- https://luarocks.org/ — retrieved 2026-09-06 — supports: modules_plugins, download counts for top rocks
- Local build of `https://www.lua.org/ftp/lua-5.5.1.tar.gz` (gcc, Linux x86-64) — 2026-09-06 — supports: reproduced footprint figures; the three verbatim diagnostics; confirmation that the minimal sample compiles and runs as both C and C++
- https://www.lua.org/versions.html, https://www.lua.org/news.html and https://www.lua.org/work/ — retrieved 2026-12-26 — supports: 5.5.1 (2026-08-03) still the latest release, no 5.5.2 and no release candidate, "There will be no further releases of Lua 5.4" unchanged
- https://github.com/lua/lua and /commits/master.atom — retrieved 2026-12-26 — supports: last_commit 2026-12-16, stars, forks, the unreleased bug fixes
- vcpkg.json (URL as above) and https://raw.githubusercontent.com/conan-io/conan-center-index/master/recipes/lua/config.yml — retrieved 2026-12-26 — supports: vcpkg 5.5.1, Conan 5.5.1

## Unverified
- releases_last_24mo counts *announced* releases (5.4.8, 5.5.0, 5.4.9, 5.5.1 = 4). lua.org/versions.html publishes announcement dates only for the newest release of each line, so 5.4.5–5.4.8 dates come from tarball `Last-Modified` headers, which are file mtimes and may precede the announcement by days (5.5.0's mtime is 2025-12-15 vs an announced 2025-12-22, so the skew is roughly a week).
- Exact number of packages on LuaRocks — the site shows per-rock download counts but publishes no aggregate index size on its front page.
- Whether any of the sandboxing primitives above have been formally audited. PUC-Rio makes no security claim for running untrusted scripts; I found no upstream statement either way, so treat "Lua sandboxing" as an embedder-built property, not an engine guarantee.
