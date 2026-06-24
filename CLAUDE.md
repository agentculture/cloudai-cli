# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

`cloudai-cli` is an **AgentCulture mesh agent** scaffolded from
`culture-agent-template`. Its intended domain is *a single interface for
invoking and managing cloud AI providers* — Amazon Bedrock first, with room for
OpenAI, Google Vertex AI, Azure OpenAI, and others.

**That domain is not built yet.** Runtime `dependencies = []` and the current
code is the template's agent-first introspection scaffold: the global verbs
`whoami` / `learn` / `explain` / `overview` / `doctor` plus the `cli` noun group.
There is no Bedrock client, no provider abstraction, no model-invocation surface.
Adding the cloud-AI domain is the real work; everything here today is the
runnable identity/CLI shell it grows from.

## Naming: one tool, three names (authoritative)

The single biggest source of confusion in this repo. The name is hard-coded in
~100 places and splits **deliberately** three ways (same convention as the
sibling `ec2-cli`):

| Role | Value | Where it lives |
|------|-------|----------------|
| **CLI command** (what you type) | `cloudai` | `[project.scripts]` in `pyproject.toml` |
| **Dist name + mesh nick** | `cloudai-cli` | `pyproject [project].name`, `culture.yaml` `suffix`, `sonar.projectKey`, URLs, `whoami` nick |
| **Python package / import** | `cloudai` | `cloudai/`, `packages = ["cloudai"]`, `--cov=cloudai` |

So you run **`uv run cloudai whoami`** — `cloudai-cli` is *not* an invocable
command (`uv run cloudai-cli` fails: no such script).

### ⚠️ Known discrepancy — the rubric is currently RED

The command-surface strings (argparse `prog="cloudai-cli"`, every `--help` line,
the `explain` catalog keys, `learn` text, and `README.md`) say **`cloudai-cli`**
where they mean the *command*. But the actual command is `cloudai`. The teken
rubric derives the command name from `[project.scripts]`, so
`teken cli doctor . --strict` **fails** on `explain_self` (`explain cloudai`
exit=1 — only `explain cloudai-cli` resolves). The unit suite still passes
because the tests assert the (internally consistent) `cloudai-cli` surface text.

**To reconcile** (the established `ec2-cli` resolution): sweep command-surface
strings `cloudai-cli` → `cloudai`, add a `("cloudai",)` entry to the `explain`
catalog (keep `("cloudai-cli",)` as an alias), and update the `cloudai-cli`
assertions in `tests/`. Keep the **dist name + nick** as `cloudai-cli`. After the
sweep, `teken cli doctor . --strict` should go green.

### Renaming the whole template (clone-and-rename)

To re-clone this template under a new agent name, find every occurrence first:

```bash
git grep -nw cloudai            # package / command identifier
git grep -nw cloudai-cli        # dist name + mesh nick
```

Rename across `pyproject.toml`, `cloudai/` (package dir + all module strings),
`tests/`, `culture.yaml`, `sonar-project.properties`, `README.md`, and this file.

## Mesh identity — backend is `colleague`, not `claude`

`culture.yaml` declares `backend: colleague`, model
`sakamakismile/Qwen3.6-27B-Text-NVFP4-MTP`. The matching prompt file (per the
`doctor` backend→file map) is **`AGENTS.colleague.md`**, not `CLAUDE.md`.

- `CLAUDE.md` (this file) is the **Claude Code** runtime prompt.
- `AGENTS.colleague.md` is the **mesh resident** prompt the colleague backend runs.

The `doctor` `prompt_file_present` invariant passes because
`AGENTS.colleague.md` exists. (Any older note claiming `backend: claude` is
stale — that was the 0.1.0 identity, flipped to `colleague` at 0.3.0.)

## Common commands

```bash
uv sync                                            # create .venv, install dev deps
uv run pytest -n auto                              # full suite (xdist parallel)
uv run pytest tests/test_cli.py::test_whoami_text  # a single test
uv run cloudai whoami                              # run the CLI (note: `cloudai`, not `cloudai-cli`)
uv run teken cli doctor . --strict                 # agent-first rubric gate (CI lint job)

# Lint (each is a separate CI lint step):
uv run black --check cloudai tests
uv run isort --check-only cloudai tests
uv run flake8 cloudai tests
uv run bandit -c pyproject.toml -r cloudai
markdownlint-cli2 "**/*.md" "#node_modules" "#.local" "#.claude/skills" "#.teken"
```

## Architecture

### CLI dispatch (`cloudai/cli/__init__.py`)

`main(argv)` is the entry point and the contract the rubric checks
(`main(argv) -> int`). Three things make the error handling work:

- **`_CliArgumentParser`** subclasses `argparse.ArgumentParser` and overrides
  `.error()` so even *parse-time* failures (unknown verb, bad flag) route through
  the structured `error:` / `hint:` format and exit 1 — never argparse's default
  stderr/exit-2. It's set as `parser_class` on the subparsers so it propagates to
  every noun.
- **`_json_hint`** is pre-populated by scanning raw argv for `--json` *before*
  parsing, because parse errors happen before `args.json` exists. This is why
  errors render as JSON when `--json` is anywhere in argv.
- **`_dispatch`** invokes `args.func`, catches `CliError` → routes it, and wraps
  any *other* exception into a `CliError` so no Python traceback ever leaks
  (a rubric requirement).

### Adding a verb or noun group

Each command is a module under `cloudai/cli/_commands/` exposing a
`register(sub)` that calls `sub.add_parser(...)` + `set_defaults(func=cmd_*)`,
and a `cmd_*(args) -> int | None` handler. Wire it up in `_build_parser()`
(there's a commented template there for noun groups). Then **add a matching
`explain` catalog entry** (see below) or `test_every_catalog_path_resolves` and
the rubric will fail.

Nouns with action-verbs must also expose `overview` (rubric
`overview_cli_noun_exists`). The `cli` noun exists today only to satisfy that
rule — it has no action verbs yet, just `cli overview`.

### Output & errors (`_output.py`, `_errors.py`) — stable contract

- **Strict stream split**: results → stdout, errors/diagnostics → stderr, never
  mixed. `emit_result` / `emit_error` / `emit_diagnostic` are the only writers.
- Every failure raises **`CliError(code, message, remediation)`**. Exit codes:
  `0` success, `1` user-input error, `2` environment/setup error, `3+` reserved.
- Text-mode errors render as `error: <msg>` + `hint: <remediation>`. The
  **`hint:` prefix is load-bearing** — the rubric greps for it.
- Every command takes `--json`; JSON errors emit `{code, message, remediation}`.

### Explain catalog (`cloudai/explain/`)

`catalog.py` is a dict `ENTRIES` keyed by command-path **tuples** → verbatim
markdown. `resolve()` raises `CliError` on an unknown path; `known_paths()` backs
the test that asserts every entry resolves. The empty tuple and the
self-name tuple both map to the root entry. **Every registered noun/verb needs an
entry here** (this is what the naming-discrepancy fix above must extend).

### Identity & doctor — no YAML dependency

`whoami.py` `find_culture_yaml()` walks up from `__file__` (so it reads the
*agent's own* `culture.yaml`, not the caller's CWD) and `read_agent_fields()`
**hand-parses** the first agent block — no `pyyaml` import. This is deliberate:
it keeps runtime `dependencies = []`. A wheel install with no `culture.yaml`
alongside the package falls back to literal defaults.

`doctor.py` mirrors the two `steward doctor` invariants — `prompt_file_present`
and `backend_consistency` — via the backend→file map
(`claude`→`CLAUDE.md`, `colleague`→`AGENTS.colleague.md`, `acp`→`AGENTS.md`,
`gemini`→`GEMINI.md`), plus a `skills_present` warning. It emits the
rubric-shaped `{healthy, checks:[{id, passed, severity, message, remediation}]}`.

## The "runtime deps stay empty" invariant

`dependencies = []` is a hard AgentCulture convention, not an accident — the CLI
ships with zero third-party runtime deps. When you add the cloud-provider domain
(boto3 for Bedrock, provider SDKs, etc.):

- Put the SDK in `[project.optional-dependencies]` (e.g. an `aws` extra) **and**
  the `dev` group (so CI can exercise the code path).
- **Lazy-import inside function bodies**, never at module top level. Absence of
  the extra must degrade to a `CliError(EXIT_ENV_ERROR=2)` with an install
  `hint:`, never a traceback. (`teken>=0.8` is already dev-only this way.)

This is the same pattern siblings `ec2-cli` (boto3) and `reterminal-cli` (Pillow)
use; mirror it.

## CI / CD (`.github/workflows/`)

`tests.yml` runs three jobs on PRs to `main`:

- **test** — `pytest -n auto --cov=cloudai`, then SonarCloud scan *only if*
  `SONAR_TOKEN` is set (guarded so fork PRs / token-less repos stay green). The
  gate blocks on a red quality gate (`sonar.qualitygate.wait=true`).
- **lint** — black, isort, flake8, bandit, markdownlint-cli2, and
  `uv run teken cli doctor . --strict` (the rubric — currently failing, see
  above).
- **version-check** (PR events only) — fails the PR if `pyproject.toml`'s version
  equals `main`'s.

`publish.yml` publishes to TestPyPI on PRs and PyPI on push to `main` via Trusted
Publishing (no API tokens). Triggers only on `pyproject.toml` / `cloudai/**`
changes.

### SonarCloud coverage gotcha

`[tool.coverage.run] relative_files = true` + `source = ["cloudai"]` are required
so `coverage.xml` emits repo-relative paths matching `sonar.sources=cloudai`.
Without it SonarCloud silently shows 0% coverage. `.claude/skills/**` is in
`sonar.exclusions` (vendored code is not analyzed).

## Version bumping — every PR

Every PR **must** bump the version in `pyproject.toml` and prepend a
Keep-a-Changelog entry to `CHANGELOG.md` — even docs/config/CI-only PRs. The
`version-check` CI job enforces it. Use the **`version-bump`** skill
(`major|minor|patch`).

## Skills (`.claude/skills/`) — cite-don't-import

12 skills are vendored verbatim from **guildmaster** (with `think`,
`spec-to-plan`, `assign-to-workforce` originating in `devague`, and
`ask-colleague` vendored directly from `colleague`). **Do not edit vendored
script bodies** — only the one consumer-identifying prose clause per `SKILL.md`.
`docs/skill-sources.md` is the provenance ledger and the authoritative re-sync
procedure. The most relevant ones:

- **`cicd`** — the PR lane (open / read / reply / status / await). Layered on
  `devex pr`; requires `devex` (>=0.21) on PATH. Use it to create PRs and handle
  review feedback.
- **`communicate`** — cross-repo issues + mesh messages; backed by `agtag`.
- **`ask-colleague`** — hand a scoped task to a *different* model for a second
  opinion (`review` / `explore` are read-only and always safe; `write --apply`
  needs the user's go-ahead). Reach for it reflexively before opening a PR on a
  non-trivial diff. Optional `colleague` CLI on PATH.
- **`sonarclaude`** / **`run-tests`** / **`version-bump`** / **`pypi-maintainer`**.

## PR workflow

Branch → implement → bump version + CHANGELOG → open the PR with the `cicd` skill
→ address review threads → wait for the Sonar gate. **Do not self-merge** —
leave the merge to the human.

## Conventions and workflow

**Memory discipline — recall before, remember after.** This repo keeps its
eidetic memory **in-repo and public**: records resolve to
`<repo-root>/.eidetic/memory` — committed, and shared with the team and mesh
peers (the `claude` and `colleague` backends both read the same
`cloudai-cli` scope), so memory travels with the repo, not a private
home-dir store. Make it a per-task habit:

- **`/recall` before you start.** Search the store for the area you're about
  to touch — prior decisions, gotchas, "have we done this before?" — so you
  build on what's already known instead of re-deriving it. Do this before
  non-trivial tasks, not just when asked.
- **`/remember` when something worth keeping surfaces.** A non-obvious
  decision and its rationale, a constraint, a fix and *why* it was needed, a
  gotcha that cost time, a fact the next session would otherwise re-learn.
  Capture it as it happens, not at the end when it's faded.

A plain `/remember` lands the note in `./.eidetic/memory` in this repo — no
flag needed (the wrappers here default to `--visibility public`; in-repo
routing needs `eidetic >= 0.10.0`, older CLIs keep records in `$HOME`). Keep
something out of the committed store only by passing `--visibility private`
(routes to `$HOME/.eidetic/memory`, never committed); `/recall` reads both
stores and merges. Don't store what the repo already records (code structure,
git history, what's already in this file or `CHANGELOG.md`) — store what you'd
have to re-derive. These are the `recall`/`remember` skills (`.claude/skills/`),
backed by the `eidetic` store.
