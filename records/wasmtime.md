# Wasmtime

**Status:** maintained (computed as of 2026-12-26) · **Embed score:** 8 · [Overview](../README.md) · [Method](../METHOD.md)

- **id:** wasmtime
- **kind:** runtime
- **homepage:** https://wasmtime.dev/
- **repo:** https://github.com/bytecodealliance/wasmtime
- **license:** Apache-2.0 WITH LLVM-exception
- **first_release:** 2019 (v0.3.0, 2019-08-21; repo created 2017-08-29)
- **latest_release:** v52.0.1 (2026-12-22) — current LTS line: v48.0.12 (2026-12-17)
- **last_commit:** 2026-12-24
- **releases_last_24mo:** more than 100 (102 counted on 2026-09-09, 23 of them `x.0.0` majors; not recounted — v49 to v52 alone added 19 releases)
- **status:** maintained (measured 2026-12-26 against last commit 2026-12-24 on `main`)
- **community:** 19,046 stars, 2,015 forks (observed 2026-12-26); 849 open issues, 173 watchers
  (github.com/bytecodealliance/wasmtime, observed 2026-09-09). Governance is the **Bytecode
  Alliance**, a multi-vendor non-profit — this is the only entrant in this comparison that is
  neither a single-author project nor a single-company project. A predictable release train ships a
  new major every month (on the 20th). **Support window:** an ordinary version is supported for 2
  months; every version that is a multiple of 12 is an LTS release with 24 months of security
  backports — v36 and v48 today. A C++ product that cannot follow a monthly major should pin the LTS
  line.

## C++ integration
- **api_style:** **modern-C++** — and, unusually, *official*. `wasmtime.hh` is a first-party, header-only
  C++17 wrapper over the C API, living in-tree at `crates/c-api/include/`. The standalone
  `bytecodealliance/wasmtime-cpp` repository was folded into the main repo by
  [wasmtime#10582](https://github.com/bytecodealliance/wasmtime/pull/10582); its README is now
  nothing but a "Repository has Moved" notice. A plain C API (`wasmtime.h`, plus the standard
  `wasm.h` C API) ships alongside it.
- **cpp_standard_required:** C++17 ("A header only C++ API is also offered as `wasmtime.hh` … C++17 is
  required." — `crates/c-api/README.md`). The bundled examples compile with `-std=c++20` in their
  own build instructions, but the header's stated requirement is C++17.
- **distribution:** **both** — the C++ layer is header-only, but it is a wrapper over `libwasmtime`,
  which is a compiled Rust static or dynamic library. You always link a binary artifact.
- **packaging:** CMake, two ways. (1) Prebuilt: every GitHub release attaches per-platform C-API archives
  containing `libwasmtime.{a,so,dylib,lib,dll}` plus all `.h`/`.hh` headers. (2) From source:
  `cmake -S crates/c-api -B target/c-api --install-prefix …`, which **requires a Rust toolchain**
  (Rust 1.98.0 or newer since v52) in addition to CMake. No vcpkg port (`wasmtime` and
  `wasmtime-c-api` both 404, 2026-12-26); Conan Center has a `wasmtime` recipe, but its newest version
  is 37.0.0, a line that is out of support.
- **footprint:** **large, and this is a real differentiator against every scripting engine here.** The
  official v52.0.1 C-API release artifacts are **16.0 MB** (`x86_64-linux`, `.tar.xz`) and
  **27.8 MB** (`x86_64-windows`, `.zip`) — compressed, and that is the library plus headers, before
  your guest modules. Wasmtime carries Cranelift, a full optimising code generator. (A
  `examples/min-platform` exists for constrained targets; not evaluated — see Unverified.)
- **embed_score:** **8** — `Func::wrap(store, [](int32_t a, int32_t b) { return a + b; })` is genuinely
  one line, with parameter and result types deduced by template metaprogramming, RAII lifetimes
  (`Engine`, `Store`, `Module`, `Instance`), and an `expected`-shaped `Result<T, E>` / `.unwrap()`
  error channel; what caps it below 9 is not the C++ but the ABI underneath it — WebAssembly's value
  set is `i32/i64/f32/f64/v128` plus opaque references, so there is no class registration to have
  and anything richer than a number crosses the boundary as manual reads and writes into the guest's
  linear memory (`memory.data(store)[0x1003] = 5;` in the official `memory.cc`).
- **register_cpp_function:** `Func::wrap(Store::Context, F f)`, where `F` may be a lambda, a free function
  pointer, a class method, or a callable, with or without a leading `Caller` parameter for reaching
  back into the store and its exports. Return `void`, a value, a `std::tuple<…>` for multi-value
  returns, or `Result<R, Trap>` to raise a trap in the guest. Host functions are passed to
  `Instance::create(store, module, {host_func})` positionally by import order, or registered by
  name through `Linker` (`linker.define(...)`, `linker.define_wasi()`, `linker.instantiate(...)`).
  Official example, verbatim from `examples/multi.cc`:
  `Func::wrap(store, [](int32_t a, int64_t b) -> std::tuple<int64_t, int32_t> { … })`.
- **register_cpp_class:** **none, and none is possible** at the core-wasm level — there are no classes,
  no overloads and no inheritance in the WebAssembly type system. The nearest thing is the
  **component model**, whose C++ headers now exist in-tree
  (`wasmtime/component.hh` → `component/{component,func,instance,linker,types,val}.hh`) and which
  raises the boundary vocabulary to records, variants, lists, strings and resources. Note the
  header is **not** pulled in by `wasmtime.hh` — you include it deliberately, and the corresponding
  `Config` switches (`wasm_component_model`, `wasm_component_model_map`,
  `wasm_component_model_implements`) are opt-in. Maturity of the C++ component surface was not
  assessed — see Unverified.
- **exceptions_across_boundary:** **no exceptions cross, by design.** The API is `Result`-based: every
  fallible call returns `Result<T, E>` (`Module::compile(...).unwrap()`,
  `Instance::create(...).unwrap()`), a guest trap arrives as `TrapResult<std::vector<Val>>` from
  `Func::call`, and a host function signals failure by *returning* `Result<R, Trap>` rather than
  throwing. `linking.cc` shows the idiomatic non-aborting form
  (`if (result) return result.ok(); else … result.err().message()`). Whether a C++ exception thrown
  out of a host callback can safely unwind through Wasmtime's Rust frames is not documented in the
  C++ headers — see Unverified. Wasm's own exception-handling proposal is separately switchable
  (`config.wasm_exceptions(true)`, `exnref` headers present).
- **engine_thread_safety:** yes, with the intended shape shown officially. `examples/threads.cc` shares
  **one `Engine` across 10 `std::thread`s, each constructing its own `Store`**, each instantiating
  the same `Module` and registering its own host functions. `Config::parallel_compilation`,
  `wasm_threads` and `shared_memory` are all switchable, and a `SharedMemory` type exists. So: one
  engine, N stores, N threads — the model most embedders want.

### Minimal sample
Wasmtime ships an official example of exactly this shape; it is `examples/multi.cc` plus
`examples/multi.wat`, and it is reproduced verbatim below (trimmed of the `readFile` helper and the
second, unrelated `round_trip_many` call). It registers a typed host function taking two arguments
and returning values, has the module call it, and reads the results back into C++. It is not named
`add(int,int)` — the closest official `add`-shaped code is `gcd.cc`, which calls a *guest* export
and reads an `i32` back, while `hello.cc` registers a host function that takes and returns nothing.
`multi.cc` is the only official C++ example that does both halves at once.

The script (`examples/multi.wat`) — a text module that imports the host function `f` and calls it:
```wat
(module
  (func $f (import "" "f") (param i32 i64) (result i64 i32))

  (func $g (export "g") (param i32 i64) (result i64 i32)
    (call $f (local.get 0) (local.get 1)))
)
```

The host (`examples/multi.cc`):
```cpp
#include <wasmtime.hh>
using namespace wasmtime;

int main() {
  Engine engine;
  Store store(engine);

  Module module = Module::compile(engine, readFile("examples/multi.wat")).unwrap();

  // Register a C++ host function. Parameter and result types are deduced.
  Func callback_func = Func::wrap(
      store, [](int32_t a, int64_t b) -> std::tuple<int64_t, int32_t> {
        return std::make_tuple(b + 1, a + 1);
      });

  Instance instance = Instance::create(store, module, {callback_func}).unwrap();

  // Call the script's exported function, which calls back into C++
  Func g = std::get<Func>(*instance.get(store, "g"));
  auto results = g.call(store, {Val(int32_t(1)), Val(int64_t(3))}).unwrap();

  std::cout << "> " << results[0].i64() << " " << results[1].i32() << "\n";
}
```
Source: https://raw.githubusercontent.com/bytecodealliance/wasmtime/main/examples/multi.cc and
.../examples/multi.wat — retrieved 2026-09-09.

Two honest caveats about this snippet as a comparison exhibit. First, the "script" here is
WebAssembly *text* (`.wat`) only because `Module::compile` accepts WAT as well as binary — a real
deployment compiles a `.wasm` from C, C++, Rust or Zig, so the authoring loop is a build, not an
edit. Second, everything crossing the boundary is a machine integer; passing a string in either
direction means writing bytes into `memory.data(store)` and passing an offset and a length, as
`examples/memory.cc` does explicitly.

## Language & runtime
- **paradigms:** **not applicable — Wasmtime is not a language.** The guest is any language with a
  WebAssembly backend (C, C++, Rust, Zig, Go, C#, Swift, AssemblyScript, …). Wasmtime is the host
  runtime; it does not define, parse or ship a scripting language.
- **typing:** WebAssembly's static type system — `i32`, `i64`, `f32`, `f64`, `v128`, plus reference types
  (`funcref`, `externref`, `anyref`, `eqref`, `structref`, `arrayref`, `exnref`, all with C++
  headers). Modules are validated before execution.
- **modern_features:** inherited from the guest language. At the *runtime* level, the switchable proposal
  set is the feature list: SIMD and relaxed SIMD, threads and shared memory, bulk memory, multi-value,
  multi-memory, reference types, function references, tail calls, GC, exceptions, wide arithmetic,
  custom page sizes, and the component model (all `Config` setters in `config.hh`).
- **syntax_familiarity_to_cpp:** high in the sense that the guest can be C++ — and irrelevant in the sense
  that nobody reads or writes the `.wasm` itself.
- **coroutines:** from-host. An async API exists (`wasmtime/async.h`, `examples/async.cc`) for suspending
  and resuming guest execution around host futures; `Config::async_stack_keep_resident` sits in the
  pooling allocator config alongside it.
- **suspendable_execution:** yes, two independent mechanisms, both first-class and both with C++ examples.
  **Fuel** (`config.consume_fuel(true)`, `store.context().set_fuel(n)`, `get_fuel()`) is
  deterministic instruction metering — `examples/fuel.cc` runs `fib(n)` until fuel is exhausted and
  prints the fuel consumed per call. **Epoch interruption**
  (`config.epoch_interruption(true)`, `examples/interrupt.cc`) is a cheap wall-clock-style preemption
  from another thread. That embedders get metering *and* preemption without building either is one
  of the genuine advantages of this category over a hand-rolled scripting VM.
- **memory_model:** linear memory owned by the host, bounds-checked, per-store. Growth and totals are
  capped through `Config` / `PoolAllocationConfig` (`max_memory_size`, `total_memories`,
  `total_core_instances`, `max_wasm_stack`, `table_elements`, `total_gc_heaps`, …). The guest brings
  its own allocator inside that memory; a wasm GC heap is available for GC-proposal guests.
- **bytecode_vm:** neither, in the usual sense — Wasmtime is an **optimising AOT/JIT compiler**
  (Cranelift by default, with `Config::strategy`, `cranelift_opt_level`, and a Winch baseline
  compiler as an alternative). Compiled artifacts can be serialised and reloaded
  (`examples/serialize.cc`, `pre_compile.rs`/`run_pre_compiled.rs`), so a host can ship precompiled
  modules and skip compilation at load.
- **stdlib_richness:** not Wasmtime's — the guest's. What Wasmtime supplies is **WASI**, the capability-
  based syscall layer, configured from C++ via `WasiConfig` (`inherit_argv`, `inherit_env`,
  `inherit_stdin/stdout/stderr`, `linker.define_wasi()` in `examples/linking.cc`). Nothing is
  granted by default; every capability is handed over explicitly.
- **modules_plugins:** this is the strongest part of the story. `Linker` resolves imports by
  module/field name across multiple modules (`examples/linking.cc` instantiates two modules and
  wires one into the other), and the component model adds typed, versioned interfaces (WIT) on top.
  Module-as-plugin is the native unit here, not a bolt-on.
- **web_network:** nothing built in beyond WASI's capability-gated sockets/filesystem, and only what the
  host explicitly grants.
- **sandboxing:** **the reason the category exists, and the best-audited implementation in this
  comparison.** Memory is bounds-checked and isolated per store; imports are the *only* way out, so
  a module with no imports can do nothing but compute; capabilities arrive one at a time through
  WASI and the linker; fuel gives deterministic instruction limits and epochs give preemption;
  `PoolAllocationConfig` bounds instances, memories, tables, stacks and GC heaps for multi-tenant
  hosts. Unlike every scripting engine here, this is a runtime whose threat model is *hostile input
  at internet scale*, with named production users behind it (see notable_users) and an established
  CVE/security-release process (four maintenance branches received coordinated patch releases on
  2026-08-20). The honest counterweight: the isolation is at the module boundary, so every host
  function you export is attack surface you own, exactly as with any other sandbox.
  **A second counterweight since autumn 2026: a steep rise in published advisories.** The release
  notes of v49.0.0 to v52.0.1 (2026-09-21 to 2026-12-22) name 69 different GitHub security
  advisories: 23 rated low, 37 moderate, 5 high and **4 critical**. The critical ones are real or
  possible sandbox escapes: a wrong jump target for very large `br_table` instructions on aarch64 with
  default settings, present since 2020 (GHSA-mghf-wjfp-p5xm); jump offsets that overflow in
  gigabyte-sized code (GHSA-wpp4-fx5c-2pjv); spill-slot numbers that wrap in very large functions, on
  all targets (GHSA-grwg-pjfq-cww7); and a guest that can write about 16 KB to the host's native stack
  through an unvalidated async component callback (GHSA-32h6-97mm-8q3c). Among the high ones, the WASI
  filesystem sandbox could be left on Windows (GHSA-f2pq-268w-886c) and by renaming symlinks with a
  trailing slash (GHSA-m9f7-9w4p-gv38). The rest are mostly ways for a guest to abort or exhaust the
  host. All were fixed and
  backported to the supported lines, which is the process working — but it makes following the patch
  releases (thirteen for v48 in four months) part of the cost of the sandbox. Limits also got
  stricter by default: v51 bounds the number of active fibers per store, v49 to v52 correct several
  places where fuel was charged too low.
- **debug_tooling:** `Config::debug_info(true)` emits native DWARF from the guest's DWARF so a native
  debugger can step guest source; `examples/fib-debug` exists for that workflow. Profiling hooks
  ship in `wasmtime/profiling.h`. The C API test suite runs under `gdb` and `rr` per
  `crates/c-api/README.md`. But the C++ *host* debugging story is ordinary C++ debugging plus a
  frozen Rust library in the middle — you are not stepping into Wasmtime, and a guest fault reaches
  you as a `Trap` object, not a stack you can walk in your own debugger by default.
- **diagnostics_quality:** structured rather than narrative. `Result<T, E>::err()` yields an `Error` with
  `.message()`; guest faults yield `Trap`. Compilation errors from `Module::compile` come from
  Wasmtime's validator and are precise about the module, not about anyone's source code — because
  by the time Wasmtime sees the module, the source language and its error messages are gone. This is
  the deep diagnostic cost of the category: **your users' errors are reported by their compiler, not
  by your host**, and the only thing your host can report is a trap.
- **docs_quality:** strong. `docs.wasmtime.dev` (book + C API reference), Doxygen for the C and C++
  headers with the C++ examples wired in as `\example` entries in `wasmtime.hh` itself, twelve
  runnable C++ examples in `examples/` (`hello`, `gcd`, `linking`, `memory`, `multimemory`,
  `interrupt`, `multi`, `anyref`, `externref`, `serialize`, `threads`, `fuel`, `async`) built by a
  CMake project with CTest, and an `ADOPTERS.md` that is specific about who runs it and how.

## Fit
- **best_for:** a C++ host that must execute **untrusted or third-party compiled code** with hard,
  auditable isolation and resource limits — plugin systems, multi-tenant request handlers, data
  transforms, user-supplied logic in a product where the authors are developers with a build
  pipeline. Nothing else in this comparison offers deterministic fuel metering, thread-safe
  preemption, capability-gated syscalls and a decade of hostile-input hardening as stock features.
- **weak_for:** scripting in the ordinary sense — a designer, modder or end user editing a file and
  reloading. There is no script to edit: a `.wasm` is a build artifact, the toolchain is a
  prerequisite, and the value boundary bottoms out at machine integers unless you adopt the
  component model. It is also a heavyweight dependency: a 16 MB C-API artifact and, if you build
  from source, a Rust toolchain inside a C++ build.
- **notable_users:** `ADOPTERS.md` (retrieved 2026-09-09) lists 12 organisations, 11 of them marked
  *production*: Akamai, Cosmonic, DFINITY (Internet Computer canister smart contracts), Embark
  Studios (Rust game engine), Fastly (Compute edge platform), Huawei Cloud, InfinyOn, Microsoft
  (WASI node pools in AKS), Redpanda (Data Transforms), Shopify (Shopify Functions), SingleStore
  (SingleStoreDB Cloud). Outside that file, **Zed**'s extension system loads each extension as a
  wasm *component* into Wasmtime (`Component::from_binary(&this.engine, &wasm_bytes)`,
  `wasmtime::Store::new`, a per-extension WASI context) — verified in Zed's own engineering post.
  **The pattern in that list is the finding:** it is cloud, edge, blockchain and database. There is
  not one desktop application or game engine embedding Wasmtime *from C++* on it, and the
  highest-profile in-process plugin adopter (Zed) is a Rust host.

## Delta since 2023-01
- **The C++ API stopped being a side project.** In January 2023, C++ support was
  `bytecodealliance/wasmtime-cpp`, a small separate repository. It was **merged into the main
  Wasmtime repo** by PR #10582 (2025), and `wasmtime-cpp`'s README is now only a redirect notice.
  `wasmtime.hh` is documented in `crates/c-api/README.md`, shipped in every release artifact,
  Doxygen'd, and exercised by twelve C++ examples and a CTest suite. For an article comparing C++
  embedding options, this is the single most important change in the WebAssembly column: in 2023 the
  honest answer was "there's a C API and an unofficial-ish C++ wrapper"; in 2026 it is "there is an
  official header-only C++17 API in-tree".
- **Version and cadence.** Wasmtime was at v4/v5 in January 2023; the current stable is
  **v52.0.1 (2026-12-22)**, the current LTS **v48.0.12**. **More than 100 releases in the
  last 24 months**, about 24 of them majors — a monthly train with simultaneous security backports to
  the supported branches.
- **v49 to v52 (2026-09-21 to 2026-12-20), seen from C++:** the C and C++ API gained the
  `component-model-implements` feature (v49) and the WIT `map` type (v51, on by default in v52);
  epoch-deadline callbacks receive more state (v50); wide arithmetic is enabled by default (v49);
  the Pulley interpreter back end must now be enabled explicitly on platforms with a native back end
  (v52); precompiled `*.cwasm` files are no longer promised to load across patch releases (v52), so a
  host that ships them has to recompile with every update.
- **The component model arrived, including in C++.** `wasmtime/component/*.hh` now exists in-tree
  (component, func, instance, linker, types, val), with matching `Config` switches. This is the
  proposal that gives the boundary strings, records, variants, lists and resources instead of bare
  integers — i.e. the thing that would make wasm ergonomically comparable to a scripting engine's
  value marshalling. It is present and it is opt-in; `wasmtime.hh` does not include it.
- **Metering and preemption became first-class and C++-visible.** `fuel.cc` and `interrupt.cc` are
  official C++ examples; `set_fuel`/`get_fuel` replaced the older fuel accessors; epoch interruption
  is a `Config` switch. Both are features embedders of scripting VMs usually have to build by hand.
- **Reference types and GC landed.** `anyref`, `structref`, `arrayref`, `exnref` and `eqref` all
  have C++ headers and, for the first three, C++ examples — a type-system expansion that did not
  exist in the 2023 runtime.
- **Winch**, a fast baseline compiler, joined Cranelift as a selectable `Config::strategy`, and
  precompiled-artifact workflows (`serialize.cc`, pre-compile/run-pre-compiled) matured.
- No licence change (Apache-2.0 WITH LLVM-exception throughout), no governance change; the Bytecode
  Alliance still holds the project.

## Sources
- https://github.com/bytecodealliance/wasmtime — retrieved 2026-09-09 — supports: 18,614 stars,
  849 open issues, 1,818 forks, 173 watchers, created 2017-08-29, default branch `main`,
  homepage wasmtime.dev, description.
- https://github.com/bytecodealliance/wasmtime/commits.atom — retrieved 2026-09-09 — supports:
  last_commit 2026-09-09.
- https://api.github.com/repos/bytecodealliance/wasmtime/releases (pages 1–3, per_page=100) —
  retrieved 2026-09-09 — supports: 211 releases listed, first_release v0.3.0 2019-08-21,
  v48.0.0 2026-08-20, v48.0.1 2026-08-24, v49.0.0-rc.1 2026-09-05, 102 releases published since
  2024-09-09, 23 `x.0.0` majors v25.0.0…v48.0.0, simultaneous 2026-08-20 patches to v24/v36/v46/v47.
- https://api.github.com/repos/bytecodealliance/wasmtime/releases/tags/v48.0.0 — retrieved
  2026-09-09 — supports: C-API artifact sizes (16.0 MB linux `.tar.xz`, 28.3 MB windows `.zip`).
- https://raw.githubusercontent.com/bytecodealliance/wasmtime/main/LICENSE and .../Cargo.toml —
  retrieved 2026-09-09 — supports: `Apache-2.0 WITH LLVM-exception`, `rust-version = "1.96.0"`,
  workspace version 50.0.0-dev.
- https://raw.githubusercontent.com/bytecodealliance/wasmtime/main/crates/c-api/README.md —
  retrieved 2026-09-09 — supports: "A header only C++ API is also offered as `wasmtime.hh` … C++17
  is required", prebuilt vs from-source build instructions, CMake+Rust requirement, artifact names,
  CTest/gdb/rr test workflow.
- https://github.com/bytecodealliance/wasmtime-cpp — retrieved 2026-09-09 — supports: "Repository
  has Moved" notice citing bytecodealliance/wasmtime#10582.
- https://raw.githubusercontent.com/bytecodealliance/wasmtime/main/crates/c-api/include/wasmtime.hh
  — retrieved 2026-09-09 — supports: header-only composition, the include list (no
  `component.hh`), the `\example` list of twelve C++ examples.
- .../include/wasmtime/_func_class.hh and .../func.hh — retrieved 2026-09-09 — supports:
  `Func::wrap`, `WasmHostFunc` deduction for lambdas/free functions/methods/`Caller`-first forms,
  `Result<R, Trap>` host returns, `TypedFunc<Params, Results>`, `Func::call` returning
  `TrapResult<std::vector<Val>>`, `Caller::get_export`.
- .../include/wasmtime/config.hh — retrieved 2026-09-09 — supports: `consume_fuel`,
  `epoch_interruption`, `debug_info`, `max_wasm_stack`, `parallel_compilation`, `strategy`,
  `cranelift_opt_level`, the full switchable proposal list, and `PoolAllocationConfig` limits
  (`max_memory_size`, `total_memories`, `total_core_instances`, `total_gc_heaps`, …).
- .../include/wasmtime/component.hh and the `crates/c-api/include/wasmtime/` listing — retrieved
  2026-09-09 — supports: the existence of in-tree C++ component-model headers and the full
  `.hh` header inventory (anyref, arrayref, exnref, externref, structref, tag, wasi, …).
- https://github.com/bytecodealliance/wasmtime/tree/main/examples + the files `hello.cc`,
  `hello.wat`, `gcd.cc`, `gcd.wat`, `multi.cc`, `multi.wat`, `fuel.cc`, `interrupt.cc`,
  `linking.cc`, `memory.cc`, `threads.cc` — retrieved 2026-09-09 — supports: the Minimal sample,
  `Func::wrap` usage, fuel metering loop, `WasiConfig`/`Linker`/`define_wasi`, linear-memory
  `memory.data(store)` access and out-of-bounds traps, one-Engine/ten-threads/one-Store-each model.
- https://raw.githubusercontent.com/bytecodealliance/wasmtime/main/ADOPTERS.md — retrieved
  2026-09-09 — supports: the 12-organisation adopter list and its cloud/edge composition.
- https://zed.dev/blog/zed-decoded-extensions — retrieved 2026-09-09 — supports: Zed loading
  extensions as wasm components into Wasmtime (`Component::from_binary`, `wasmtime::Store::new`,
  per-extension WASI context).
- https://github.com/extism/cpp-sdk (+ commits/releases Atom feeds) — retrieved 2026-09-09 —
  supports: 14 stars, BSD-3-Clause, one release ever (v1.0.0, 2024-01-08), last commit 2024-11-11.
- https://github.com/extism/extism (+ feeds) — retrieved 2026-09-09 — supports: core last commit
  2026-09-02, v1.30.0 2026-06-04.
- https://github.com/extism/go-sdk (+ feeds) — retrieved 2026-09-09 — supports: last commit
  2025-05-14, latest release v1.7.1 2025-03-19.
- https://github.com/bytecodealliance/wasm-micro-runtime (+ feeds, and the
  `core/iwasm/include` listing) — retrieved 2026-09-09 — supports: WAMR-2.4.5 (2026-06-29), last
  commit 2026-09-07, and that its public headers are C only (`wasm_export.h`, `wasm_c_api.h`,
  `lib_export.h`, `aot_export.h`, `gc_export.h` — no `.hh`/`.hpp`).
- https://github.com/wasm3/wasm3 (+ feeds, and the `source/` listing) — retrieved 2026-09-09 —
  supports: v0.9.0 (2026-09-02) as the first tag since v0.5.0 (2022-06-04), last commit 2026-09-05,
  and pure-C headers (`m3_*.h`) only.
- https://github.com/wasmerio/wasmer (+ feeds) — retrieved 2026-09-09 — supports: v7.4.1
  (2026-09-08), last commit 2026-09-08.
- `RELEASES.md` on the branches release-48.0.0 to release-52.0.0 — retrieved 2026-12-26 — supports:
  latest_release, all release dates, the v49 to v52 changes, the 69 advisories and their titles
- https://github.com/bytecodealliance/wasmtime/security/advisories — retrieved 2026-12-26 — supports:
  severity ratings (each of the 69 advisory pages was fetched for its rating; the four critical
  ones were read)
- https://raw.githubusercontent.com/bytecodealliance/wasmtime/main/docs/stability-release.md —
  retrieved 2026-12-26 — supports: monthly train, 2-month support, LTS every twelfth version for 24
  months
- HTTP headers of the v52.0.1 C-API release assets — retrieved 2026-12-26 — supports: artifact sizes
- https://raw.githubusercontent.com/conan-io/conan-center-index/master/recipes/wasmtime/config.yml
  (37.0.0) and the vcpkg 404s — retrieved 2026-12-26 — supports: packaging
- harvest of https://github.com/bytecodealliance/wasmtime — retrieved 2026-12-26 — supports: stars,
  forks, last_commit

## Unverified
- **C++ exceptions unwinding through host callbacks** — the headers document the `Result<R, Trap>`
  return channel but say nothing about what happens if a host lambda *throws*. Since the frames
  between the guest and the callback are compiled Rust, this is a question with a real answer that
  matters to any C++ embedder, and it was not located in the C++ docs. Anyone adopting Wasmtime
  should settle it before designing error handling.
- **Component-model C++ maturity** — `wasmtime/component/*.hh` exists, but no C++ component example
  ships in `examples/` (the component examples there are Rust), `wasmtime.hh` does not include the
  header, and no stability statement for the C++ component surface was found. Since the component
  model is precisely what would fix the "everything is an integer" boundary, its C++ readiness is
  the single Unverified item most likely to change someone's decision.
- **footprint on constrained targets** — the 16.0/28.3 MB figures are release artifacts, verified.
  What a minimal static link actually costs after dead-code elimination, and what
  `examples/min-platform` achieves, was not measured. If small binaries matter, this needs its own
  investigation (and is where WAMR, not Wasmtime, is the category's answer).
- **vcpkg / conan availability** — settled 2026-12-26, see `packaging`.
- **guest-side toolchain effort** — how much work it is to get a real C++ codebase compiling to
  `wasm32-wasip1` (exceptions, threads, the standard library) is not assessed here, and it is the
  cost an embedder actually pays. Treat any "just compile it to wasm" claim as unverified.
- **whether any C++ desktop or game host runs Wasmtime in production** — `ADOPTERS.md` contains no
  such entry and none was found elsewhere. Absence of evidence, but the absence is consistent
  across the adopters file, the Extism C++ SDK's 14 stars, and Zed being a Rust host.

## Category verdict

**Embedding a WebAssembly runtime is, in 2026, a mainstream and well-supported thing for a C++
program to do — and it is still not a substitute for embedding a scripting language.** The runtime
half of the question is settled and the evidence is not close. Wasmtime has an official,
header-only, C++17 API in-tree since `wasmtime-cpp` was folded into the main repository by PR
#10582; `Func::wrap(store, [](int32_t a, int32_t b) { return a + b; })` deduces its own signature,
`Engine`/`Store`/`Module` are RAII values, errors arrive as `Result<T,E>` rather than error codes,
and one `Engine` across N threads with a `Store` each is demonstrated in the shipped
`threads.cc`. On top of that the runtime hands you, as stock configuration switches, the two
things embedders of scripting VMs normally hand-build: deterministic instruction metering
(`consume_fuel` / `set_fuel`, `fuel.cc`) and cross-thread preemption (`epoch_interruption`,
`interrupt.cc`), plus per-instance memory, table, stack and instance caps in
`PoolAllocationConfig`. The project ships 102 releases in 24 months on a monthly major train with
security backports across four maintenance branches at once, under multi-vendor Bytecode Alliance
governance rather than one author or one company. The rest of the category is alive too: WAMR
reached 2.4.5 on 2026-06-29 and is the C-native, small-footprint option; wasmer is at v7.4.1
(2026-09-08); even wasm3, silent since June 2022, cut v0.9.0 on 2026-09-02. Judged as
infrastructure, this is the healthiest column in the whole comparison.

**What it costs is the authoring layer, and who it is right for follows directly from that.** There
is no script. A `.wasm` is a build artifact, so the person writing the extension needs a toolchain,
a build step and a compile-reload loop — the exact property that makes an embedded scripting
language worth having is the one you trade away. The boundary is narrow in the same way: core wasm's
values are `i32/i64/f32/f64/v128` plus opaque refs, so a string crosses as an offset and a length
written into `memory.data(store)` by hand (`memory.cc`), and there is no class registration to
speak of because WebAssembly has no classes. The component model is the fix, its C++ headers now
exist in-tree, and it is opt-in, un-exampled in C++ and unassessed — which is a fair summary of how
finished the ergonomic story is. The dependency is heavy (a 16 MB C-API artifact, or a Rust 1.96
toolchain inside your CMake build), and diagnostics degrade to traps because the guest's source
language, and its error messages, are gone by the time your host sees the module. And the C++ seat
at this table is conspicuously empty: **Extism, the general-purpose plugin framework built on wasm,
has a C++ host SDK with one release in its life (v1.0.0, 2024-01-08), a last commit of 2024-11-11
and 16 stars** — dead by the status rule since 2026-11-11; **WAMR and wasm3 ship no C++
headers at all**, only C; and Wasmtime's own `ADOPTERS.md` is eleven production entries of cloud,
edge, blockchain and database, with not one desktop application or game engine embedding it from
C++, while the flagship in-process plugin adopter, Zed, is a Rust host loading components. So: pick
a WASM runtime when your extension authors are developers, the code is untrusted, and isolation is
worth a build step — plugin marketplaces, multi-tenant transforms, user-supplied business logic.
Do not pick it because you wanted Lua and heard wasm was modern. And note the shape the evidence
points at, because it is the real structural finding: **the sandbox and the scripting language are
separating into two layers.** libriscv makes the same sandboxed-compiled-plugin bet in a smaller,
C++17-native package, and its downstream godot-sandbox closed the authoring gap the wasm ecosystem
has left open — by putting an actual scripting language, SafeGDScript, on top of the sandbox and
compiling it at load time with no toolchain in the user's hands. Nobody has yet done that for a
C++ host on WebAssembly.
