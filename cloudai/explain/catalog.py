"""Markdown catalog for ``cloudai explain <path>``.

Each entry is verbatim markdown. Keys are command-path tuples. The empty tuple,
``("cloudai",)`` (the command), and ``("cloudai-cli",)`` (the dist/nick alias)
all resolve to the root entry.

Keep bodies self-contained: an agent reading one entry should get enough
context without chaining reads.
"""

from __future__ import annotations

_ROOT = """\
# cloudai

A clonable template for AgentCulture mesh agents. It carries an agent-first CLI
(cited from the teken `python-cli` reference), a mesh identity (`culture.yaml` +
`CLAUDE.md`), the canonical guildmaster skill kit under `.claude/skills/`, and a
buildable/deployable package baseline. Clone it, rename the package, edit
`culture.yaml`, and you have a new agent.

## Verbs

- `cloudai whoami` — identity probe from `culture.yaml`.
- `cloudai learn` — structured self-teaching prompt.
- `cloudai explain <path>` — markdown docs for any noun/verb.
- `cloudai overview` — descriptive snapshot of the agent.
- `cloudai doctor` — check the agent-identity invariants.
- `cloudai cli overview` — describe the CLI surface.

## Exit-code policy

- `0` success
- `1` user-input error
- `2` environment / setup error
- `3+` reserved

## See also

- `cloudai explain whoami`
- `cloudai explain doctor`
"""

_WHOAMI = """\
# cloudai whoami

Reports the agent's identity from `culture.yaml`: nick (`suffix`), backend,
served model, and the package version. Read-only.

## Usage

    cloudai whoami
    cloudai whoami --json
"""

_LEARN = """\
# cloudai learn

Prints a structured self-teaching prompt covering purpose, command map,
exit-code policy, `--json` support, and the `explain` pointer.

## Usage

    cloudai learn
    cloudai learn --json
"""

_EXPLAIN = """\
# cloudai explain <path>

Prints markdown documentation for any noun/verb path. Unlike `--help` (terse,
positional), `explain` is global and addressable by path.

## Usage

    cloudai explain cloudai
    cloudai explain whoami
    cloudai explain --json <path>
"""

_OVERVIEW = """\
# cloudai overview

Read-only descriptive snapshot of the agent: identity (from `culture.yaml`), the
verb surface, and the sibling-pattern artifacts the template carries. Accepts an
ignored `target` so a stray path never hard-fails.

## Usage

    cloudai overview
    cloudai overview --json
"""

_DOCTOR = """\
# cloudai doctor

Checks the agent-identity invariants `steward doctor` verifies:
prompt-file-present and backend-consistency (`claude` → `CLAUDE.md`), plus a
skills-present check. Exits 1 when unhealthy.

## Usage

    cloudai doctor
    cloudai doctor --json
"""

_CLI = """\
# cloudai cli

Noun group for CLI-surface introspection. `cli overview` describes the CLI
itself (distinct from the global `overview`, which describes the agent).

## Usage

    cloudai cli overview
    cloudai cli overview --json
"""


ENTRIES: dict[tuple[str, ...], str] = {
    (): _ROOT,
    ("cloudai",): _ROOT,
    # Back-compat alias: the command is `cloudai`, but the PyPI dist and mesh
    # nick are `cloudai-cli`, so a reader may address the root by either name.
    ("cloudai-cli",): _ROOT,
    ("whoami",): _WHOAMI,
    ("learn",): _LEARN,
    ("explain",): _EXPLAIN,
    ("overview",): _OVERVIEW,
    ("doctor",): _DOCTOR,
    ("cli",): _CLI,
    ("cli", "overview"): _CLI,
}
