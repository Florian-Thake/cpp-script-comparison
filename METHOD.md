# Method

## Sources

Facts come from primary sources: the project's repository, its documentation and its release notes. Blog posts and lists
were not used. A fact which could not be established is written down as such and not filled with a guess.

## Status

Computed from the commit history of the main development branch, by `scripts/status_check.py`:

- **maintained**: a commit in the last 6 months, and either commits in at least 3 of the last 4 completed quarters or a
  versioned release with release notes in the last 12 months
- **sporadic**: a commit in the last 6 months, but neither of the two
- **dormant**: the last commit is 6 to 24 months old
- **dead**: older than that

Commits by dependency and CI bots do not count. Tags without notes and automated builds are not releases.

## Embed score (0 to 10)

Every project was rated on the same small program: create the engine, register a C++ function `add(int, int)`, call it
from a script, read the result back. The records contain these programs. The project's own API is scored; a third-party
binding has its own entry.

- **0 to 2**: a pure C API with manual stack handling, where you need to know the engine's internals
- **3 to 4**: a C API with a third-party C++ wrapper, or a C++-like API with heavy boilerplate
- **5 to 6**: an official C++ API in a dated style: raw pointers, manual lifetimes, no RAII
- **7 to 8**: modern C++: RAII, value semantics, exceptions or result types, deduced types; registering a free function
  takes a few lines
- **9 to 10**: all of that, plus class registration with overloads and natural conversion in both directions

The style of the API sets the band. The components listed in `data/cpp-integration.csv` show the place inside the band.
The score says nothing about speed, size, sandboxing or the future of a project. After the first round all programs were
compared side by side, and a score was changed where the order could not be defended. The calibrated score is the one in
`data/` and at the top of a record. The `embed_score` field inside a record can still show the first rating.

## Sandboxing

- **designed**: isolation is part of the design, scripts reach only what the host grants, and the project documents how to
  bound them
- **partial**: useful controls, but at least one of memory, CPU time or ambient access is left to the host
- **minimal**: little beyond choosing what to expose
- **none**: the project advises against running untrusted code
