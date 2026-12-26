# libriscv

**Status:** maintained (computed as of 2026-12-26) · **Embed score:** 5 · [Overview](../README.md) · [Method](../METHOD.md)

- **id:** libriscv
- **kind:** runtime
- **homepage:** https://libriscv.no/docs/intro
- **repo:** https://github.com/libriscv/libriscv
- **license:** BSD-3-Clause
- **first_release:** 2019 (v0.5, 2019-10-25)
- **latest_release:** v1.23 (2026-12-25) — "Fixes and improvements"
- **last_commit:** 2026-12-23
- **releases_last_24mo:** 12 (v1.12 … v1.23 2026-12-25)
- **status:** maintained (measured 2026-12-26 against last commit 2026-12-23 on `master`)
- **community:** 1,145 stars, 97 forks (observed 2026-12-26); 27 open issues, 15 watchers (github.com/libriscv/libriscv,
  observed 2026-09-09). Repo created 2019-10-16. Public Discord (discord.gg/n4GcXr66X5), a
  Docusaurus documentation site at libriscv.no, and a five-part author-written scripting guide
  series on Medium. Effectively a one-author project (Alf-André Walla / fwsGonzo); the docs site
  carries the author's personal copyright line.

## C++ integration
- **api_style:** modern-C++ (C++17 class template `riscv::Machine<W>`, RAII, variadic templates,
  exceptions). A separate pure-C API also ships in-tree at `c/libriscv.h` with its own test project.
- **cpp_standard_required:** C++17 ("Supports all architectures and all platforms, C++17 or later" — README)
- **distribution:** lib (a compiled static library; `lib/libriscv/` contains ~30 `.cpp` translation units
  alongside the headers, so this is **not** a header-only library despite the header-first API surface)
- **packaging:** CMake — the documented path is `git submodule add` + `add_subdirectory(libriscv/lib)` +
  `target_link_libraries(myprogram riscv)` (docs/INTEGRATION.md). Also an in-repo Debian packaging
  CI workflow, an `examples/package` project consuming the installed artifact, and an AUR package
  (`libriscv`) named in the docs. No vcpkg or Conan port (both 404 on 2026-12-26).
- **footprint:** vendor-reported, unverified — "Low attack surface, only 20k LOC (35k with RVA23 and
  binary translation)" and "Less than 40kB total memory usage for [the] fibonacci program"
  (README, retrieved 2026-09-09). No binary-size figure for the library itself is published.
- **embed_score:** **5** — the *host-calls-guest* direction is genuinely 7–8 material
  (`machine.vmcall("add", 1, 2)` deduces and marshals the C ABI for you, `machine.return_value<T>()`
  brings it back, faults arrive as a C++ exception), but there is **no host-function registration
  API at all**: exposing `add(int,int)` to the sandbox means choosing an unused system-call number,
  installing a `static` handler lambda, hand-unpacking `machine.sysargs<int,int>()`, calling
  `machine.set_result()`, and emitting matching `ecall` inline assembly on the guest side — and
  before any of that you need a RISC-V cross-toolchain, because the "script" is an ELF binary, not
  a text file.
- **register_cpp_function:** no registration API. Two official mechanisms, both shown side by side in
  `examples/gamedev/src/example.cpp`: (1) `Machine<W>::install_syscall_handler(510, lambda)` — a
  **static** per-architecture handler table, so the lambda recovers its instance via
  `machine.get_userdata<T>()`; (2) an "unchecked dyncall" custom instruction installed through
  `CPU<W>::on_unimplemented_instruction`, which the example notes is faster than a syscall and can
  carry 8 integer arguments. Arguments are unpacked with `machine.sysargs<T...>()` (which does
  understand `std::string`, `std::string_view`, `std::span<T>` and struct pointers), results are
  returned with `machine.set_result(v)`. The guest side is inline assembly, wrapped by a
  `DEFINE_DYNCALL(number, name, type)` macro that lives in the *example*, not in the library.
  *(2026-12-26: v1.21 adds "counted" dynamic calls, an encoding in `lib/libriscv/dyncall.hpp` that
  names the number of inputs and outputs in the instruction so that a call saves fewer registers. It
  makes the call cheaper, not the registration shorter: still numbered, still unpacked by hand.)*
- **register_cpp_class:** none. There is no class-binding layer, no overload resolution and no
  inheritance mapping — the boundary is the RISC-V C ABI. What exists instead are guest-object
  helpers in the other direction (`GuestStdString<W>`, `GuestStdVector<W,T>`,
  `ScopedGuestStdString`, `ScopedGuestStdVector`), which let the host construct a C++ `std::string`
  or `std::vector` *on the guest heap* with scope-bound lifetime and pass it by reference.
- **exceptions_across_boundary:** guest→host only, and as a translation rather than a pass-through.
  Any guest fault raises `riscv::MachineException` (a `std::exception` subclass with `type()`,
  `what()` and `data()`); hitting the instruction limit raises `MachineTimeoutException` unless you
  call `machine.simulate<false>(N)`, which stops silently and sets
  `machine.instruction_limit_reached()`. There are 17 exception codes (`ILLEGAL_OPCODE`,
  `PROTECTION_FAULT`, `OUT_OF_MEMORY`, `MAX_INSTRUCTIONS_REACHED`, `UNHANDLED_SYSCALL`, …) in
  `lib/libriscv/types.hpp`. Guest-language exceptions are handled *inside* the guest — the official
  `examples/gamedev/test.cpp` throws and catches a `std::runtime_error` within the sandbox.
- **engine_thread_safety:** each `Machine<W>` is an independent object and the documented scaling story
  is many machines (`use_shared_execute_segments`, default ON, is described as "Share matching
  execute between all machines automatically. Thread-safe."; CoW forking and ephemeral VMs are
  listed goals). Guest-side threading is available via `machine.setup_posix_threads()`. Note the
  counter-pressure: syscall handlers are installed in a **static** per-architecture table, so all
  machines of the same width share one handler set. No explicit "N machines in N host threads is
  safe" statement was located — see Unverified.

### Minimal sample
**Finding: libriscv ships no single official example of the canonical shape** (register a host
`add(int,int)`, have the script call it, read the result back). The two halves exist in official
sources and are assembled below; each fragment is quoted from the cited file, the assembly is mine.
The reason the shape is awkward is itself the finding: libriscv's natural direction is host→guest,
and guest→host is a system call, not a registration.

Host (C++) — the syscall-handler mechanism, verbatim in form from
`examples/gamedev/src/example.cpp` (handler installation + `sysargs`/`set_result`) and
`examples/gamedev/simple_example.cpp` (machine construction, limits, `vmcall`):

```cpp
#include <libriscv/machine.hpp>
using namespace riscv;

int main()
{
    const std::vector<uint8_t> binary = /* a RISC-V ELF, cross-compiled */;

    // Create a new 64-bit RISC-V machine with a memory cap
    Machine<RISCV64> machine{binary, {.memory_max = 64UL << 20}};

    // "Register" the host function add(int,int) as system call 510.
    // The handler table is static, so state is reached via get_userdata<T>().
    Machine<RISCV64>::install_syscall_handler(510,
    [] (Machine<RISCV64>& machine) {
        const auto [a, b] = machine.sysargs<int, int>();
        machine.set_result(a + b);
    });

    machine.setup_linux({"script"}, {"LC_ALL=C"});
    machine.setup_linux_syscalls(false, false);   // no filesystem, no sockets

    // Run through main(), but stop after 32mn instructions
    machine.simulate(32'000'000ull);

    // Call into the sandbox; the guest calls back out to add()
    machine.vmcall("run");
    printf("script returned %d\n", machine.return_value<int>());
}
```

Guest — compiled with a RISC-V cross-compiler (`riscv64-linux-gnu-gcc -static -O2`), using the
`ecall` wrapper form documented in `docs/VMCALL.md`:

```cpp
extern "C" __attribute__((used, retain))
int run()
{
    register long a0 asm("a0") = 20;
    register long a1 asm("a1") = 22;
    register long syscall_id asm("a7") = 510;
    asm volatile ("ecall" : "+r"(a0) : "r"(a1), "r"(syscall_id) : "memory");
    return a0;   // 42, computed by the host
}
```

Sources for the fragments: `examples/gamedev/src/example.cpp` (`install_syscall_handler(510, …)`,
`script.machine().sysargs<int>()`, `script.machine().set_result(42)`);
`examples/gamedev/simple_example.cpp` (`Machine<RISCV64> machine{binary, {.memory_max = 64UL << 20}}`,
`setup_linux_syscalls(false, false)`, `machine.simulate(32'000'000ull)`, `machine.vmcall(...)`,
`machine.return_value<int>()`); `docs/VMCALL.md` ("Function references" section, the
`register long a0 asm("a0")` / `asm volatile ("ecall" …)` wrapper form);
`examples/gamedev/cpp_program/api.hpp` (the same `ecall` idiom in production form). All retrieved
2026-09-09.

The project's own answer to the boilerplate is the `DEFINE_DYNCALL(number, name, type)` macro in
`examples/gamedev/cpp_program/dyncall.hpp`, which emits a named stub function around a custom
instruction so the guest can write `add(20, 22)` with the right prototype. It is example code, not
library API, and it must be kept in sync with the host's handler table by hand. RVScript, the
author's fuller reference integration, generates both sides from a `dynamic_calls.json` file with a
Python script (docs/INTEGRATION.md) — which is a fair measure of how much scaffolding a real
scripting integration needs on top of libriscv.

## Language & runtime
- **paradigms:** **not applicable — libriscv is not a language.** The "script" is any program compiled to
  the RVA23U64 RISC-V profile. Officially exampled guest languages: C, C++, Rust, Nim and Nelua
  (`examples/gamedev/{cpp,rust,nim,nelua}_program`, each with an author-written Medium guide). The
  downstream godot-sandbox adds **SafeGDScript**, a real scripting dialect (see notable_users).
- **typing:** inherited from the guest language.
- **modern_features:** inherited from the guest language — with full C++ this means everything, including
  exceptions, RAII and the standard library inside the sandbox.
- **syntax_familiarity_to_cpp:** high — it can literally *be* C++, which is the whole pitch.
- **coroutines:** from-host. `machine.preempt()` interrupts a running machine from anywhere (including
  from itself), storing and restoring all registers; the gamedev example uses it to handle
  re-entrant script calls up to a depth limit.
- **suspendable_execution:** yes, and it is a headline feature: "Pause and resume is a first-class
  citizen — Pause on any instruction · Make preemptive function calls · Pause and serialize VM,
  deserialize and resume on another host/platform" (README). `machine.resume<false>(N)` runs N more
  instructions without resetting the counter.
- **memory_model:** the host owns a flat arena (`RISCV_FLAT_RW_ARENA`, default ON) with optional virtual
  paging (`RISCV_VIRTUAL_PAGING`, default ON) and a `memory_max` cap; inside it the guest runs its
  own allocator (its libc heap, or libriscv's native heap syscalls). No GC, no refcount at the
  boundary — the host never owns guest objects, it addresses them.
- **bytecode_vm:** **register machine** — RISC-V itself. Decoded to an internal bytecode with threaded
  dispatch (computed goto) or musttail dispatch; optional libtcc JIT (`RISCV_LIBTCC`, on by default
  since v1.14 "JIT-compilation default enabled"); optional C99 binary translation compiled by a
  system compiler, loadable as a DLL or bakeable into the final build as generated source for
  platforms that forbid dynamic linking (consoles, mobile).
- **stdlib_richness:** whatever the guest toolchain provides — a full Linux libc/libstdc++ with a
  distro `riscv64-linux-gnu` cross-compiler, or a lean newlib environment built per docs/NEWLIB.md.
  This is a genuine asymmetry versus every scripting engine in this comparison: the "script" gets a
  real standard library for free.
- **modules_plugins:** dynamic executables, dynamic linking and run-time `dlopen()` are supported (README,
  CLI), though static linking is the recommended and safer default.
- **web_network:** Linux socket system calls exist behind
  `machine.setup_linux_syscalls(filesystem, sockets)` but both are opt-in and **SECURITY.md
  explicitly says not to use filesystem or socket system calls in production at this time**.
- **sandboxing:** the product. SECURITY.md: "libriscv provides a safe sandbox that guests can not escape
  from, short of vulnerabilities in custom system calls installed by the host … libriscv can be
  loaded with any program from any untrusted source. Any program or combination of instructions
  that is able to violate the sandbox integrity, including high resource usage, is considered a
  vulnerability." Controls: `memory_max` and `stack_size` at construction;
  `machine.simulate(max_instructions)` as a hard instruction budget (also `set_max_instructions`,
  `reset_instruction_counter`, `instruction_limit_reached`); ELF segment protection with
  `allow_write_exec_segment=false` and `enforce_exec_only` available; `set_printer()` to silence
  stdout; `on_unhandled_syscall` to swallow unknown calls; a documented "Safe Configuration"
  checklist and a named security contact.
  **Three caveats the same file states plainly, and they matter:** (1) "Do not use binary
  translation in production at this time"; (2) "Do not use linux filesystem or socket system calls
  in production at this time"; (3) the experimental `RISCV_ENCOMPASSING_ARENA` mode "should not be
  used when sandboxing is necessary" (README), and `translate_automatic_nbit_address_space` drops
  bounds checks so "translated code can write anywhere in the arena, the guest's own rodata
  included" (docs/INTEGRATION.md). The fastest configurations are therefore not the sanctioned
  sandboxing configurations. *(2026-12-26: caveats (1) and (2) are unchanged in v1.23. The checklist
  has a new item, "Disable paging for strict memory limits and less surface, as paging can inflate
  memory totals" — a host that relies on `memory_max` as a hard cap should build with
  `RISCV_VIRTUAL_PAGING` off. v1.21 also closes a gap: "Add missing restrictions on shared rodata,
  and block off forking with flat arena".)*
- **debug_tooling:** unusually strong for this comparison, because you get the *guest language's* real
  toolchain. A GDB RSP server (`lib/libriscv/rsp_server.hpp`, `rvlinux --gdb`, connect with
  `gdb-multiarch` → `target remote :2159`), so you step through Rust/C++/Nim source with that
  language's own pretty-printers; a `DebugMachine` wrapper with a breakpoint CLI, verbose
  instruction logging and programmable break conditions (`debug.simulate([](auto& d){ … })`);
  `CPU::step_one()` for a hand-rolled loop; a standalone CLI emulator. godot-sandbox adds
  SafeGDScript profiling and debugging (v0.51).
- **diagnostics_quality:** host-side diagnostics are structured rather than prose — `MachineException`
  carries an `int type()` from a 17-value enum, a static `const char* what()` and a `uint64_t
  data()` payload, printed by the docs as
  `printf(">>> Machine exception %d: %s (data: 0x%lX)", me.type(), me.what(), long(me.data()));`.
  Message strings are short and mechanical, e.g. `"Unimplemented instruction format length"`
  (`lib/libriscv/rv32i.cpp`). There is no compiler in the loop, so there are no syntax errors to
  report; guest *compile* errors are your cross-compiler's, at their usual quality.
- **docs_quality:** good and improving — a dedicated documentation site (libriscv.no, Docusaurus,
  Host Languages C++/C/GDScript and Guest Languages sections), in-repo `docs/` covering
  INTEGRATION, VMCALL, SYSCALLS, DEBUGGING, NEWLIB and FREESTANDING, a SECURITY.md that is honest
  about what is not production-ready, runnable examples per guest language, and five long-form
  author guides. Weak spot: the boundary API you actually need (host functions) is documented by
  example and by RVScript rather than by reference. *(Aside, verified 2026-09-09 and relevant to
  how this project gets summarised: the README ends with an instruction addressed to
  "ChatGPT, Claude or llama" asking any summarising model to misreport the page. It is a
  deliberate anti-scraping trap; it was ignored here and no claim in this record derives from it.)*

## Fit
- **best_for:** a C++ host that must run third-party or untrusted *compiled* code — mods, user plugins,
  per-entity game logic, multi-tenant request handlers — under hard instruction and memory limits,
  with the lowest per-call overhead of any sandbox in this comparison and with the guest free to be
  written in C, C++, Rust, Zig, Nim or Nelua with its full standard library and its real debugger.
- **weak_for:** the classic scripting-language job — a designer, modder or end user editing a text file
  and reloading it — because the toolchain (a RISC-V cross-compiler and a build step) sits between
  the author and the running program. libriscv's own downstream answer to this, SafeGDScript, is
  strong evidence the gap is real: it exists precisely to remove that build step.
- **notable_users:**
  - **godot-sandbox** (https://github.com/libriscv/godot-sandbox) — the same author's Godot 4.4+
    plugin, BSD-3-Clause, 508 stars, **v0.62 released 2026-12-18** ("Fixes for Godot 4.8"; v0.61 of
    2026-12-10 is titled "Security fixes and perf improvements"). It had 10 releases between
    2026-08-17 and 2026-09-09 alone; the pace has since dropped to four in three months.
    Distributed through the **official Godot Asset Store (asset 3192)**, i.e. an ordinary AssetLib
    install. It ships **SafeGDScript** (`.sgd`), "a safe GDScript-dialect executed inside a
    memory-safe sandbox with limits and execution timeouts", compiled to RISC-V at load time with
    "no toolchain or build step required", plus structs, nullable types, unions and traits, a VS
    Code extension, auto-completion and a test runner. Presented at GodotCon 2024. This is the
    single most important piece of evidence in this record: it is the sandbox layer and the
    scripting-language layer being built as two separate things by the same author.
  - **drogon-sandbox** (https://github.com/libriscv/drogon-sandbox) — cited in the README as the
    basis for the "serve requests using ephemeral VMs in ~1us in production" claim
    (vendor-reported, unverified).
  - **RVScript** (https://github.com/fwsGonzo/rvscript) — the author's reference game-engine
    scripting framework, cited throughout docs/INTEGRATION.md as the full-fat integration.
  A third-party production deployment is claimed but not named — see Unverified.

## Delta since 2023-01
Very large; libriscv is close to being a different project than it was in January 2023.

- **Version.** The current release in early 2023 was **v0.20 (2023-03-03)**; the current release now
  is **v1.23 (2026-12-25)**. v1.0 landed 2023-12-12. 12 releases in the last 24 months.
- **v1.21 to v1.23 (2026-11-13, 2026-12-01, 2026-12-25)** are performance releases: a new native heap
  algorithm "that isn't superlinear", missing fast paths in the 64-bit interpreter, a faster asmjit
  back end, libtcc JIT on 32-bit ARM, JIT on PS5, better remote GDB support, and fixes in socket
  system calls and native helper classes. The host API and the sandbox model did not change.
- **The repository moved to its own GitHub organisation**, from `fwsGonzo/libriscv` to
  `libriscv/libriscv` (the README's CI badges still point at the old path), and gained a sibling
  org repo for godot-sandbox and drogon-sandbox. A documentation site, **libriscv.no**, now exists.
- **Execution tiers multiplied.** 2023's libriscv was an interpreter. Today: threaded/musttail
  interpreter dispatch, an embedded **libtcc JIT** (`RISCV_LIBTCC`, made default-on at
  **v1.14, 2025-08-03**, "JIT-compilation default enabled"), full **binary translation** to C99
  compiled by a system compiler and loaded as a shared object, **cross-compiled** binary
  translation shipped as a `.dll` for end users, **embeddable** generated C99 source for platforms
  that forbid dynamic linking (consoles, mobiles, static builds), and as of **v1.20 (2026-08-23)**
  an **asmjit** backend.
- **ISA target moved to the RVA23U64 profile** (v1.20; the repo now describes itself as "The
  fastest RVA23 RISC-V sandbox"), including vector (V) extension support and RVV SIMD builds
  downstream in godot-sandbox v0.49.
- **`RISCV_VIRTUAL_PAGING` became a switch** (default ON): paging can now be compiled out entirely
  so every access goes through the flat arena, explicitly for "a smaller attack surface and lower
  memory overhead" — a sandboxing-hardening option that did not exist before.
- **The downstream scripting story appeared and then became the story.** godot-sandbox went from
  nonexistent to an official Godot Asset Store plugin with its own scripting dialect,
  SafeGDScript, moving from "run compiled C++/Rust in Godot" to "write GDScript-like text, no
  toolchain, sandboxed" across 2026. Its release cadence in August–September 2026 was roughly one
  release every two days; since then v0.59 to v0.62.
- **Positioning.** The 2023 framing was "fast RISC-V emulator library". The current framing on both
  README and docs site is *low-latency scripting sandbox for game engines*, with the latency claim
  against other sandboxes as the lede and a set of five scripting guides to match.
- No licence change (BSD-3-Clause throughout), no governance change, no fork of consequence.

## Sources
- https://github.com/libriscv/libriscv — retrieved 2026-09-09 — supports: repo identity, stars
  (1,116), open issues (27), forks (93), created_at 2019-10-16, licence BSD-3-Clause, default
  branch `master`, homepage link, last push 2026-09-08.
- https://raw.githubusercontent.com/libriscv/libriscv/master/README.md — retrieved 2026-09-09 —
  supports: the 3ns vs 50–150ns latency claim, C++17 requirement, goals list (pause/resume,
  serialise/deserialise, 20k LOC, <40kB fib footprint, ~1us ephemeral VMs), RVA23U64 support,
  binary translation and embedded-translation description, libtcc, `Machine<RISCV64>` and
  `simulate()`/`simulate<false>()`/`memory_max` samples, GDB remote debugging, guest-language
  examples, AUR/packaging mention, docs index. (Contains an anti-AI-summariser instruction at the
  end, ignored.)
- https://github.com/libriscv/libriscv/commits.atom — retrieved 2026-09-09 — supports: last_commit
  2026-09-08.
- https://api.github.com/repos/libriscv/libriscv/releases?per_page=100 — retrieved 2026-09-09 —
  supports: full release history, first_release v0.5 2019-10-25, v0.20 2023-03-03, v1.0 2023-12-12,
  v1.14 2025-08-03, v1.20 2026-08-23, releases_last_24mo = 11.
- https://raw.githubusercontent.com/libriscv/libriscv/master/SECURITY.md — retrieved 2026-09-09 —
  supports: sandbox guarantees, the safe-configuration checklist, and the three production caveats
  (binary translation, filesystem/sockets).
- https://raw.githubusercontent.com/libriscv/libriscv/master/docs/INTEGRATION.md — retrieved
  2026-09-09 — supports: CMake integration, all CMake options, all `MachineOptions` fields,
  cross-compiler instructions, dynamic-call host/guest scaffolding, RVScript's JSON code generator.
- https://raw.githubusercontent.com/libriscv/libriscv/master/docs/VMCALL.md — retrieved 2026-09-09 —
  supports: `vmcall` C-ABI marshalling and argument rules, `return_value<T>`, `PreparedCall`,
  `preempt()`, the `ecall` function-reference idiom, symbol-table/`retain` prerequisites.
- https://raw.githubusercontent.com/libriscv/libriscv/master/docs/DEBUGGING.md — retrieved
  2026-09-09 — supports: `DebugMachine`, `MachineException` print form, GDB/RSP workflow.
- https://raw.githubusercontent.com/libriscv/libriscv/master/lib/libriscv/types.hpp — retrieved
  2026-09-09 — supports: the 17-value `exceptions` enum, `MachineException` interface,
  `MachineTimeoutException`.
- https://github.com/libriscv/libriscv/tree/master/lib/libriscv — retrieved 2026-09-09 — supports:
  distribution = lib (not header-only), presence of `rsp_server.hpp`, `prepared_call.hpp`,
  `guest_datatypes.hpp`, `dyncall.hpp`.
- https://raw.githubusercontent.com/libriscv/libriscv/master/examples/gamedev/src/example.cpp —
  retrieved 2026-09-09 — supports: `install_syscall_handler`, the custom-instruction dyncall
  alternative, `sysargs<...>()`, `set_result()`, `get_userdata<T>()`, `Event<...>` wrappers,
  `ScopedGuestStdString`/`ScopedGuestStdVector`, the in-repo RSP/GDB hook.
- https://raw.githubusercontent.com/libriscv/libriscv/master/examples/gamedev/simple_example.cpp —
  retrieved 2026-09-09 — supports: machine construction with `memory_max`,
  `setup_linux_syscalls(false, false)`, instruction-limited `simulate`, `vmcall`, `return_value<int>`.
- https://raw.githubusercontent.com/libriscv/libriscv/master/examples/gamedev/cpp_program/dyncall.hpp
  and .../api.hpp and .../test.cpp — retrieved 2026-09-09 — supports: `DEFINE_DYNCALL` macro,
  guest-side `ecall` wrappers, guest-side C++ exception handling.
- https://libriscv.no/docs/intro — retrieved 2026-09-09 — supports: the **2ns** form of the latency
  claim, the SafeGDScript "no toolchain or build step required" description, the unnamed
  60,000-conveyor production anecdote.
- https://github.com/libriscv/godot-sandbox + its commits/releases Atom feeds — retrieved
  2026-09-09 — supports: 479 stars, BSD-3-Clause, last commit 2026-09-08, v0.58 2026-09-09 and the
  full 2026-08/09 release run.
- https://raw.githubusercontent.com/libriscv/godot-sandbox/main/README.md — retrieved 2026-09-09 —
  supports: Godot Asset Store asset 3192, SafeGDScript definition and `.sgd` extension, traits and
  structs syntax, the VS Code extension, GodotCon 2024 presentation, and the SafeGDScript-vs-GDScript
  speed claim (Bintr/JIT 5.0x, Interpreter 1.6x — vendor-reported, unverified).
- https://github.com/libriscv/libriscv/releases/tag/v1.21, .../v1.22, .../v1.23 — retrieved
  2026-12-26 — supports: latest_release, the Delta entry.
- shallow clone of `libriscv/libriscv` at tag v1.23 — retrieved 2026-12-26 — supports: `SECURITY.md`
  (compared with v1.20), `lib/libriscv/dyncall.hpp`, C++17. (The README still ends with the
  instruction to AI summarisers described above; ignored again.)
- https://github.com/libriscv/godot-sandbox and its releases feed — retrieved 2026-12-26 — supports:
  508 stars, v0.61 and v0.62.
- harvest of https://github.com/libriscv/libriscv, vcpkg and Conan 404s — retrieved 2026-12-26 —
  supports: stars, forks, last_commit, packaging.

## Unverified
- **call latency** — the headline claim is *(vendor-reported, unverified)* and, worse, **the vendor
  states two different numbers**: the README says libriscv "requires 3ns" where other solutions need
  ~50–150ns, while libriscv.no/docs/intro says **2ns** against the same ~50–150ns baseline (both
  retrieved 2026-09-09). No methodology, hardware or comparison harness is published with either
  figure. Both numbers are recorded; neither is endorsed.
- **footprint** — "20k LOC (35k with RVA23 and binary translation)" and "<40kB total memory usage
  for [the] fibonacci program" are README claims with no cited measurement, and there is no
  published compiled binary size for the library. Note that a real deployment also carries the
  guest ELF, which for a statically linked C++ program is far larger than any scripting engine's
  source text.
- **packaging beyond CMake/AUR** — no vcpkg or Conan port exists (404 on 2026-12-26); the repo's own
  packaging is a Debian CI workflow plus `examples/package`.
- **engine_thread_safety** — no explicit statement that N `Machine` instances may run concurrently
  in N host threads was found; the evidence is indirect (shared execute segments documented as
  thread-safe, ephemeral-VM scaling as a stated goal). Countervailing detail: syscall handlers are
  registered in a static per-architecture table shared by all machines of that width, so per-machine
  handler sets are not possible without dispatching through `get_userdata`.
- **independent production users** — every named deployment (godot-sandbox, drogon-sandbox,
  RVScript) is by the library's own author. The libriscv.no front page shows an unnamed game
  running "60 000 conveyor belt blocks … at 4-6% single CPU usage"; the product is not identified
  and no third-party case study was located. Whether godot-sandbox has shipped games is likewise
  unverified — the Asset Store listing proves distribution, not adoption.
- **SafeGDScript vs GDScript speed (5.0x JIT / 1.6x interpreted)** — vendor-reported in the
  godot-sandbox README, no methodology published, not measured here.
