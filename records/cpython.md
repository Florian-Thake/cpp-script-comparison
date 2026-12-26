# CPython

**Status:** maintained (computed as of 2026-12-26) · **Embed score:** 2 · [Overview](../README.md) · [Method](../METHOD.md)

- **id:** cpython
- **kind:** runtime
- **homepage:** https://www.python.org
- **repo:** https://github.com/python/cpython
- **license:** Python-2.0 (PSF License Agreement)
- **first_release:** early 1990s (see Unverified)
- **latest_release:** 3.15.3 (2026-12-08)
- **last_commit:** 2026-12-26
- **releases_last_24mo:** >= 38 (see note)
- **status:** maintained
- **community:** 76,893 stars on github.com/python/cpython (observed 2026-12-26; 9,639 open issues observed 2026-09-06);
  governance by the Python Steering Council via the PEP process (peps.python.org)

Note on `releases_last_24mo`: counted from the python.org FTP directory listing for the
window 2024-12-26 .. 2026-12-26 — 3.15.0 through 3.15.3 (4), 3.14.0 through 3.14.11 (12),
3.13.3 through 3.13.18 (16), 3.12.11 through 3.12.16 (6) = 38, plus security releases of 3.10
and 3.11 and several 3.12.x/3.13.x whose directory mtimes were bulk-rewritten to 02-May-2025
and so cannot be dated from that listing. 38 is a floor, not an exact count.

Version context as of 2026-12-26: 3.15 is the current stable series. 3.15.0 final shipped
2026-10-09 (PEP 790; a third release candidate moved it from 2026-10-01), 3.15.3 on
2026-12-08, 3.15.4 is scheduled for 2027-02-02. 3.14 is still maintained in parallel
(3.14.11, 2026-12-08). 3.14.0 final shipped 2025-10-07 (PEP 745).

## C++ integration
- **api_style:** pure-C
- **cpp_standard_required:** none — the API is C. The official docs state "There is no need to
  recompile Python itself using C++."
- **distribution:** lib — you link against `libpython3.15.so` / `python315.dll` and ship it
- **packaging:** OS package managers, python.org installers, the Windows embeddable ZIP, or a
  source build. There is no vcpkg/conan story because it is not a C++ library.
  Link flags come from `pythonX.Y-config --cflags` and `pythonX.Y-config --ldflags --embed`.
- **footprint:** Windows embeddable package (3.15.3, amd64) `python-3.15.3-embed-amd64.zip` =
  13,724,207 bytes (~13.1 MiB) compressed; arm64 = 13,052,874 bytes. Source tarball
  `Python-3.15.3.tar.xz` = 26,246,652 bytes. The embeddable ZIP contains `python3.dll`,
  `python315.dll`, `python.exe`, `pythonw.exe` and the standard library as pre-compiled
  `.pyc` files in a nested ZIP; Tcl/tk, IDLE, pip and the documentation are excluded.
- **embed_score:** 2 — a pure C API with hand-managed reference counts and borrowed-vs-new
  reference rules, and the official chapter literally titled "Embedding Python in C++"
  contains three sentences of prose and no C++ code at all.
- **register_cpp_function:** a `PyMethodDef` table + a `PyModuleDef` + a `PyInit_*` function,
  registered before `Py_Initialize()` with `PyImport_AppendInittab("emb", &PyInit_emb)`.
  Each function is `PyObject*(PyObject *self, PyObject *args)` and must unpack its own
  arguments with `PyArg_ParseTuple` and build its own return value with `PyLong_FromLong`
  et al. Roughly 25 lines of C for one two-argument function.
- **register_cpp_class:** no official embedding example. Types are declared as a `PyTypeObject` /
  `PyType_Spec` with manual slot tables, `tp_new`/`tp_init`/`tp_dealloc`, and hand-written
  getset descriptors. Overloading does not exist at the C level (one `PyCFunction` per name;
  you dispatch by inspecting the argument tuple). Inheritance is a `tp_base` pointer.
- **exceptions_across_boundary:** no. The convention is a C error protocol: return `NULL` (or `-1`)
  and leave a Python exception set via `PyErr_SetString`/`PyErr_Format`. A C++ exception
  thrown through a `PyCFunction` frame is undefined behaviour — every binding library that
  wraps this API exists partly to translate at that boundary.
- **engine_thread_safety:** three separate mechanisms, all with caveats.
  (1) The GIL: one interpreter, one lock; `PyGILState_Ensure`/`PyGILState_Release` for a
      host thread that wants to call in.
  (2) Sub-interpreters: multiple interpreters in one process, each with its own GIL since
      3.12 (PEP 684); exposed to Python code as `concurrent.interpreters` in 3.14 (PEP 734).
  (3) The free-threaded build: no GIL at all — officially supported (not experimental) as
      of 3.14 via PEP 779, but still an optional, separate build.
  In 3.15 the whole `PyGILState` family, most notably `PyGILState_Ensure()` and
  `PyGILState_Release()`, is **soft deprecated** (PEP 788): existing code keeps working and
  there is no removal plan, but no new `PyGILState` APIs will be added. PEP 788 replaces
  them with interpreter guards, interpreter views, and attach/detach APIs that are safe
  against concurrent interpreter finalization. 3.15.0 final (2026-10-09) shipped this as
  planned. If you are writing new embedding code today, this is the single most important
  API-direction change to know about.

### Minimal sample
**No single official example does the full round trip.** The embedding chapter shows
registration (§1.4) and result read-back (§1.3) in two different programs, and its
"Embedding Python in C++" section (§1.5) contains no code. Both halves, verbatim from the
official docs, are below.

Registration — from *Extending Embedded Python*, `Doc/extending/embedding.rst`
(https://docs.python.org/3/extending/embedding.html#extending-embedded-python):

```c
static int numargs=0;

/* Return the number of arguments of the application command line */
static PyObject*
emb_numargs(PyObject *self, PyObject *args)
{
    if(!PyArg_ParseTuple(args, ":numargs"))
        return NULL;
    return PyLong_FromLong(numargs);
}

static PyMethodDef emb_module_methods[] = {
    {"numargs", emb_numargs, METH_VARARGS,
     "Return the number of arguments received by the process."},
    {NULL, NULL, 0, NULL}
};

static struct PyModuleDef emb_module = {
    .m_base = PyModuleDef_HEAD_INIT,
    .m_name = "emb",
    .m_size = 0,
    .m_methods = emb_module_methods,
};

static PyObject*
PyInit_emb(void)
{
    return PyModuleDef_Init(&emb_module);
}
```

with, before `Py_Initialize()`:

```c
numargs = argc;
PyImport_AppendInittab("emb", &PyInit_emb);
```

and the script side:

```python
import emb
print("Number of arguments", emb.numargs())
```

Result read-back — from *Pure Embedding*, same file, which calls a Python function and
converts the result to a C `long`:

```c
pValue = PyObject_CallObject(pFunc, pArgs);
/* ... */
printf("Result of call: %ld\n", PyLong_AsLong(pValue));
Py_DECREF(pValue);
```

The whole of §1.5 *Embedding Python in C++* reads: "It is also possible to embed Python in a
C++ program; precisely how this is done will depend on the details of the C++ system used;
in general you will need to write the main program in C++, and use the C++ compiler to
compile and link your program. There is no need to recompile Python itself using C++."
That absence of a C++ example in the C++ section is itself the finding.

Interpreter startup, from §1.1 *Very High Level Embedding*, uses `PyConfig` /
`Py_InitializeFromConfig`. Since 3.14, PEP 741 adds a second, simpler embedder-facing
configuration API (`PyInitConfig_Create()` / `PyInitConfig_SetInt()` / `Py_InitializeFromInitConfig()`)
whose defaults are the *Isolated Configuration* — the right starting point for an embedded
interpreter that should ignore the user's environment variables and site directories.

## Language & runtime
- **paradigms:** multi-paradigm — imperative, object-oriented, functional
- **typing:** dynamic and strong, with optional gradual static annotations checked by external
  tools; 3.14 makes annotations lazily evaluated by default (PEP 649 / PEP 749)
- **modern_features:** lambdas, closures, generators, `async`/`await` coroutines, decorators,
  structural pattern matching (`match`/`case`), comprehensions, destructuring/iterable
  unpacking (3.15: also inside comprehensions, PEP 798), type-parameter syntax for generics,
  context managers, metaclasses, full runtime introspection; 3.15 adds explicit lazy imports
  (PEP 810), a `frozendict` built-in (PEP 814) and `sentinel` (PEP 661)
- **syntax_familiarity_to_cpp:** low — significant indentation, no braces, no declarations, no
  compile-time types
- **coroutines:** in-language (`async`/`await`, generators)
- **suspendable_execution:** cooperative only. `async`/`await` and generators suspend at points
  the *script* chooses. A host cannot pre-emptively suspend and resume arbitrary Python code;
  the closest lever is a trace/profile hook (`PyEval_SetTrace`, `sys.settrace`) that runs per
  line or per call and can raise to unwind.
- **memory_model:** reference counting plus a cycle-detecting generational GC. The free-threaded
  build adds deferred reference counting and biased reference counting (PEP 703). Python
  3.14.0–3.14.4 shipped a new incremental GC that was "reverted back to the generational GC
  from 3.13" in 3.14.5 after reports of memory pressure; 3.15 uses the generational GC too.
- **bytecode_vm:** stack. Since 3.11 a specializing adaptive interpreter (PEP 659), enabled in
  free-threaded mode as of 3.14. 3.14 also ships an experimental JIT (PEP 744) in the
  official macOS and Windows binaries, off unless `PYTHON_JIT=1`; the docs put its effect at
  "10% slower to 20% faster, depending on workload", and free-threaded builds do not support
  it at all. In 3.15 the JIT is still called experimental but "significantly upgraded"
  (tracing frontend, basic register allocation): "7-8% geometric mean performance
  improvement" over the standard interpreter on x86-64 Linux, 11-12% on AArch64 macOS
  (vendor-reported, unverified). The official 64-bit Windows binaries use the tail-calling
  interpreter.
- **stdlib_richness:** very large — the "batteries included" standard library, plus the largest
  third-party package ecosystem of any scripting language. This is the reason to embed
  CPython rather than a smaller Python.
- **modules_plugins:** the full import system; `PyImport_AppendInittab` for host-provided builtin
  modules; C extension modules (`.so`/`.pyd`), which are ABI-coupled to the Python minor
  version unless built against the Limited API / Stable ABI. 3.15 adds `abi3t`, a Stable ABI
  variant for free-threaded builds (PEP 803); the 3.15 docs now name meson-python,
  scikit-build-core and Maturin as build tools with `abi3t` support (at the release-candidate
  stage in September 2026 none had it).
- **web_network:** in the stdlib — `socket`, `ssl`, `http.client`/`http.server`, `urllib`,
  `asyncio`, `email`, `json`
- **sandboxing:** **none, and this is a settled question, not an open one.** Embedding CPython
  gives you no defence whatsoever against a hostile script. Three primary sources say so:
  - The Python security model page maintained by core developer Victor Stinner:
    "Don't try to build a sandbox inside CPython. The attack surface is too large. Python
    has many introspection features... The good design is to put CPython into a sandbox,
    not the opposite." It also notes "Once an attacker is able to execute arbitrary Python
    code, the attacker basically gets a full access to the system", and that
    "CPython doesn't verify that bytecode is safe."
  - PEP 578, *Why Not A Sandbox*: "Sandboxing CPython has been attempted many times in the
    past, and each past attempt has failed. Fundamentally, the problem is that certain
    functionality has to be restricted when executing the sandboxed code, but otherwise
    needs to be available for normal operation of Python... There is not yet any feasible
    way to generically determine whether a given operation is 'safe' or not."
  - The same PEP on audit hooks: "This is not sandboxing, as this proposal does not attempt
    to prevent" the behaviour, only to expose it.
  Concretely, for an embedder: there is no instruction limit, no memory cap, no syscall
  isolation, and no supported way to remove `os`, `subprocess`, `socket` or `ctypes` from
  reach — `getattr()` and the `inspect` module make module-stripping a game of whack-a-mole,
  and PEP 578 gives the canonical example that even removing `compile()` breaks importing.
  What you *do* get is **observability**: `PySys_AddAuditHook` / `sys.addaudithook` (PEP 578,
  3.8+) fires on a documented table of events (`exec`, `compile`, `open`, `socket.connect`,
  `subprocess.Popen`, `_winapi.CreateProcess`, ...) and a hook may raise to block an
  operation. PEP 578 is explicit that this "does enable the ability to provide *some* level
  of sandboxing", but that "in most cases the intention is to enable logging rather than
  creating a sandbox". Treat audit hooks as a tripwire, not a wall. If scripts are untrusted,
  the isolation has to be a process boundary, a container, seccomp, or a VM — outside the
  interpreter, as the security page says.
- **debug_tooling:** `pdb`, `sys.settrace` / `PyEval_SetTrace`, `sys.monitoring` (PEP 669),
  `cProfile`/`profile`, `unittest`, `faulthandler`, `tracemalloc`, remote/attach debugging,
  and `sys._jit` introspection for the experimental JIT. 3.15 builds CPython with frame
  pointers by default (`-fno-omit-frame-pointer`) specifically so native profilers and
  eBPF tools can unwind through the interpreter, extension modules and *embedding
  applications* — a direct win for embedders doing mixed native/Python profiling.
- **diagnostics_quality:** excellent, and actively improved every release. From *What's New in
  Python 3.14*:
  ```
  >>> whille True:
  ...     pass
  Traceback (most recent call last):
    File "<stdin>", line 1
      whille True:
      ^^^^^^
  SyntaxError: invalid syntax. Did you mean 'while'?
  ```
  and
  ```
  >>> x = 1 if True else pass
    File "<string>", line 1
      x = 1 if True else pass
                         ^^^^
  SyntaxError: expected expression after 'else', but statement is given
  ```
- **docs_quality:** exhaustive for the language and the C API reference, and thin exactly where an
  embedder needs it most. The Embedding chapter is six short sections; the C++ section has no
  code; the linking section carries an in-file `.. XXX similar documentation for Windows
  missing` comment; and the registration example ends with a `.. TODO: threads, code examples
  do not really behave well if errors happen` note left in the source.

## Fit
- **best_for:** an application whose users expect the *real* Python ecosystem — numpy, pandas,
  requests, their own pip-installed packages — running inside a native host, where the
  scripts are written by the operator or by trusted users.
- **weak_for:** untrusted or user-submitted scripts, tight binary/footprint budgets, single-file
  redistribution, and anything needing hard CPU/memory limits per script.
- **notable_users:** Blender — "Blender has an embedded Python interpreter which is loaded when
  Blender is started and stays active while Blender is running" (docs.blender.org, API
  Overview). FreeCAD — "its most widespread use is as a scripting language embedded in other
  applications. That is how it is used inside FreeCAD" (wiki.freecad.org, Python scripting
  tutorial).

## What deploying an embedded interpreter actually costs
Collected here because it is the field the comparison turns on:
1. **A runtime library dependency you must ship.** For 3.14, `python3.14-config --ldflags --embed`
   emits `-lpython3.14` plus `-lpthread -ldl -lutil -lm`. There is no static, dependency-free
   drop-in; the interpreter is a shared library with a version in its SONAME.
2. **The standard library must ship too, as files.** The interpreter resolves imports from a
   filesystem path at runtime. The supported packaging of this is the Windows embeddable
   distribution — stdlib as `.pyc` inside a ZIP, plus a `._pth` file "intended for embedders
   to modify" to pin the search path. Budget ~13 MiB compressed on Windows for interpreter +
   stdlib before any of your own code or third-party packages.
3. **Third-party packages are your problem, not pip's.** The docs are blunt: "Using pip to
   manage dependencies as for a regular Python installation is not supported with this
   distribution... third-party packages should be treated as part of the application
   ('vendoring')."
4. **Version coupling.** A binary extension module is tied to the Python minor version unless
   it was built for the Limited API/Stable ABI, and free-threaded builds need a *different*
   stable ABI (`abi3t`, new in 3.15, supported by meson-python, scikit-build-core and Maturin
   as of 2026-12-26). Shipping an embedded 3.15 today means your users' wheels must match.
5. **Two builds, not one.** GIL-enabled and free-threaded are separate binaries with
   different extension ABIs. The free-threaded build carries a documented "roughly 5-10%"
   single-threaded performance penalty in 3.14, and cannot use the JIT.
6. **Startup time** — no official published figure; see Unverified.
7. **Security updates become yours to ship.** 3.15.1 (2026-10-21) and 3.15.2 (2026-10-25)
   were expedited security releases, the second one to make the `ssl` module distrust
   compromised intermediate CA keys (CVE-2026-115557), with parallel releases down to 3.11.
   An application that bundles the interpreter has to roll these out itself.

## Delta since 2023-01
The embedding story changed more in this window than in the decade before it.
- **3.12 (Oct 2023)** gave each sub-interpreter its own GIL (PEP 684), making genuine
  multi-interpreter parallelism possible in one process for the first time.
- **3.13 (Oct 2024)** shipped the free-threaded (GIL-less) build for the first time, marked
  **experimental** — phase I of the PEP 703 plan.
- **PEP 779 was accepted by the Steering Council on 2025-06-16** and, in **3.14
  (final 2025-10-07)**, the free-threaded build became **officially supported and no longer
  experimental** — phase II. The docs are careful: it is "supported but still optional", it
  "will not be removed without a proper deprecation schedule", and "any decision to
  transition to phase III, with free-threading as the default or sole build... is still
  undecided". The single-threaded penalty fell to "roughly 5-10%" as the specializing
  interpreter (PEP 659) was enabled in free-threaded mode. **This is the answer to
  "is the GIL gone in 2026": optional and supported, not default, and phase III is
  undecided.**
- **3.14** also brought PEP 741 (a new, simpler `PyInitConfig` embedding-configuration C API
  defaulting to the isolated configuration), PEP 734 (`concurrent.interpreters` in the
  stdlib), an experimental JIT in the official binaries (PEP 744), and the end of PGP
  signatures on releases in favour of Sigstore (PEP 761).
- **3.15 (final 2026-10-09, 3.15.3 on 2026-12-08)** is the one embedders should read
  before upgrading: **PEP 788 soft-deprecates the entire `PyGILState` family** including
  `PyGILState_Ensure`/`PyGILState_Release`, replacing it with interpreter guards, interpreter
  views and finalization-safe attach/detach APIs; **PEP 803** adds `abi3t`, a Stable ABI for
  free-threaded builds; and CPython is built with frame pointers by default so profilers can
  unwind through embedding applications. The free-threaded build stays optional ("phase II");
  the official macOS installer now includes it by default. UTF-8 is the default encoding
  (PEP 686).

## Sources
- https://www.python.org/downloads/ — retrieved 2026-09-06 — supports: latest_release (3.14.7, 2026-08-05)
- https://www.python.org/ftp/python/3.14.7/ — retrieved 2026-09-06 — supports: footprint (exact artifact byte sizes)
- https://www.python.org/ftp/python/ — retrieved 2026-09-06 — supports: releases_last_24mo, 3.14.0 and 3.15.0 dates
- https://github.com/python/cpython/commits/main.atom — retrieved 2026-09-06 — supports: last_commit
- https://api.github.com/repos/python/cpython — retrieved 2026-09-06 — supports: community (stars, open issues), status
- https://raw.githubusercontent.com/python/cpython/main/LICENSE — retrieved 2026-09-06 — supports: license, first_release ("early 1990s")
- https://docs.python.org/3/extending/embedding.html — retrieved 2026-09-06 — supports: api_style, embed_score, register_cpp_function, minimal sample, docs_quality
- https://raw.githubusercontent.com/python/cpython/main/Doc/extending/embedding.rst — retrieved 2026-09-06 — supports: exact code text, the §1.5 C++ section, the in-source TODO/XXX notes, linking flags
- https://docs.python.org/3/whatsnew/3.14.html — retrieved 2026-09-06 — supports: free-threading status, 5-10% penalty, JIT, PEP 734/741, diagnostics_quality examples
- https://peps.python.org/pep-0779/ — retrieved 2026-09-06 — supports: PEP 779 Final, resolution 2025-06-16, phase II
- https://peps.python.org/pep-0745/ — retrieved 2026-09-06 — supports: 3.14.0 final 2025-10-07
- https://peps.python.org/pep-0790/ — retrieved 2026-09-06 — supports: 3.15.0 rc2 2026-09-01, final 2026-10-01
- https://docs.python.org/3.15/whatsnew/3.15.html — retrieved 2026-09-06 — supports: PEP 788 PyGILState soft deprecation, PEP 803 abi3t, frame pointers
- https://docs.python.org/3/c-api/init_config.html — retrieved 2026-09-06 — supports: PEP 741 PyInitConfig API, isolated-configuration defaults
- https://docs.python.org/3/using/windows.html — retrieved 2026-09-06 — supports: embeddable package contents, stdlib-as-pyc-ZIP, pip-unsupported/vendoring guidance
- https://python-security.readthedocs.io/security.html — retrieved 2026-09-06 — supports: sandboxing (Victor Stinner, © 2017 Victor Stinner)
- https://peps.python.org/pep-0578/ — retrieved 2026-09-06 — supports: sandboxing ("Why Not A Sandbox"), audit hooks are not a sandbox
- https://docs.python.org/3/library/audit_events.html and its .rst source — retrieved 2026-09-06 — supports: audit events table, PySys_Audit / sys.addaudithook
- https://docs.blender.org/api/current/info_overview.html — retrieved 2026-09-06 — supports: notable_users (Blender)
- https://wiki.freecad.org/Python_scripting_tutorial — retrieved 2026-09-06 — supports: notable_users (FreeCAD)
- https://www.python.org/downloads/ and https://www.python.org/ftp/python/ — retrieved 2026-12-26 — supports: latest_release 3.15.3 (2026-12-08), 3.14.11, releases_last_24mo
- https://www.python.org/ftp/python/3.15.3/ — retrieved 2026-12-26 — supports: footprint (exact artifact byte sizes)
- https://peps.python.org/pep-0790/ — retrieved 2026-12-26 — supports: 3.15.0 final 2026-10-09, rc3 2026-10-02, 3.15.4 due 2027-02-02
- https://docs.python.org/3/whatsnew/3.15.html — retrieved 2026-12-26 — supports: PEP 788/803/810/814/661/798/686/831 as shipped, abi3t build-tool support, JIT figures, macOS free-threading default
- https://www.python.org/downloads/release/python-3151/ and .../python-3152/ — retrieved 2026-12-26 — supports: the two expedited security releases
- https://raw.githubusercontent.com/python/cpython/3.15/Doc/extending/embedding.rst — retrieved 2026-12-26 — supports: the "Embedding Python in C++" section still has no code; TODO/XXX notes still present
- harvest of https://github.com/python/cpython — retrieved 2026-12-26 — supports: stars, last_commit

## Unverified
- first_release exact year/version — the CPython LICENSE records only that "Python was
  created in the early 1990s by Guido van Rossum". I did not find a primary page dating
  0.9.0 within this session, so the field carries the LICENSE wording rather than a
  fabricated date. The GitHub repo itself was created 2017-02-10 (the hg→git migration) and
  is not the language's first-release date.
- **Startup time of an embedded interpreter** — no officially published figure exists that I
  could locate, and none was measured for this comparison. This matters: it is the field most
  likely to change a decision for a host that creates and tears down interpreters per script,
  and the honest answer is "measure it on your own build, because it depends on `site`,
  `._pth` contents, how much of the stdlib gets imported, and whether you use the isolated
  configuration". PEP 741's isolated defaults and a trimmed `._pth` are the two levers.
- Exact `releases_last_24mo` — see the note under the header; the python.org FTP mtimes for
  older 3.12.x/3.13.x directories were bulk-rewritten, so only a floor of 25 is defensible.
- Whether GDB's embedded-Python support could be cited as a notable user — the GDB manual's
  Python page exists but I could not extract a sentence stating it embeds an interpreter, so
  it is left out rather than asserted.
