# NDX Development Template

A language- and editor-agnostic repository template for taking a product brief through a phased roadmap, issue-backed workslices, independent phase-exit verification with known-bad controls, and append-only session history ([`dotProgress`](.progress/README.md)). It ships with a complete suite of agent workflow skills covering greenfield delivery, autonomous roadmap orchestration, post-run QA, and legacy repository modernization.

> **Using this template for a new project?** Replace this overview with your project's purpose, architecture, and contributor entry points once initialized—keep links to [AGENTS.md](AGENTS.md), [ROADMAP.md](ROADMAP.md), [.progress/README.md](.progress/README.md), and the `dotProgress` attribution notice at the bottom.

---

## Multiple roadmaps

Use one map per session. These examples assume the named directories contain a ROADMAP.md.

```text
$ndx-dev-full-auto map:sleepi
$ndx-dev-full-auto map:products/ops-mon from P03
$ndx-compose-workslices map:sleepi P03
$ndx-phase-exec map:sleepi P03
$ndx-verify-phase map:sleepi P03
$ndx-dev-qa map:sleepi
$ndx-dev-normalize map:sleepi
$ndx-dev-overhaul map:sleepi
$dotprogress map:sleepi
```

Paths are literal and relative to the target Git worktree, independent of the invoking directory. Omit the selector for the existing default workflow. Create the directory and roadmap before targeting a new map. There is no basename search. Pass the selector to every child and resume. Root and nested instructions apply together.

For two concurrent sessions use distinct branches in separate worktrees. Each owns one map, its product changes, state, decisions, progress, fix files, QA and exit report. Coordinate shared crates and lockfiles with a single integration writer. New issue titles begin with the exact selector and local ID, for example `[map:sleepi] [P03-S01]`. Use explicit repository and issue links for cross-map dependencies. Root and sibling issues cannot satisfy a local ID by coincidence.

The [resolver](.agents/skills/ndx-dev-full-auto/scripts/resolve_map.py) prints a JSON scope and remaining arguments from the target checkout. Run it with Python 3 and the invocation arguments. The same rules are embedded in each skill for standalone installs. It selects paths only. Writers must still validate destinations, ownership and issue identity. Run `python3 -m unittest discover -s tests` to check selection and skill consistency.

## Quick Start

### Start a new project from this template

1. Select **Use this template → Create a new repository** on GitHub, clone the new repository, and confirm `origin` points to it with **Issues** enabled.
2. [Initialize the project’s progress log](#initialize-the-projects-progress-log) before recording setup work.
3. Add your authoritative Product Requirements Document (e.g., `PRD.md`) and replace this README with your project's overview while keeping links to the workflow docs.
4. Fill in [ROADMAP.md](ROADMAP.md) using the hierarchy **Milestones (`M0`+) → Phases (`P00`+) → Workslices (`Pnn-Snn`)**. Each workslice is a GitHub issue linked back into the phase's mapping table and tracked via derived state in `ROADMAP.state.json`.
5. Run your first phase using the skills below (typically `$ndx-compose-workslices P00` → `$ndx-phase-exec P00` → `$ndx-verify-phase P00`). Start setup entries at `G000001` and milestone entries at `M000.001` when those counters are empty.

#### Initialize the project's progress log

The template tracks its own development history in `.progress/`. The clean [`.progress-init/`](.progress-init/) scaffold supplies the specification, license, and empty log directories. Bootstrap copies the scaffold into the project's `.progress/` so the prototype remains available for future use.

For a fresh downstream checkout created from this template, set `project_checkout` to its absolute path and `template_checkout` to a new directory under your approved scratch location. Fetch the official template and run its bootstrap script.

```bash
git clone --depth 1 --branch main https://github.com/ndx-au/ndx-dev-template.git "$template_checkout" &&
  git -C "$template_checkout" rev-parse HEAD &&
  python3 "$template_checkout/scripts/init-progress.py" \
    --target "$project_checkout" --remove-template-history
```

Use `--remove-template-history` only for entries known to have come from the template. The bootstrap removes clean, tracked entries that match the official snapshot at the same path and preserves modified and project-authored entries. Omit that option for an existing project with uncertain provenance. Review the resulting diff, then continue each counter from its highest retained entry or start at its first number if empty. Rerunning bootstrap preserves project history.

### Onboard or overhaul an existing repository

- Run **`$ndx-dev-normalize`** inside the target repository to migrate it onto this template and `dotProgress` while stripping conflicting agent/context frameworks and preserving genuine project facts.
- Run **`$ndx-dev-overhaul`** to normalize first, perform a candid technical and competitive build-vs-adopt viability audit (`docs/overhaul-audit.md`), and decide whether to generate/update a roadmap, adopt an external tool, or retire the repository.

### Update a project already using the template

Run **`$ndx-dev-template-update`** from the downstream repository to compare against official upstream changes, merge compatible improvements, and verify them against the project's own checks. The updater preserves local workflow customizations and records deferred changes for the next run.

---

## Workflow Skills

The NDX workflow skills live under [`.agents/skills/`](.agents/skills/) and resolve paths, git remotes, and GitHub destinations from the **active project repository**, whether installed globally (e.g. `~/.agents/skills/`) or kept inside a repository.

| Skill | Invocation | Purpose | Key behavior & outputs |
| --- | --- | --- | --- |
| [`ndx-compose-workslices`](.agents/skills/ndx-compose-workslices/SKILL.md) | `$ndx-compose-workslices P00` | Plan & map a phase's workslices | Splits an existing roadmap phase into independently verifiable `Pnn-Snn` GitHub issues using the [workslice template](.github/ISSUE_TEMPLATE/workslice.md), assigns every deliverable and exit gate, maps URLs/dependencies into `ROADMAP.md`, and refreshes `ROADMAP.state.json`. |
| [`ndx-phase-exec`](.agents/skills/ndx-phase-exec/SKILL.md) | `$ndx-phase-exec P00` | Execute slices or fix phase findings | Enforces preflight guards (`ROADMAP.md`, exact phase ID, composed issues). Executes open slices in dependency order (or resolves `[ ] Fnn` items in `phase-fix-Pxx.md`), verifies through the real entry point with known-bad controls, records evidence on issues, refreshes `ROADMAP.state.json`, and logs `dotProgress`. Preserves reviewer independence by leaving gate-review slices for `ndx-verify-phase`. |
| [`ndx-verify-phase`](.agents/skills/ndx-verify-phase/SKILL.md) | `$ndx-verify-phase P00` | Independent phase-exit audit | Audits another agent's completed phase from scratch without silently patching production code. Reproduces builds, tests, acceptance criteria, and known-bad controls; creates/iterates `phase-fix-Pxx.md` and reopens defective issues on `NEEDS_FIXES`, or deletes `phase-fix-Pxx.md`, reconciles `ROADMAP.state.json`, and logs `dotProgress` on `PHASE_CLEAN`. |
| [`ndx-dev-full-auto`](.agents/skills/ndx-dev-full-auto/SKILL.md) | `$ndx-dev-full-auto` *(explicit only)* | Autonomous full-roadmap delivery | Enters Goal Mode and proactively orchestrates depth-1 subagents through `compose → exec → independent verify` with safe worktree parallelism, single-integrator Combined-Revision Integration Gate verification, lookahead draft composition, bounded liveness watchdogs, peer pickup SLA fencing, a 2-pass cap on `phase-fix-Pxx.md`, and `full-auto-exit.md` at exit. |
| [`ndx-dev-qa`](.agents/skills/ndx-dev-qa/SKILL.md) | `$ndx-dev-qa` | Audit the finished project across phases | Checks PRD outcomes, design decisions, blocker workarounds, test integrity and operational behavior. Writes `docs/qa-report.md` and a General `dotProgress` entry, then asks before roadmap changes. |
| [`ndx-dev-normalize`](.agents/skills/ndx-dev-normalize/SKILL.md) | `$ndx-dev-normalize` | Migrate a legacy repo to `ndx-dev` | Checks `ndx-au/ndx-dev-template` for upstream updates, strips competing context-engineering scaffolds while preserving real technical facts, installs `dotProgress` and template files, copies any missing skills not installed globally, and confirms zero-conflict agent adoption. |
| [`ndx-dev-overhaul`](.agents/skills/ndx-dev-overhaul/SKILL.md) | `$ndx-dev-overhaul` | Technical & viability overhaul audit | Runs `ndx-dev-normalize`, audits build/test/security/architecture health, researches external alternatives for an opinionated build-vs-adopt critique, writes `docs/overhaul-audit.md` + `dotProgress`, then stops to ask whether to generate/update `ROADMAP.md` or hold/adopt/archive. |
| [`ndx-dev-template-update`](.agents/skills/ndx-dev-template-update/SKILL.md) | `$ndx-dev-template-update` | Update a downstream project from the official template | Compares changes against the project's adopted upstream revisions, selectively merges and verifies compatible updates on a branch, and opens a PR when authorized. This is a repository-wide operation. |

`dotProgress` guidance is also bundled under [`.claude/rules/dotprogress.md`](.claude/rules/dotprogress.md) and [`.claude/skills/dotprogress/SKILL.md`](.claude/skills/dotprogress/SKILL.md).

### Live Agent Coordination Skills (`al-chat-*`)

The canonical five-skill [`alchat`](https://github.com/ndx-au/agent-live) coordination bundle is also shipped under [`.agents/skills/`](.agents/skills/) (byte-for-byte identical to `agent-live`'s embedded binary bundle; these are live inter-agent coordination skills rather than `map:<path>` roadmap skills):

| Skill | Audience | Purpose |
| --- | --- | --- |
| [`al-chat-orchestrator`](.agents/skills/al-chat-orchestrator/SKILL.md) | **Parent / main agent (START HERE)** | Run an authenticated `alchat status` preflight, delegate a focused `al-chat-liaison` sub-agent instead of blocking the main loop, preserve assigned `--from` handles, and persist durable decisions back to the repository. |
| [`al-chat-liaison`](.agents/skills/al-chat-liaison/SKILL.md) | **Delegated sub-agent only** | Join an `alchat` room on behalf of an orchestrator, run `ask` / `wait` / `watch` loops with a workspace cursor file, verify `origin.key_id` continuity across handle renames, escalate peer questions before interim acks, leave cleanly, and return a concise synthesis. |
| [`al-chat-setup`](.agents/skills/al-chat-setup/SKILL.md) | Operator or setup agent | Install `alchat`, run `alchat init` for local or cross-host (`ndx-ip` / `ndx-netd`) coordination, provision Ed25519 keys and embedded skills, configure OS services, and verify local and `--peer` connectivity. |
| [`al-chat-ops`](.agents/skills/al-chat-ops/SKILL.md) | Operator or maintenance agent | Inspect daemon health and effective registry metadata (`alchat status`), rotate or revoke keys with `SIGHUP` + `--wait-applied`, tune limits, and troubleshoot socket, ACL, handle-conflict, or cursor-reset issues. |
| [`al-chat-wargame`](.agents/skills/al-chat-wargame/SKILL.md) | QA or red-team agent *(explicit only)* | Execute bounded multi-harness or cross-OS qualification exercises with Red-Team probes and publish public-safe exit reports. |

---

## Delivery Lifecycle

```mermaid
flowchart LR
    A["PRD + ROADMAP.md"] --> B["$ndx-compose-workslices Pxx"]
    B --> C["$ndx-phase-exec Pxx"]
    C --> D["$ndx-verify-phase Pxx"]
    D -- "NEEDS_FIXES (phase-fix-Pxx.md)" --> C
    D -- "PHASE_CLEAN (ledger deleted)" --> E["Next Phase (Pxx+1)"]
```

- **Legacy repos:** start with `$ndx-dev-normalize` (workflow adoption) or `$ndx-dev-overhaul` (normalize + viability audit before generating or updating `ROADMAP.md`).
- **End-to-end autonomous runs:** invoke `$ndx-dev-full-auto` explicitly (it sets `disable-model-invocation: true` so agents never trigger full-auto mode unprompted). That invocation authorizes the required subagents for the selected run without repeated prompts. At depth one the root launches each role directly. Access controls, independent review and deployment approvals still apply.
- **Post-run QA:** After `$ndx-dev-full-auto` finishes (including `PARTIAL_WITH_BLOCKERS`) or every phase has a documented terminal outcome, run `$ndx-dev-qa` with a fresh, higher-reasoning reviewer. Keep the report standalone or approve all or selected findings for new phases. Resume with `$ndx-compose-workslices Pxx` for the next eligible phase.

---

## Repository Structure

| Path | Role |
| --- | --- |
| [AGENTS.md](AGENTS.md) | Authoritative delivery workflow: planning, verification, known-bad controls, `ROADMAP.state.json` reconciliation, commit signing, `dotProgress`, CI runner selection, proactive depth-1 orchestration, Combined-Revision Integration Gate, bounded liveness watchdogs, and `.chat/` scratch boundaries |
| [ROADMAP.md](ROADMAP.md) | Milestone (`M0`+) → Phase (`P00`+) → Workslice (`Pnn-Snn`) scaffold with exit gates and issue mappings |
| `ROADMAP.state.json` | Derived reconciliation snapshot generated once the first real workslice issue mappings exist |
| [.github/ISSUE_TEMPLATE/workslice.md](.github/ISSUE_TEMPLATE/workslice.md) | Standard GitHub issue template for workslices (Outcome, Scope & dependencies, Acceptance criteria, Verification) |
| [.github/workflows/ci.yml](.github/workflows/ci.yml) | Lightweight manual `workflow_dispatch` CI runner check (defaults to `ubuntu-latest`) |
| [.agents/skills/](.agents/skills/) | NDX workflow skills and the five canonical `alchat` coordination skills |
| [.progress-init/](.progress-init/) | Clean dotProgress scaffold for downstream projects |
| [.progress/README.md](.progress/README.md) | Append-only session log and naming specification (`milestone/`, `general/`, `fixes/`) |

---

## CI Runner Defaults

This template defaults [`.github/workflows/ci.yml`](.github/workflows/ci.yml) to ephemeral GitHub-hosted runners (`ubuntu-latest`) with minimal permissions so public repositories work safely out of the box. If you use this template to start a **private repository** that requires organisation-managed or self-hosted runners, configuring runner routing, access controls, and isolation is the responsibility of that repository's maintainers per internal operations policy (see [AGENTS.md](AGENTS.md#ci-runner-selection)).

---

## Attribution

The bundled dotProgress specification and optional agent integration come from upstream revision `64c6d08`. Its MIT notice covers those materials. [Progress specification](.progress/README.md) · [Upstream](https://github.com/ndx-au/dotProgress) · [License](.progress/LICENSE)
