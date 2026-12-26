# JerryScript

**Status:** dormant (computed as of 2026-12-26) · **Embed score:** 2 · [Overview](../README.md) · [Method](../METHOD.md)

- **id:** jerryscript
- **kind:** runtime
- **homepage:** http://jerryscript.net
- **repo:** https://github.com/jerryscript-project/jerryscript
- **license:** Apache-2.0
- **first_release:** 2016 (v1.0 tagged 2016-09-01; repo first commit 2014-07-01 "initial commit with octane")
- **latest_release:** v3.0.0 (2024-12-18) — the first release in **3 years and 11 months** (v2.4.0 was 2021-01-22)
- **last_commit:** 2025-10-08
- **releases_last_24mo:** 1
- **status:** dormant — measured 2026-12-26 against a last commit of 2025-10-08 = **14.6 months** (6–24 months → `dormant`). **Zero commits in 2026.**
- **community:** 7,419 stars · 695 forks (observed 2026-12-26) · 186 watchers · 246 open issues+PRs · Discussions **not** enabled · not archived · created 2015-04-03 (observed 2026-09-07). Governance is the unusual part: copyright is held by the **JS Foundation** ("Copyright JS Foundation and other contributors, http://js.foundation"), contributions require a signed Developer's Certificate of Origin, and the listed chat channel is an **IRC channel on freenode** — a network that effectively ceased to exist in 2021, which is a fair proxy for how long the community links have gone unrevised. Mailing list `(e-mail address removed)`. Contributors since 2024-01-01: 10 distinct people, 46 commits, led by Yonggang Luo (13) and Gergo Csizi (11) — a real, if small, group rather than a single maintainer.

## C++ integration
- **api_style:** pure-C, **but with correct and complete C++ consumability** — better than my prior expectation and better than the group's reputation. Every public header wraps its declarations in `JERRY_C_API_BEGIN` / `JERRY_C_API_END`, macros defined in `jerry-core/include/jerryscript-compiler.h` as `extern "C" {` / `}` under `__cplusplus` and as nothing otherwise. Verified present in all of `jerryscript-core.h`, `-types.h`, `-port.h`, `-snapshot.h`, `-debugger.h`, `-debugger-transport.h` and all 11 `jerry-ext` headers. There is no C++ API — but there is also no `extern "C"` archaeology for the integrator to do.
- **cpp_standard_required:** none. Engine is "Written in C99 for maximum portability" (README).
- **distribution:** lib. Build with `python tools/build.py` or CMake; consume via `pkg-config --cflags --libs libjerry-core libjerry-port libjerry-math` (the exact command the official examples use). Three libraries, not one: `jerry-core`, `jerry-port` (the platform layer you may replace) and `jerry-math` (a bundled libm for platforms without one), plus the optional `jerry-ext` helper library.
- **packaging:** **the thinnest of the three engines.** **No vcpkg port** (`versions/j-/jerryscript.json` → 404). conan-center has `jerryscript` but only up to **2.4.0** — i.e. the 2021 release; the 3.0.0 that shipped in December 2024 has not been packaged there in the 20 months since. Both retrieved 2026-09-07. In practice: vendor it, or build from source.
- **footprint:** **The headline numbers are the reason to consider this engine at all, and two of them are in tension.** README, verbatim: "It can run on devices with less than 64 KB of RAM and less than 200 KB of flash memory" and "258K binary size when compiled for ARM Thumb-2". jerryscript.net repeats "<64 KB RAM" and "<200 KB ROM". The 258 K figure is presumably a full-profile build and the <200 K a reduced one, but no build configuration is attached to either number in any official source, so they cannot be reconciled from the documentation — flagged rather than smoothed over. Configurability is real and fine-grained: `JERRY_GLOBAL_HEAP_SIZE` sets the heap in KB, feature profiles (`es.next` = everything, `minimal` = almost nothing) are selectable at build time, and dozens of `JERRY_*` options switch individual built-ins off. Bundled `jerry-math` removes the libm dependency; no other external dependency.
- **embed_score:** 3 — a pure-C API in which every value is an opaque refcounted `jerry_value_t` the host must `jerry_value_free()` by hand (registering one function takes four values and four frees), and native callbacks receive `(const jerry_call_info_t *, const jerry_value_t[], jerry_length_t)` with all conversion done manually; it earns 3 rather than 2 because `jerry-ext` ships a genuinely useful declarative argument layer (`jerryx_arg_number()`, `jerryx_arg_string()`, `jerryx_arg_native_pointer()` transformation tables instead of hand-unpacking) and an autorelease macro — but that macro, `JERRYX_AR_VALUE_T`, is built on the GCC/clang `__cleanup__` attribute and the docs state "For other compilers, no support has been added yet", so the one RAII-shaped affordance in the project does not work on MSVC and is not C++ RAII in any case.
- **register_cpp_function:** Four API calls and four frees, all C: `jerry_current_realm()` to get the global object, `jerry_string_sz("add")` for the name, `jerry_function_external(add_handler)` to wrap the C function, `jerry_object_set(global, name, func)` to install it — then `jerry_value_free()` on all four results. The handler signature is `jerry_value_t f(const jerry_call_info_t *call_info_p, const jerry_value_t args_p[], const jerry_length_t args_cnt)`; unlike Duktape it does get a real argument array, and `call_info_p->this_value` carries the receiver. `jerry-ext`'s `jerryx_arg_transform_args()` can replace hand-unpacking with a `jerryx_arg_t[]` table of per-parameter validators writing straight into C variables.
- **register_cpp_class:** No C++ class registration. The C mechanism is `jerry_object_set_native_ptr()` / `jerry_object_get_native_ptr()` with a `jerry_object_native_info_t` descriptor carrying a free callback, plus one `jerry_function_external` per method installed with `jerry_object_set`. No overloads, no inheritance mapping, no member exposure. `jerry-ext`'s `properties.h` provides bulk property-registration helpers, and `jerryx_arg_native_pointer()` type-checks a native pointer argument against its `jerry_object_native_info_t` — which is more type safety at the boundary than either QuickJS or Duktape offers, but still hand-written per method.
- **exceptions_across_boundary:** None; the API is C with no exception contract. Errors are *values*: `jerry_value_is_exception(v)` tests any returned `jerry_value_t`, `jerry_exception_value()` unwraps it, and a native handler signals failure by returning an exception value rather than by longjmp or by a status code. There is no documented behaviour for a C++ exception thrown out of a native handler and no `noexcept` boundary; the engine is C99 and unwinding through it is undefined in practice. Notably, JerryScript can be built entirely without the C++ notion of unwinding because it never uses `setjmp`/`longjmp` for user errors the way Duktape does — error propagation is by value all the way up.
- **engine_thread_safety:** **The weakest and least-documented of the three, and this needs to be stated plainly: the word "thread" does not appear anywhere in JerryScript's `docs/` directory.** (Verified by `grep -ri thread docs/*.md` on master, 2026-09-07 — zero hits.) What can be established from the headers instead: by default "JerryScript uses a **statically allocated context** to store the current state of the engine internals" (`docs/01.CONFIGURATION.md`) — i.e. one engine per process, addressed through global state, with `jerry_init()`/`jerry_cleanup()` as bare global calls that take no context handle. To get more than one engine you must build with `JERRY_EXTERNAL_CONTEXT=ON` and implement three port functions yourself: `jerry_port_context_alloc(size)`, `jerry_port_context_free()`, and critically `struct jerry_context_t *jerry_port_context_get(void)` — "Get the currently active context of the engine." **That last function is where thread-safety lives, and the engine delegates it entirely to the embedder:** running N engines in N threads means implementing `jerry_port_context_get()` on thread-local storage, and nothing in the documentation tells you so. A C++ host that wants one engine per worker thread is writing the port layer, and doing it from first principles.

### Minimal sample

**JerryScript has the best embedding documentation in this group by a clear margin** — `docs/03.API-EXAMPLE.md` is a 1,000-line tutorial with eleven numbered, compilable examples (the `[doctest]` markers mean they are compile-tested in CI). No single example does all four steps, but Examples 4, 5 and 10 cover them and the assembly below is mechanical.

```c
/* Assembled from docs/03.API-EXAMPLE.md, Examples 4, 5 and 10.
   https://github.com/jerryscript-project/jerryscript/blob/master/docs/03.API-EXAMPLE.md */
#include <stdio.h>
#include "jerryscript.h"

/* Handler shape verbatim from Example 4; the jerry_value_as_number / jerry_number
   conversion pair verbatim from Example 10 (add_handler). */
static jerry_value_t
add_handler (const jerry_call_info_t *call_info_p,
             const jerry_value_t args_p[],
             const jerry_length_t args_cnt)
{
  double a = jerry_value_as_number (args_p[0]);
  double b = jerry_value_as_number (args_p[1]);
  return jerry_number (a + b);
}

int
main (void)
{
  const jerry_char_t script[] = "add (3, 4);";
  const jerry_length_t script_size = sizeof (script) - 1;

  /* Initialize engine — Example 2 */
  jerry_init (JERRY_INIT_EMPTY);

  /* Register the C function on the global object — verbatim from Example 4 */
  {
    jerry_value_t global_object = jerry_current_realm ();
    jerry_value_t property_name = jerry_string_sz ("add");
    jerry_value_t property_value_func = jerry_function_external (add_handler);
    jerry_value_t set_result = jerry_object_set (global_object, property_name, property_value_func);

    if (jerry_value_is_exception (set_result)) {
      printf ("Failed to add the 'add' property\n");
    }

    jerry_value_free (set_result);
    jerry_value_free (property_value_func);
    jerry_value_free (property_name);
    jerry_value_free (global_object);
  }

  /* Parse and run — verbatim from Example 4 */
  jerry_value_t parsed_code = jerry_parse (script, script_size, NULL);

  if (!jerry_value_is_exception (parsed_code))
  {
    jerry_value_t ret_value = jerry_run (parsed_code);

    /* Read the result back into C — Example 10's conversion, Example 8's type test */
    if (jerry_value_is_number (ret_value))
    {
      printf ("%lf\n", jerry_value_as_number (ret_value));   /* 7.000000 */
    }

    jerry_value_free (ret_value);
  }

  jerry_value_free (parsed_code);
  jerry_cleanup ();
  return 0;
}
```

Compiled, per the official instructions, with
`gcc api-example.c -o api-example $(pkg-config --cflags --libs libjerry-core libjerry-port libjerry-math)`.
The registration block (`jerry_current_realm` → `jerry_string_sz` → `jerry_function_external` → `jerry_object_set` → four `jerry_value_free`s) is byte-for-byte from Example 4 with the name changed; the handler body's conversions are Example 10's; the type-test-then-convert read-back is the idiom Examples 8 and 10 use. **What the sample shows about the API's cost:** eight of the twenty-odd lines are refcount bookkeeping.

## Language & runtime
- **paradigms:** JavaScript — imperative, prototype-based OO with `class`, first-class functions and closures.
- **typing:** dynamic, weak.
- **modern_features:** **materially better than Duktape, and the 3.0 release is why.** README, verbatim: "Full ECMAScript 5.1 standard compliance" and "**ECMAScript 2025 standard compliance is 70%**", citing the kangax compat table. The build ships two feature profiles, `es.next` ("All features are enabled by default") and `minimal`. So `class`, `let`/`const`, arrow functions, template literals, destructuring, generators, `Promise`, `Proxy`, `Symbol`, TypedArrays, `async`/`await` and ES modules are in scope of the `es.next` profile — a JavaScript developer can write recognisably modern code, which is not true of Duktape. The 70 % figure is the project's own and is undated in the README.
- **syntax_familiarity_to_cpp:** high.
- **coroutines:** in-language — generators and `async`/`await` come with the ES2015+ surface. Promise job handling is host-driven (`jerry_run_jobs()`); `JERRY_PROMISE_CALLBACK` is a build option for observing promise state transitions.
- **suspendable_execution:** **stop, not suspend — and it is the best-documented preemption hook in this group.** `jerry_halt_handler(interval, callback, user_p)` installs a callback invoked every `interval` bytecode steps; returning a non-undefined `jerry_value_t` from it aborts the script ("The value will be automatically wrapped into an exception"). Introduced in 2.0 as `jerry_set_vm_exec_stop_callback` and **renamed in 3.0** — a breaking change worth knowing about. The API reference ships a working example whose script is literally `"while(true) {}"` and which aborts after a countdown, which is exactly the runaway-script demonstration an embedder wants and which neither QuickJS nor Duktape provides in its docs.
- **memory_model:** refcount + garbage collection, with an unusually explicit contract — `docs/06.REFERENCE-COUNTING.md` is a whole document about the host's obligations. Heap size is fixed at build time via `JERRY_GLOBAL_HEAP_SIZE` (in KB), and the GC trigger threshold is tunable ("The default value is 1/32 of the total heap size, but not greater than 8192 bytes"). With `JERRY_EXTERNAL_CONTEXT` the host supplies the memory region outright and "Excess allocated space will be used as the engine heap when JerryScript is configured to use it's internal allocator, this can be used to control the internal heap size."
- **bytecode_vm:** register-based bytecode VM, no JIT. **Snapshots** are a first-class feature (`jerryscript-snapshot.h`, `JERRY_SNAPSHOT_SAVE` / `JERRY_SNAPSHOT_EXEC`): precompile JavaScript to bytecode on a host machine, ship only the bytecode, and skip the parser on device entirely — the README lists "Snapshot support for precompiling JavaScript source code to byte code" as a headline feature, and on a 64 KB-RAM target the ability to omit the parser is the point.
- **stdlib_richness:** ECMAScript built-ins only, gated by build profile; no I/O, no filesystem, no console in `jerry-core`. `jerry-ext` supplies opt-in host-side helpers — `print.h`, `repl.h`, `handlers.h`, `sources.h`, `module.h`, `test262.h` — and the platform layer `jerry-port` supplies the primitives (time, `fatal`, I/O) that a target must provide. Peripheral access, which jerryscript.net advertises ("provides access to peripherals from JavaScript"), comes from downstream projects, not from the engine.
- **modules_plugins:** ES modules are supported and documented (`docs/15.MODULE-SYSTEM.md`), with resolution delegated to the host; `jerry-ext`'s `module.h` provides a resolver framework. C-side native modules are registered as objects, not through a dedicated module ABI.
- **web_network:** none in the engine. This is IoT-oriented by design: networking belongs to the downstream runtime (IoT.js was that runtime — see Delta).
- **sandboxing:** **Good primitives, essentially no guidance.** What exists: a build-time fixed heap (`JERRY_GLOBAL_HEAP_SIZE`) that a script cannot exceed, which is a hard memory cap by construction rather than by an installed hook; `jerry_halt_handler` for wall-clock/instruction budget with an official runaway-loop example; feature profiles that let you compile out entire built-ins (build with `minimal` and there is no `Proxy`, no `RegExp`, no `JSON` to attack); no ambient I/O anywhere in `jerry-core`; and host-mediated module resolution. What does **not** exist: any document analogous to Duktape's `sandboxing.rst` — there is no threat model, no hardening checklist, no security policy file in the repo, and no statement anywhere about whether untrusted script is a supported use case. Snapshots deserve the same warning QuickJS states explicitly and JerryScript does not: `JERRY_SNAPSHOT_EXEC` executes precompiled bytecode, and nothing in the docs claims that path is hardened against malformed input. Treat bytecode as trusted-only.
- **debug_tooling:** **a real remote debugger, and the second-best tooling story in this group.** Built-in debugger support is a compile-time option (`docs/07.DEBUGGER.md`) with a documented pluggable transport interface (`docs/13.DEBUGGER-TRANSPORT.md`, `jerryscript-debugger-transport.h`) — websocket and serial transports ship, which is what remote debugging on a microcontroller requires. Client tooling exists but has rotted: the org's `jerryscript-debugger-ts` (last pushed 2018-04-27), `iotjscode` (2022-11-17) and `iotjs-vscode-extension` (2022-12-07) are all dead. Testing infrastructure in-repo includes test262 integration (`jerry-ext/test262.h`) and CI across the platform targets.
- **diagnostics_quality:** errors are ordinary ECMAScript `Error` values carrying message and position; `jerry_source_name()` retrieves "the source name (usually a file name) of the currently executed script or the given function object" from inside a native callback, which is more than the other two offer for host-side error reporting. The API reference documents each error path per function. No rendered end-to-end error example is published — see Unverified.
- **docs_quality:** **the best in this group and one of the better ones in the whole comparison, with a caveat.** Seventeen numbered documents in `docs/`: Getting Started, Configuration (every `JERRY_*` build option with its C/CMake/Python spellings), a ~12,000-line API Reference with a summary, prototype, argument list, *version-introduced* note and worked example per function, an eleven-example embedding tutorial, Internals, Port API, Reference Counting, Debugger, Debugger Transport, Coding Standards, five extension-API references, the Module System, and a Migration Guide. Examples carry `[doctest]` markers so CI compiles them. The caveat is that maintenance has stopped with the code: the Migration Guide still opens "This guide intends to describe the major changes between the JerryScript **1.0 and 2.0** versions" despite 3.0 having shipped in December 2024, and the README's community link is an IRC channel on a network that collapsed in 2021.

## Fit
- **best_for:** A microcontroller-class C or C++ target — tens of kilobytes of RAM, a couple of hundred kilobytes of flash — that needs *modern* JavaScript (classes, promises, modules) rather than ES5, can precompile scripts to snapshots to skip the parser, and wants a remote source-level debugger over serial or websocket.
- **weak_for:** Desktop/server hosts (QuickJS-ng is faster, better packaged and actively released), anything needing several engines or worker threads (you will write the thread-local context port yourself, undocumented), anything needing a package manager (no vcpkg port; conan stops at the 2021 release), and anyone who needs the project to ship a fix this year.
- **notable_users:** **The flagship downstream is dead, and this is the most important ecosystem fact about JerryScript.** jerryscript.net's own banner is "Powering **IoT.js**"; `jerryscript-project/iotjs` (2,599 stars, Apache-2.0) has a last commit of **2021-06-18** — 5.2 years, `dead` — and its only GitHub release is "Release 1.0" from 2017-07-05. Across the entire `jerryscript-project` organisation, `jerryscript` itself is the *only* repository pushed to since 2022; the other ten (`iotjs`, `iotjscode`, `iotjs-modules`, `iotjs-samples`, `iotjs-vscode-extension`, `escargot`, `js-remote-test`, `jerryscript-debugger-ts`, and both test-results repos) were last pushed between 2018 and 2022 and none is archived (observed 2026-09-07). What *is* verifiable is platform reach rather than product adoption: the repo ships maintained-in-tree ports under `targets/os/` for **Zephyr, NuttX, RIOT, Mbed OS and OpenWrt**, and under `targets/baremetal-sdk/` for **Espressif** and **Particle** — and the RIOT target was bumped to release 25.04 as recently as 2025-06-03, which is real evidence that the RTOS integrations were being kept current until the project stopped. Original provenance: Samsung, later contributed to the JS Foundation.

## Delta since 2023-01
All commit data from a full `--filter=blob:none` clone taken 2026-09-07.

- **The window contains exactly one release, and it ended a 47-month drought.** v2.4.0 shipped 2021-01-22; **v3.0.0 shipped 2024-12-18**, three years and eleven months later. It is the only tag in the window and only the seventh tag in the project's history (v1.0 2016-09-01, v2.0 2019-08-01, v2.1.0 2019-10-16, v2.2.0 2020-02-07, v2.3.0 2020-06-12, v2.4.0 2021-01-22, v3.0.0 2024-12-18).
- **3.0 was a real API break, not a version bump.** `JERRY_API_MAJOR_VERSION` is 3; the API reference is littered with "*Renamed in version 3.0*" notes — `jerry_set_vm_exec_stop_callback` → `jerry_halt_handler` and `jerry_set_vm_throw_callback` → `jerry_set_throw_callback` among them. The whole API moved to a `jerry_<noun>_<verb>` naming scheme (`jerry_value_free`, `jerry_object_set`, `jerry_string_sz`, `jerry_function_external`). Anyone reading a pre-2025 JerryScript tutorial is reading code that no longer compiles — and the in-repo Migration Guide still covers 1.0 → 2.0 only, so there is **no official 2.x → 3.x migration document** despite the guide being explicitly updated for the release ("Updated the 'Getting Started' and 'Migration Guide' for the 3.0 release", commit 2024-12-18).
- **The activity shape is: collapse, a release push, then stop.** Commits per calendar year: 2020 = 597, 2021 = 335, **2022 = 33, 2023 = 9, 2024 = 46, 2025 = 2, 2026 = 0**. The 2024 figure is the 3.0 release effort, concentrated in December (the last four commits before the tag are all 2024-12-17/18). After that: two commits in all of 2025 — a RIOT target bump (2025-06-03) and a CMake/AppleClang `ranlib` fix (2025-10-08) — and **nothing at all in 2026**. The engine was released and then set down.
- **Status by the mechanical rule is `dormant`, and unlike Duktape's the label is not misleading.** 11.0 months since the last commit, no 2026 activity, but also no 24-month silence: this is a project that stopped rather than one that died, and the 2024 release proves the contributors can still be assembled.
- **Contributors, not a contributor.** 46 commits since 2024-01-01 from 10 distinct people — Yonggang Luo (13), Gergo Csizi (11), Máté Tokodi (7), László Langó (5), Renáta Hodován (2), winsoft666 (2), and four with one each. Several are the long-standing Szeged/Samsung-lineage maintainers. That is a materially healthier contributor profile than Duktape's, and it did not prevent a 20-month stall.
- **No licence or governance change.** Still Apache-2.0, still "Copyright JS Foundation and other contributors", still DCO-gated, not archived, no deprecation notice, no successor named. The JS Foundation itself merged into the OpenJS Foundation in 2019 — before the window — and the repo's copyright headers were never updated to reflect it (see Unverified).
- **The ecosystem around it decayed faster than the engine.** IoT.js, the runtime jerryscript.net still advertises as what JerryScript powers, has not been touched since 2021-06-18. Every other repo in the organisation is dead. `jerryscript` is the last living thing in its own org.
- **Packaging fell further behind.** conan-center's newest `jerryscript` recipe is 2.4.0 — the 2021 release — twenty months after 3.0.0 shipped, and there is no vcpkg port at all. So the 3.0 API break is not reachable through either C++ package manager; you vendor the source or you build from git.
- **No C++ wrapper emerged.** No maintained third-party modern-C++ binding for JerryScript surfaced in this research, and the project names none. The `extern "C"` correctness and `jerry-ext`'s argument transformers are the whole C++ story.

## Sources
- https://github.com/jerryscript-project/jerryscript — full `--filter=blob:none` clone, `git log`/`git for-each-ref`, retrieved 2026-09-07 — supports: last commit 2025-10-08, zero 2026 commits, per-year commit counts, all seven tag dates, contributor breakdown since 2024, first commit 2014-07-01, the 2024-12-17/18 release cluster and the two 2025 commits
- https://github.com/jerryscript-project/jerryscript/blob/master/README.md — retrieved 2026-09-07 — supports: "less than 64 KB of RAM and less than 200 KB of flash memory", "Full ECMAScript 5.1 standard compliance", "ECMAScript 2025 standard compliance is 70%", "258K binary size when compiled for ARM Thumb-2", C99, snapshot support, Apache-2.0 and JS Foundation copyright, DCO requirement, the freenode IRC link and groups.io mailing list, the documentation index
- https://github.com/jerryscript-project/jerryscript/blob/master/docs/03.API-EXAMPLE.md — retrieved 2026-09-07 — supports: the minimal sample (Examples 4, 5, 10), the `pkg-config` build command, `[doctest]` compile-testing, the eleven-example structure
- https://github.com/jerryscript-project/jerryscript/blob/master/docs/02.API-REFERENCE.md — retrieved 2026-09-07 — supports: `jerry_halt_handler` signature, semantics, the `while(true) {}` example, "*Introduced in version 2.0*", "*Renamed in version 3.0, it was previously known as `jerry_set_vm_exec_stop_callback`*", the parallel rename of `jerry_set_vm_throw_callback`, `jerry_source_name`
- https://github.com/jerryscript-project/jerryscript/blob/master/docs/01.CONFIGURATION.md — retrieved 2026-09-07 — supports: "JerryScript uses a statically allocated context" and the External Context option, `JERRY_GLOBAL_HEAP_SIZE`, the GC-limit default ("1/32 of the total heap size, but not greater than 8192 bytes"), snapshot save/exec options, `JERRY_PROMISE_CALLBACK`, the `es.next` / `minimal` profiles
- https://github.com/jerryscript-project/jerryscript/blob/master/jerry-core/include/jerryscript-port.h — retrieved 2026-09-07 — supports: `jerry_port_context_alloc` / `jerry_port_context_get` ("Get the currently active context of the engine") / `jerry_port_context_free`, the excess-allocation-as-heap note
- https://github.com/jerryscript-project/jerryscript/blob/master/jerry-core/include/jerryscript-compiler.h — retrieved 2026-09-07 — supports: `JERRY_C_API_BEGIN`/`END` defined as `extern "C" {`/`}` under `__cplusplus`
- https://github.com/jerryscript-project/jerryscript/blob/master/jerry-core/include/jerryscript.h and jerryscript-core.h — retrieved 2026-09-07 — supports: `JERRY_API_MAJOR_VERSION 3`, header composition, `JERRY_C_API_BEGIN` usage in every public header (verified by grep across `jerry-core/include/` and `jerry-ext/include/`)
- https://github.com/jerryscript-project/jerryscript/blob/master/docs/09.EXT-REFERENCE-ARG.md — retrieved 2026-09-07 — supports: `jerryx_arg_t` transformation tables, `jerryx_arg_number`/`_boolean`/`_string`/`_native_pointer`/`_object_properties` helpers
- https://github.com/jerryscript-project/jerryscript/blob/master/docs/11.EXT-REFERENCE-AUTORELEASE.md — retrieved 2026-09-07 — supports: `JERRYX_AR_VALUE_T`, the `__cleanup__` implementation and "For other compilers, no support has been added yet"
- https://github.com/jerryscript-project/jerryscript/blob/master/docs/16.MIGRATION-GUIDE.md — retrieved 2026-09-07 — supports: the guide still covers 1.0 → 2.0 only
- https://github.com/jerryscript-project/jerryscript/tree/master/targets — retrieved 2026-09-07 — supports: in-tree ports for Zephyr, NuttX, RIOT, Mbed OS, OpenWrt, Espressif, Particle
- `grep -ri thread /docs/*.md` over master — retrieved 2026-09-07 — supports: zero occurrences of "thread" in the documentation
- http://jerryscript.net/ — retrieved 2026-09-07 — supports: "<64 KB RAM", "<200 KB ROM", Apache-2.0, "on-device compilation, execution and provides access to peripherals from JavaScript", "Powering IoT.js", and the absence of any version or dated release information on the site
- https://api.github.com/repos/jerryscript-project/jerryscript — retrieved 2026-09-07 — supports: 7,416 stars, 691 forks, 186 watchers, 246 open issues+PRs, `has_discussions: false`, `archived: false`, created 2015-04-03, `pushed_at` 2025-10-08
- https://api.github.com/orgs/jerryscript-project/repos — retrieved 2026-09-07 — supports: the full org repo list with `pushed_at` dates, `iotjs` last pushed 2021-06-18 with 2,599 stars, no repo archived, `jerryscript` the only one pushed since 2022
- https://github.com/jerryscript-project/iotjs (commits.atom + releases.atom) — retrieved 2026-09-07 — supports: IoT.js last commit 2021-06-18, only release "Release 1.0" 2017-07-05, Apache-2.0
- https://raw.githubusercontent.com/microsoft/vcpkg/master/versions/j-/jerryscript.json — retrieved 2026-09-07 — supports: 404, no vcpkg port
- https://raw.githubusercontent.com/conan-io/conan-center-index/master/recipes/jerryscript/config.yml — retrieved 2026-09-07 — supports: conan-center recipes stop at 2.4.0
- harvest of https://github.com/jerryscript-project/jerryscript, vcpkg and Conan URLs as above — retrieved 2026-12-26 — supports: last_commit and latest_release unchanged, stars, forks, still no vcpkg port, Conan still at 2.4.0
- https://github.com/jerryscript-project/jerryscript/issues/5366 and /issues/5367 and the issue list — retrieved 2026-12-26 — supports: the open heap-buffer-overflow reports, unmerged pull requests of December 2026

## Unverified
- **Whether the project is still maintained in intent.** No roadmap, no pinned issue, no statement from any maintainer, no release-cadence promise anywhere in the repo or on jerryscript.net. The 47-month gap before 3.0.0 proves a long silence is not necessarily terminal for this project, which makes the current 11-month silence genuinely ambiguous rather than merely quiet. **This is the `Unverified` item most likely to change someone's choice of engine**, because JerryScript's whole value proposition (a maintained modern-JS engine for MCUs) collapses if it is not maintained, and the evidence points both ways.
- **How the two official footprint numbers relate.** "258K binary size when compiled for ARM Thumb-2" and "less than 200 KB of flash memory" appear in the same README bullet list with no build configuration attached to either. The engine was not built for this record, so it is open which profile produces which figure or whether one is stale. Anyone choosing on footprint must measure.
- **The "ECMAScript 2025 standard compliance is 70%" figure.** Stated in the README without a date, a measurement method or a link to a result set beyond a generic pointer at the kangax compat table. The README was last edited 2024-12-18, so the number is at best a December-2024 measurement of a spec year that had not yet closed. Directionally useful, not citable as a current figure.
- **`notable_users` beyond platform ports.** No first-party user list exists; IoT.js, the only product the project itself names, is dead.
- **Governance after the JS Foundation.** Copyright headers still read "Copyright JS Foundation and other contributors, http://js.foundation". The JS Foundation and Node.js Foundation merged into the OpenJS Foundation, but I did not verify from a primary OpenJS source whether JerryScript was carried over as a hosted project, remains under any foundation's governance, or reverted to its contributors. Given that the DCO and the copyright line are the project's only governance artifacts, this matters for anyone doing licence diligence.
- **Whether `JERRY_SNAPSHOT_EXEC` is hardened against malformed bytecode.** The docs describe snapshots as a size/startup optimisation and say nothing about trust. By analogy with QuickJS — which states outright that untrusted bytecode is equivalent to untrusted native code — the safe assumption is that JerryScript snapshots are trusted-input-only, but that is inference, not a sourced statement.
- **Open memory-safety reports.** Issues #5366 and #5367 (2026-11-27) report heap buffer overflows in the parser's lexer, found with AddressSanitizer on the current `master`; both are open, and pull requests sent in December 2026 (#5370 to #5373) are unmerged. With no commit since 2025-10-08 nobody is applying fixes. This matters for a host that parses untrusted source.
- **CVE history.** Not queried against NVD in this research. The repo has no `SECURITY.md` and no security-reporting policy, which is itself notable for an engine marketed at connected devices, but the absence of a policy is not evidence about the absence of vulnerabilities.
