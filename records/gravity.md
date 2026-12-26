# Gravity

**Status:** maintained (computed as of 2026-12-26) · **Embed score:** 2 · [Overview](../README.md) · [Method](../METHOD.md)

- **id:** gravity
- **kind:** language
- **homepage:** https://gravity-lang.org/
- **repo:** https://github.com/marcobambini/gravity
- **license:** MIT
- **first_release:** 2017 (repo created 2017-02-24; oldest surviving tag `0.2.8`, 48 tags in total)
- **latest_release:** 0.9.9 (2026-10-11) — "Security and bug-fix release", like 0.9.8 (2026-08-05) before it
- **last_commit:** 2026-11-16
- **releases_last_24mo:** **6** (0.9.0, 0.9.5, 0.9.6, 0.9.7, 0.9.8, 0.9.9 — all of them in 2026)
- **status:** **maintained** — measured 2026-12-26 against the last commit on `master` (2026-11-16) = 40 days
- **community:** 4,602 stars · 239 forks (observed 2026-12-26) · 34 open issues (GitHub API, 2026-09-08) · not archived. GitHub Discussions is the stated venue; there is no forum, mailing list or chat. The project wiki is used only "to keep track of external projects related to Gravity" and lists a .NET binding, four syntax highlighters and two OS packages — **and no C++ binding of any kind**.

## The 4.5-year gap — verified, and the scout's framing needs one correction

**The release gap is real and the dates are exact.** Publication timestamps from the GitHub releases page (`<relative-time datetime=…>`, which is the *published* date, not the Atom `<updated>` edit date):

| Release | Published |
|---|---|
| 0.8.5 | 2021-07-22T08:38:58Z |
| **— 1,647 days · 4.51 years —** | |
| 0.9.0 | 2026-01-24T08:29:03Z |
| v0.9.5 | 2026-02-23T12:25:42Z |
| 0.9.6 | 2026-04-14T12:06:14Z |
| 0.9.7 | 2026-04-14T13:04:59Z |
| 0.9.8 | 2026-08-05T13:56:29Z |
| 0.9.9 | 2026-10-11T12:04:42Z |

Six releases in 2026, confirmed. (Note the version jump: **there are no 0.9.1–0.9.4 tags** — 48 tags exist and the sequence goes 0.9.0 → `v0.9.5`, with the `v` prefix appearing on that one tag and nowhere else. Also, 0.8.4 is a tag but was never published as a release, which is why it appears in the Atom feed and not on the releases page.)

**The correction: it was a release silence, not a development silence.** The repo was never actually dead. Commits on `master` during the gap, from the API: 2021-07-22 (0.8.5), then 2022-11-07 ×3 ("Replaced unsecure printf with snprintf", "Fixed #394"), 2022-12-08, 2023-08-18 ×6 (docs/CSS plus "File instance read now returns NULL when zero characters are read"), 2024-05-31 ×2 ("Fixed a rare memory leak", "Fixed a possible memory leak"), 2025-04-13/14 (PR #431, Makefile dependencies) — and then nothing until 2026-01. So roughly two to six commits a year by the original author, never tagged. By the status rule the project was **dormant** through most of that window and would have measured **`dead` only briefly** — the longest actual commit gap is 2025-04-14 → 2026-01-24, about 9 months.

That also explains an oddity a careful reader will hit: **`CHANGELOG.md`'s year headings do not match the release dates.** It labels `[0.9.0] - 2023`, `[0.9.5] - 2024`, `[0.8.5] - 2022`, while the tags say 2026-01-24, 2026-02-23 and 2021-07-22. The changelog entries for 0.9.0 (issue #394, the `snprintf` change, `File.read()` returning null, PR #431's Makefile fix) correspond one-for-one to the 2022–2025 trickle of commits, so the file appears to have been reconstructed retroactively during the revival and dates the *work*, not the *release*. **Trust the tags; the CHANGELOG years for anything before 0.9.6 are wrong.**

## C++ integration
- **api_style:** **pure-C** — C99, zero dependencies beyond stdlib. Two headers carry the public API: `src/compiler/gravity_compiler.h` (front-end) and `src/runtime/gravity_vm.h` (back-end); `gravity_macros.h` / `gravity_vmmacros.h` carry the value macros. Everything is `GRAVITY_API`-exported free functions over opaque structs.
- **cpp_standard_required:** none — it is a C library. Build flags are `-std=gnu99 -fgnu89-inline -fPIC -DBUILD_GRAVITY_API` (`CLAUDE.md`, Build Commands). Consuming it from C++ needs nothing but the headers; the headers a host includes carry their own `extern "C"` guards (`gravity_vm.h` and `gravity_compiler.h`, checked in 0.9.8 and 0.9.9 on 2026-12-26; an earlier version of this record said they had none, which was wrong).
- **distribution:** both — `make lib` builds `libgravity.dylib/.so/.dll`, `make staticlib` builds `libgravity.a` (the static target was added 2026-08-05), or vendor `src/` directly. Also `cmake -B build`, with `-DBUILD_CLI=OFF` to build the library alone.
- **packaging:** **CMake and Make only.** There is **no vcpkg port** (`ports/gravity/vcpkg.json` → 404) and **no Conan Center recipe** (`recipes/gravity/config.yml` → 404), both checked 2026-09-08. The only distro packages the project itself points at are the Arch AUR `gravity-lang-git` and OpenBSD's `pkg_add gravity`.
- **footprint:** publisher claim — "The VM code is about 6.5K lines long, the multipass compiler code is about 10K lines and the shared code is about 4.7K lines long. The compiler and virtual machine combined add less than 200KB to the executable on a 64-bit system" (README). *(vendor-reported, unverified — nothing was built or measured.)* The compiler and VM are separable: bytecode compiles to a JSON executable that the VM can run without the front-end linked in.
- **embed_score:** **2** — the top of the pure-C band and no higher: native functions receive a real `gravity_value_t *args` **array** with `nargs` rather than a numbered stack, which is genuinely less error-prone than slot-based engines, but there is no C++ layer at all, every value crosses through `VALUE_FROM_INT` / `GET_VALUE` / `RETURN_VALUE` macros with the host doing all type checking by hand, and exposing a C++ class means hand-building a metaclass pair, stuffing the object into an `xdata` void pointer and wiring a `bridge_free` delegate to destroy it.
- **register_cpp_function:** Signature is `bool f(gravity_vm *vm, gravity_value_t *args, uint16_t nargs, uint32_t rindex)`; `args[0]` is `self`, so real parameters start at `GET_VALUE(1)`; you return through `RETURN_VALUE(VALUE_FROM_INT(x), rindex)` or `RETURN_NOVALUE()`, and the `bool` reports success. Binding is `gravity_class_bind(c, "name", NEW_CLOSURE_VALUE(f))` followed by `gravity_vm_setvalue(vm, "Name", VALUE_FROM_OBJECT(c))`. **The documented route always goes through a class** — every official example binds the native function as a method on a `gravity_class_t`, and the script declares `extern var Foo;` so the compiler tolerates a symbol the VM will supply later. No documented way to register a bare global function.
- **register_cpp_class:** Manual, via `gravity_class_new_pair(vm, "Rectangle", NULL, 0, 0)` plus `gravity_class_get_meta()` to attach the constructor under `GRAVITY_INTERNAL_EXEC_NAME`. Computed properties exist (`computed_property_create(NULL, NEW_FUNCTION(get), NEW_FUNCTION(set))`). The C++ instance lives behind `gravity_instance_setxdata(instance, ptr)` and is destroyed in the delegate's `bridge_free` callback. **No overload resolution, no inheritance mapping, no automatic member exposure** — the repo's own C++ example comments say so out loud: "the right way to proceed here would be to check for nargs first and then check if each parameter is of the right type and then bind parameters to the cpp call (using the std::bind method)", i.e. the example does not actually do argument marshalling.
- **exceptions_across_boundary:** No C++ exception contract — the engine is C. A native function reports failure by returning `false` after `gravity_vm_seterror(vm, fmt, …)`; script-side errors and compiler errors both surface through one delegate callback, `error_callback(vm, error_type, description, error_desc, xdata)` with `error_type` in `{NONE, SYNTAX, SEMANTIC, RUNTIME, WARNING, I/O}`. Letting a C++ exception escape a bound function back into the C VM is undefined and undocumented.
- **engine_thread_safety:** **Not documented.** `gravity_vm_new` / `gravity_vm_free` create independent VM instances and the VM struct in `ARCHITECTURE.md` holds all execution state (fiber, context hash, pc, GC lists) with no visible globals — but `gravity_core_free()` is a *process-wide* teardown of the shared core classes, and both 0.9.8 bug reports #442 ("optional classes never released", "core reference leaked by every `gravity_compiler_run`") were about refcounting on exactly that shared core. `ARCHITECTURE.md` (56 KB, twelve sections) contains **no occurrence of the word "thread"**. Treat N-VMs-in-N-threads as unproven. See Unverified.

### Minimal sample

**Finding: an official end-to-end example exists, and it is good — but it registers the function as a *method on a class*, not as a free `add(int,int)`.** The block below is the whole of `docs/extending.md`'s example, verbatim apart from the elided `report_error` body; it does exactly the four required steps (create engine → register a C function → run a script that calls it → read the result back). Gravity's own name for the function is `sum`, and it is reached from the script as `Foo().sum(30, 40)`.

```c
// VERBATIM from https://github.com/marcobambini/gravity/blob/master/docs/extending.md
// ("Extending Gravity" — retrieved 2026-09-08). Only the report_error body is elided.
#include "gravity_compiler.h"
#include "gravity_macros.h"
#include "gravity_core.h"
#include "gravity_vm.h"
#include "gravity_vmmacros.h"

// notice the usage of the extern clause to tell compiler (the front-end) that the
// Foo object will be registered later by the back-end (the VM)
const char *source_code = " \
extern var Foo; \
func main () {   \
    var c = Foo();  \
    return c.sum(30, 40);   \
}   \
";

static bool sum (gravity_vm *vm, gravity_value_t *args, uint16_t nargs, uint32_t rindex) {
    // SKIPPED: check nargs (must be 3 because arg[0] is self)
    gravity_value_t v1 = GET_VALUE(1);
    gravity_value_t v2 = GET_VALUE(2);

    // SKIPPED: check that both v1 and v2 are int numbers
    RETURN_VALUE(VALUE_FROM_INT(v1.n + v2.n), rindex);
}

void setup_foo (gravity_vm *vm) {
    // create a new Foo class
    gravity_class_t *c = gravity_class_new_pair (vm, "Foo", NULL, 0, 0);

    // allocate and bind bar closure to the newly created class
    gravity_class_bind(c, "sum", NEW_CLOSURE_VALUE(sum));

    // register class c inside VM
    gravity_vm_setvalue(vm, "Foo", VALUE_FROM_OBJECT(c));
}

int main (void) {
    // setup a delegate struct
    gravity_delegate_t delegate = {.error_callback = report_error};

    // allocate a new compiler
    gravity_compiler_t *compiler = gravity_compiler_create(&delegate);

    // compile Gravity source code into bytecode
    gravity_closure_t *closure = gravity_compiler_run(compiler, source_code, strlen(source_code), 0, true, true);

    // allocate a new Gravity VM
    gravity_vm *vm = gravity_vm_new(&delegate);

    // transfer memory from the compiler (front-end) to the VM (back-end)
    gravity_compiler_transfer(compiler, vm);

    // once memory has been trasferred, you can get rid of the front-end
    gravity_compiler_free(compiler);

    // register my Foo class inside Gravity VM
    setup_foo(vm);

    // execute main closure
    if (gravity_vm_runmain(vm, closure)) {
        // retrieve returned result
        gravity_value_t result = gravity_vm_result(vm);

        // dump result to a C string and print it to stdout
        char buffer[512];
        gravity_value_dump(vm, result, buffer, sizeof(buffer));
        printf("RESULT: %s\n", buffer);
    }

    // free VM and core libraries (implicitly allocated by the VM)
    gravity_vm_free(vm);
    gravity_core_free();

    return 0;
}
```

Two things to notice, because they are what the side-by-side comparison is for. First, the *four-line* compile-and-run preamble (`compiler_create` → `compiler_run` → `vm_new` → `compiler_transfer` → `compiler_free`) is fixed cost every embedder pays, and the ownership transfer is unusual enough to need its own comment in every official example. Second, the parts marked `// SKIPPED` — argument count and type checking — are the parts a wrapper would generate for you; here they are the reader's homework, and the docs are honest about it.

Gravity also documents calling *into* a script from C (`gravity_vm_getvalue(vm, "mul", …)` → `VALUE_AS_CLOSURE` → `gravity_vm_runclosure(vm, closure, VALUE_FROM_NULL, params, 2)`), which many small engines do not. Source: `docs/embedding.md`.

## Language & runtime
- **paradigms:** procedural, object-oriented (classes, inheritance, nested classes, operator overriding), functional (higher-order functions and classes, closures), and — "thanks to special built-in methods" — prototype-based and data-driven (README)
- **typing:** dynamic
- **modern_features:** closures and higher-order functions; **fibers** (coroutines); string interpolation `"[\(x),\(y),\(z)]"`; operator overriding including `+` and a `String()` conversion hook; enums; modules; **structs (value types)**; `switch`/`case` and ranges; optional semicolons; computed properties; instance `deinit` destructors (0.8.2). No pattern matching, no destructuring, no generics.
- **syntax_familiarity_to_cpp:** **medium** — the README says "modern Swift-like syntax", and it means it: `var`, `func init(a = 0)`, `class Vector { }`, `func + (v)`, `v is Int`, no semicolons. Braces and C-family operators make it readable to a C++ dev on sight, but the declaration syntax is Swift's, not C's.
- **coroutines:** in-language — fibers, with a documented `Fiber` class; `ARCHITECTURE.md` §3.6 describes the fiber model as part of the VM
- **suspendable_execution:** via fibers. There is no documented host-driven "pause the VM and resume it later" primitive equivalent to Lua's `lua_yield`/`lua_resume` from C. *(See Unverified.)*
- **memory_model:** **mark-and-sweep GC** with refcounting on the shared core objects. The GC is tunable from the host: `gcEnabled`, `gcMinThreshold` (default 1 MB), `gcThreshold` (default 5 MB), `gcRatio` (default 0.5) — all through `gravity_vm_set`/`gravity_vm_get`.
- **bytecode_vm:** **register-based bytecode on a stack-based VM** — `ARCHITECTURE.md`: "a classic multi-pass compiler architecture that produces register-based bytecode executed by a stack-based virtual machine with coroutine (fiber) support". Bytecode serialises to a **JSON** executable (`gravity -c file.gravity` → `gravity.g`; `gravity -x gravity.g` runs it), so a shipped product can carry the VM without the compiler.
- **stdlib_richness:** small core (Object, Int, Float, String, Bool, Null, List, Map, Enum, Range, Function, Closure, Class, Fiber) plus **four optional modules — Math, File, JSON, ENV** — and `System`. Since 0.9.7 the optional modules are genuinely optional at compile time: the `GRAVITY_INCLUDE_*` guards are no longer force-defined, so an embedder compiles in only what it wants (issue #426). Built-in JSON serialiser/deserialiser and a built-in unit-test facility (`gravity -t test/unittest`).
- **modules_plugins:** modules are a language feature (README feature list); the host extends the VM by registering classes through the C API. No dynamic plugin loader.
- **web_network:** **none.** No sockets, no HTTP, no async I/O anywhere in `src/optionals/`. File and ENV are the only host-facing modules.
- **sandboxing:** **unusually good for an engine this size, and the revival is why.** The host can cap, through `gravity_vm_set`: `maxCCalls` (nested C calls, default 100), `maxRecursionDepth` (0 = unlimited), `maxBlock`, and — added in 0.9.6 — `maxStack` (`GRAVITY_VM_MAXSTACK`, default 1,048,576 slots / 16 MB), which turned stack overflow from a SIGSEGV into a clean runtime error. GC thresholds are settable, so memory growth is at least observable. Compiling without `GRAVITY_INCLUDE_FILE`/`ENV` removes filesystem and environment access outright. What is still **missing**: any instruction or wall-clock budget — a `while (true) {}` script runs forever, and the repo keeps a `test/infiniteloop/` directory precisely for cases "that must terminate with a runtime error rather than hang". Note also that the 0.9.8 changelog documents four externally-reported crashes reachable from *script or bytecode input* (`x[4444444444444444444] = 0`, malformed JSON executables, over-long numeric literals, a bare trailing `0`); they are fixed, but they are evidence that untrusted input is a young attack surface here, not a hardened one. **0.9.9 (2026-10-11) confirms it:** three memory-safety holes "reachable from any executed Gravity script", two of them rated critical by the project — a heap out-of-bounds write after `List.sorted()` or `List.map()` with "script-controlled values", an out-of-bounds read in the String methods, and a type confusion in `JSON.parse` that gives an arbitrary read. The release notes say: "Embedders that run untrusted scripts, or call JSON.parse on untrusted input, should upgrade."
- **debug_tooling:** a debug disassembler in `src/utils/`; a built-in unit-test runner (`gravity -t`, plus `test/unittest/run_all.sh` with per-test timeouts); fuzzing corpus in `test/fuzzy/`; CI since 2026-08-05 building on gcc and clang across Linux and macOS with an address+undefined-sanitizer job. **No debugger, no breakpoints, no profiler.**
- **diagnostics_quality:** errors carry a type, a file id, a line **and a column**. Real format string from the repo's own example — `printf("%s ERROR on %d (%d,%d): ", type, error_desc.fileid, error_desc.lineno, error_desc.colno)` — producing e.g. `SYNTAX ERROR on 0 (12,5): …`, and for runtime errors `RUNTIME ERROR: Unknown LOADK index` (a real message quoted in the 0.9.7 changelog) or `Not enough memory to resize List.` (0.9.8). One delegate callback handles compiler and runtime errors alike.
- **docs_quality:** **much better than it was, and inconsistent about it.** `ARCHITECTURE.md` is a 56 KB, twelve-section technical description of the whole pipeline — lexer through GC through embedding API — written/rewritten during the revival and genuinely useful. `docs/` carries 30 Markdown pages served by docsify at gravity-lang.org, with dedicated Embedding, Extending and Introspection sections. Against that: the docsify config still stamps every page "**Version 0.9.0**" while the release is 0.9.8, and the CHANGELOG's own dates are wrong (above).

## Fit
- **best_for:** A C or C++ application that wants Swift-flavoured scripting in ~200 KB with no dependencies, a real GC with host-settable limits, fibers, and a compiler it can drop at ship time by shipping bytecode instead — and whose team is fine writing C glue by hand.
- **weak_for:** Anyone who wants a C++ API, a package-manager install, a debugger, threads, or a bus factor above one.
- **notable_users:** **Creo** (https://creolabs.com) — "Gravity is the core language built into Creo", and the README states Gravity "has been developed from scratch for the Creo project in order to offer an easy way to write portable code for the iOS and Android platforms"; Creo and Gravity share an author. **Untold game engine** — listed in the README as using Gravity as its scripting language, with a video timestamp as the evidence offered. Both entries are the project's own claims.

## Delta since 2023-01

In January 2023 Gravity looked like a well-starred project whose last release was eighteen months old. Since then:

- **2023–2025: near-total quiet.** Six commits in 2023 (mostly docsify theme and the `File.read()` null fix), two in 2024 (memory leaks), two in 2025 (a contributed Makefile fix). No releases. A 2023-vintage comparison calling Gravity dormant was right at the time and would have been right for three more years.
- **2026-01-24: 0.9.0**, the first release in 4.5 years, essentially bundling that 2022–2025 trickle — memory leaks, `snprintf`, the Makefile dependencies.
- **2026-02-23: 0.9.5** — "Numerous memory leaks and use-after-free errors throughout the compiler and runtime", GC/value/object-lifecycle memory safety, clang build compatibility, **`ARCHITECTURE.md` rewritten**, README refreshed.
- **2026-04-14: 0.9.6 and 0.9.7**, an hour apart. 0.9.6 is the one that matters for embedders: **stack overflow became a clean runtime error instead of a SIGSEGV**, backed by the new configurable `maxStack` (`GRAVITY_VM_MAXSTACK`, 16 MB default); it also fixed a `$init`-chain infinite recursion caused by dynamic name lookup resolving to an overriding subclass function, and a fiber-stack overshoot. 0.9.7 fixed float precision in JSON bytecode serialisation (`%f` → `%.17g`, which was silently corrupting the `-c`/`-x` bytecode path) and **made the optional modules genuinely optional at compile time**.
- **2026-08-05: 0.9.8**, a security release, and the most informative single day in the project's history. Every issue in it "was found by external reporters fuzzing the compiler and the bytecode loader, and each fix ships with a regression test": a NULL dereference in `gravity_vm_loadbuffer` on a malformed JSON executable, signed-overflow UB in the JSON number parser, pointer-arithmetic UB in the JSON scan loop, a heap OOB read in `parse_number_expression`, a SIGFPE folding `1 % 0.5` (which was *also* silently computing `5.5 % 2.0` as `1` where the VM gives `-0.5`), signed-overflow UB across the Int fast path and the constant folder, and two refcount leaks that meant "`Math`, `File`, `JSON` and `ENV` were leaked by every embedder that created and destroyed a VM". On the same day the project gained **CI at last** — gcc and clang on Linux and macOS plus an address+undefined sanitizer job running the unit tests, the fuzzing corpus and a new `test/loadbuffer/` malformed-input suite — and dropped its CodeQL workflow, which had been pinned to `github/codeql-action@v1`, deprecated since January 2023, "so it kept reporting green without being a current analysis".
- **2026-10-11: 0.9.9**, the second security release in a row: the three holes above (advisories GHSA-gq92-229r-8p96, GHSA-m75h-734r-wc7j, GHSA-c3f8-98q2-cqvr, reported from outside) and a wrong-code bug — the ternary operator returned the condition instead of the value when a branch was a bare local variable (#455). "356/356 unit tests ... pass", with CI on gcc, clang and the address + undefined sanitizers. One documentation commit since (2026-11-16).
- **No C++ layer appeared.** This was a specific question of the research, and the answer is clean. `examples/GravityCpp/` is a **single `main.cpp`, 224 lines, added 2020-03-22 and last touched 2021-05-28** — an Xcode-project sample showing how to hand-wire one `Rectangle` class through `gravity_class_new_pair` / `gravity_class_bind` / `gravity_instance_setxdata` / `bridge_free`, with its own comments admitting it skips argument marshalling. `binding/` contains an Objective-C bridge only, and its README explains that ObjC works because `objc/runtime.h` gives runtime introspection, while "a more manual approach should be followed for other languages that do not offer runtime introspection features". The ecosystem wiki lists a **.NET** binding and no C++ one. So: the bridging layer is real, it is C, and after the revival it is exactly as C as it was in 2021.
- **The revival is one person plus tooling, and the repo says so.** All 2026 commits but one (the ternary fix, an outside contribution of 2026-10-11) are authored by Marco Bambini, the original author. The repo now contains a `CLAUDE.md` (build/test guidance for an AI coding agent) and the 0.9.8 history includes a merge of a branch named `claude/xenodochial-brahmagupta-7367f6`. This is recorded as an observable fact about how the work was done, not as a judgement about it — but it is relevant to the bus-factor question a reader is actually asking, because it does not change the answer: the bus factor is still one.

**The revision this forces.** A 2023 comparison would have written Gravity off, and would have been right on the evidence then. The 2026 fact is not "Gravity was quietly fine all along" — it genuinely was not, and the 0.9.8 fix list shows the state the code was in. It is that **the project came back and the eight months of work went almost entirely into the things an embedder cares about**: memory-safety, resource limits, clean failure instead of crashes, compile-time modularity, a rewritten architecture document, and CI with sanitizers where there had been none. Anyone quoting a pre-2026 assessment of Gravity is quoting a different project. The counterweights to state alongside that: still `0.9.x`, still one maintainer, still no C++ API, still no vcpkg or Conan entry, and a security-hardening story that started this year rather than one that has been running for a decade.

## Sources
- https://github.com/marcobambini/gravity/releases — retrieved 2026-09-08 — supports: **publication** dates for 0.8.0–0.9.8 (`<relative-time datetime>`), the 4.51-year gap, five 2026 releases, 0.8.4 tagged but never published
- https://github.com/marcobambini/gravity/releases.atom — retrieved 2026-09-08 — supports: release names; note its `<updated>` for 0.9.8 is 2026-08-05T20:29:09Z versus the page's published 2026-08-05T13:56:29Z — the edit-vs-publish caveat, observed live
- https://github.com/marcobambini/gravity/commits.atom — retrieved 2026-09-08 — supports: last_commit 2026-08-05, the 2026-08-05 commit burst, the `claude/…` merge branch
- https://api.github.com/repos/marcobambini/gravity/commits?until=… — retrieved 2026-09-08 — supports: the 2021–2025 commit trickle (2022-11-07, 2022-12-08, 2023-08-18, 2024-05-31, 2025-04-13/14) that disproves a *commit* silence
- https://api.github.com/repos/marcobambini/gravity — retrieved 2026-09-08 — supports: created 2017-02-24, 4,564 stars, 239 forks, MIT, language C, not archived
- https://api.github.com/repos/marcobambini/gravity/tags?per_page=100 — retrieved 2026-09-08 — supports: 48 tags, oldest `0.2.8`, no 0.9.1–0.9.4, the lone `v0.9.5` prefix
- https://api.github.com/search/issues?q=repo:marcobambini/gravity+type:issue+state:open — retrieved 2026-09-08 — supports: 34 open issues
- https://raw.githubusercontent.com/marcobambini/gravity/master/README.md — retrieved 2026-09-08 — supports: feature list, Swift-like syntax, footprint claim, build targets, Creo origin, notable_users, docs links, MIT
- https://raw.githubusercontent.com/marcobambini/gravity/master/CHANGELOG.md — retrieved 2026-09-08 — supports: the full 0.9.8 / 0.9.7 / 0.9.6 / 0.9.5 / 0.9.0 / 0.8.x contents, `GRAVITY_VM_MAXSTACK`, the CodeQL removal, the CI addition — and the mismatched year headings
- https://raw.githubusercontent.com/marcobambini/gravity/master/ARCHITECTURE.md — retrieved 2026-09-08 — supports: register-based bytecode on a stack-based VM, the `gravity_vm` struct with `maxccalls` (default 100) / `maxrecursion` / GC thresholds, §8.4 Bridging (`bridge_execute`, `bridge_initinstance`, `bridge_getvalue`/`setvalue`, `xdata`), and the absence of any thread discussion
- https://raw.githubusercontent.com/marcobambini/gravity/master/src/runtime/gravity_vm.h — retrieved 2026-09-08 — supports: the eight `GRAVITY_VM_*` settings keys, `gravity_vm_new/free/setvalue/getvalue/set/get/seterror`
- https://raw.githubusercontent.com/marcobambini/gravity/master/src/shared/gravity_value.h — retrieved 2026-09-08 — supports: `GRAVITY_VERSION "0.9.8"`, `GRAVITY_VERSION_NUMBER 0x000908`
- https://raw.githubusercontent.com/marcobambini/gravity/master/docs/extending.md — retrieved 2026-09-08 — supports: the Minimal sample, verbatim; `gravity_class_new_pair` / `gravity_class_bind` / `NEW_CLOSURE_VALUE` / `gravity_vm_setvalue`; the `extern var` convention
- https://raw.githubusercontent.com/marcobambini/gravity/master/docs/embedding.md — retrieved 2026-09-08 — supports: the compile→transfer→run lifecycle, calling a script function from C via `gravity_vm_getvalue` + `gravity_vm_runclosure`
- https://raw.githubusercontent.com/marcobambini/gravity/master/examples/example.c — retrieved 2026-09-08 — supports: the shipped C embedding example registers no native function
- https://raw.githubusercontent.com/marcobambini/gravity/master/examples/GravityCpp/GravityCpp/main.cpp — retrieved 2026-09-08 — supports: the only C++ artefact in the repo; metaclass/`xdata`/`bridge_free` pattern; computed properties; the self-admitted missing argument marshalling; the `report_error` format string quoted under diagnostics
- https://api.github.com/repos/marcobambini/gravity/commits?path=examples/GravityCpp — retrieved 2026-09-08 — supports: the C++ example was added 2020-03-22 and last modified 2021-05-28 — untouched by the revival
- https://raw.githubusercontent.com/marcobambini/gravity/master/binding/README.md — retrieved 2026-09-08 — supports: `binding/` is an Objective-C bridge; the "manual approach for languages without runtime introspection" statement
- https://github.com/marcobambini/gravity/wiki — retrieved 2026-09-08 — supports: the ecosystem list — a .NET binding, four editor highlighters, Arch AUR and OpenBSD packages, and no C++ binding
- https://raw.githubusercontent.com/marcobambini/gravity/master/CLAUDE.md — retrieved 2026-09-08 — supports: the C99 build flags; the file's existence
- https://gravity-lang.org/ (docsify `index.html`) — retrieved 2026-09-08 — supports: the docs site stamps "Version 0.9.0" while the release is 0.9.8
- `curl -o /dev/null -w %{http_code}` against `microsoft/vcpkg/ports/gravity/vcpkg.json` and `conan-io/conan-center-index/recipes/gravity/config.yml` — run 2026-09-08 — supports: both 404, i.e. no vcpkg port and no Conan recipe
- https://github.com/marcobambini/gravity/releases/tag/0.9.9 — retrieved 2026-12-26 — supports: latest_release, the three advisories, the ternary bug, test counts. (The advisory pages themselves returned 404 to anonymous fetches.)
- `git clone --bare --filter=tree:0 --shallow-since=2026-08-01` and the harvest of https://github.com/marcobambini/gravity — 2026-12-26 — supports: last_commit 2026-11-16, authors, stars, forks
- https://raw.githubusercontent.com/marcobambini/gravity/0.9.9/src/runtime/gravity_vm.h and .../src/compiler/gravity_compiler.h — retrieved 2026-12-26 — supports: the `extern "C"` guards
- vcpkg.json and Conan config.yml URLs as above — retrieved 2026-12-26 — supports: still 404 in both

## Unverified
- **engine_thread_safety** — the most consequential gap in this record for anyone embedding Gravity in a threaded host. Nothing in the README, `docs/`, `ARCHITECTURE.md` (which never uses the word "thread") or `gravity_vm.h` states whether two VMs may run concurrently. The presence of a process-wide `gravity_core_free()` and of two 2026 bugs about refcounts on the shared core classes (#442) is a reason for active suspicion, not reassurance. Determining this needs source reading of `gravity_core.c`, which was out of budget.
- **`extern "C"` guards** — settled 2026-12-26: `gravity_vm.h` and `gravity_compiler.h` have them (see `cpp_standard_required`).
- **suspendable_execution from the host** — fibers are a language-level feature; whether the C API lets the host suspend a running VM and resume it later (the way `lua_yield`/`lua_resume` do) was not established. `gravity_vm_setaborted` exists, but that aborts rather than suspends.
- **footprint** — "under 200 KB, ~21 K lines" is the README's own figure. Nothing was built or measured.
- **notable_users** — Creo and the Untold engine are both the project's claims, and Creo shares an author with Gravity. No independent shipped product using Gravity was identified. For a reader weighing "has anyone but the author bet on this", that is the number they want and it is not available here.
- **CHANGELOG dates before 0.9.6** — flagged in the body. The years given for 0.9.5, 0.9.0 and 0.8.5 contradict the tag dates. The tag dates are used throughout this record; the changelog's are not trusted, and no third source was found to adjudicate which entries belong to which release.
