---
name: ndx-dev-full-auto
description: Enter goal mode and autonomously orchestrate subagents across an entire project roadmap by invoking ndx-compose-workslices, ndx-phase-exec, and ndx-verify-phase, aggressively advancing unblocked phases and workslices around unmet dependencies, capping generated phase-fix loops at 2 passes, and writing full-auto-exit.md with all unresolvable blockers at exit. Use when explicitly asked to run full-auto roadmap delivery end to end.
disable-model-invocation: true
---

# Autonomous full-roadmap delivery (`full-auto`)

## Select the roadmap before any other step

Accept one optional standalone `map:<path>` anywhere in the invocation. Remove it before parsing the remaining arguments. Without it preserve the original single-roadmap workflow. With it the following rules override all default paths and repository-wide actions below.

1. Resolve from the target Git worktree top level, even when invoked in a subdirectory or installed globally. `map:sleepi` selects `sleepi/ROADMAP.md`, `map:sub/folder` selects `sub/folder/ROADMAP.md`. Require an existing regular roadmap. Each slash-separated component must match `[A-Za-z0-9_-][A-Za-z0-9_.-]*` exactly, including case. Reject duplicates, conflicting explicit paths, symlinks, nested checkouts, missing maps and escapes before writes. Never search or fall back to root. Revalidate output paths and scope after switching worktrees or resuming.
2. Read root and applicable nested instructions. Keep Git, remotes, issue destination, shared templates and workspace tooling at repository scope. Resolve PRD, roadmap, state and its hash, decisions, .progress counters, fix ledgers, audits, QA, feedback and exit reports under the selected directory. Include the exact selector in reports, goals, handoffs and every child skill invocation, including retries and reviews. Stop if a child cannot honor it.
3. Scope traversal, eligibility, counts, evidence and issue mutations to that map. Use `[map:sleepi] [P00-S01]` style titles with the actual selector. Match the complete map and ID, never a bare phase or a substring. Root runs exclude tagged submap issues. Verify legacy mappings by explicit URL and ownership before adoption. Treat sibling dependencies as read-only links.
4. Give concurrent writers distinct worktrees and branches, one writer per map. Check active ownership before starting. Stage explicit owned paths only. Coordinate shared files separately. Never reset, stash or publish another session's changes. Run product checks from the appropriate workspace with explicit package targets.

Use the bundled scripts/resolve_map.py from the target checkout when available (pass the original argument tokens). Require successful resolution. For example, propagate `map:sleepi from P03` as `map:sleepi P03` to composition, execution and verification. Keep fix-pass counts and final reconciliation per map.

Example invocation: `$ndx-dev-full-auto` or `$ndx-dev-full-auto from P01`. Resolve paths, git state, and the GitHub destination from the **project being delivered**, even when this skill is installed globally.

You act as the **autonomous coordinator**. Drive the entire selected roadmap as far as possible using fresh subagents running the NDX workflow skills (`ndx-compose-workslices`, `ndx-phase-exec`, `ndx-verify-phase`), taking aggressive initiative around unmet dependencies and external blockers, never stalling the run, and emitting `full-auto-exit.md` at completion.

## Delegation for this run

The user's explicit invocation of `ndx-dev-full-auto` requests and authorizes the root coordinator to spawn all subagents required for the selected roadmap run. This includes composition, implementation, independent verification, bounded fixes, retries, watchdogs, and replacement agents. Do not ask again for delegation permission during this run. Merely reading or mentioning the skill does not start a run. Respect later user limits and higher-priority instructions. Delegation grants no additional access, deployment, publication or destructive-action permissions.

- Use the harness's subagent tool. With `max_depth = 1`, the root coordinator spawns each fresh agent directly. Children return results and any further delegation needs to the root. Root keeps inline work to short read-only coordination/preflight checks (`resolve_map.py`, `git status` or `rev-parse`, reading `ROADMAP.state.json`, listing issues, `alchat status`, or inspecting worktree and merge state), and delegates all substantive roles directly at `max_depth = 1`. Run roles sequentially when capacity is limited. Keep each reviewer independent of implementation and pass the same roadmap selector and constraints to every child.
- Distinguish an unavailable tool, exhausted capacity or a failed spawn from an explicit denial. Check the available tools and actual error. For a transient failure, verify whether a child started before retrying to avoid duplicate writers. Preserve the two-fix-pass cap across retries.
- If delegation remains unavailable or is explicitly prohibited, report the specific blocker and affected roles. Continue permitted independent work, keep unverified gates open and record the resume action in `full-auto-exit.md`. Never substitute self-review or request repeated consent to resolve a technical failure.

## 1. Preflight and enter Goal Mode

1. **Verify project-root `ROADMAP.md`:** Confirm `ROADMAP.md` exists at the selected workflow root (repository root by default) and contains defined phases (`P00`, `P01`, ...). If `ROADMAP.md` is missing or contains no planned phases, **stop immediately** — do not invent a roadmap.
2. **Load authoritative context:** Read `AGENTS.md`, the PRD, `ROADMAP.md`, `ROADMAP.state.json` (if present), `docs/decisions/`, and recent `.progress/` entries. Confirm git remote, the default shell's configured agent Git identity and SSH signing key, and the configured repository agent GitHub CLI identity (never fall back to a personal account).
3. **Arm Goal Mode immediately:**
   - If the harness provides `CreateGoal` (per the `goal` skill), call `CreateGoal` **once** with a concrete objective covering full-roadmap traversal across all phases in `ROADMAP.md` using subagents (`ndx-compose-workslices` → `ndx-phase-exec` → `ndx-verify-phase`), aggressive initiative around blockers, the 2-pass cap on `phase-fix-Pxx.md`, final `ROADMAP.state.json` reconciliation, and writing `full-auto-exit.md`.
   - If `CreateGoal` is unavailable in the active harness, declare the durable full-auto objective explicitly in your run tracker and begin the first concrete unit of work in the same turn without pausing.
   - Never call `UpdateGoal(status="complete")` until every phase has been either cleared (`PHASE_CLEAN`) or exhausted with zero remaining actionable unblocked work, and `full-auto-exit.md` + `ROADMAP.state.json` + `.progress/` are written.

## 2. Per-phase subagent loop (strict 2-pass phase-fix cap)

Maintain a live coordinator ledger of every phase in `ROADMAP.md` (`PENDING`, `IN_PROGRESS`, `PHASE_CLEAN`, `PARTIAL`, `BLOCKED`) and every unresolvable blocker (`B01`, `B02`, ...). Always delegate phase work to subagents with crisp, self-contained briefs (repo path, target phase ID, full-auto mode flag, exact constraints, and required return summary).

For each pursued phase `<PHASE>`:

1. **Compose workslices:** Delegate draft composition for the exact map and phase when mappings are missing or need reconciliation. The integrator revalidates the draft and publishes only as authorized. Confirm mapped issues before dispatching execution. During any verification pass with stable contracts, use **Lookahead draft composition** for the next phase at a pinned base revision. Pause or replan on scope changes or `NEEDS_FIXES`. Publishing still requires revalidation against live dependencies and §3.
2. **Dispatch eligible slices:** Send each `ndx-phase-exec` assignment in **worker mode**, even with only one slot. Include exact map, phase, assigned slices, pinned base revision, owned worktree/branch and paths, dependencies, and the evidence to return. Keep one writer per worktree. Run file- and contract-disjoint slices in parallel and sequence shared contracts and writes. Require commit and tested revision, acceptance and known-bad results, blockers, and proposed issue updates. Workers do not publish or close issues.
   - If a worker returns `COMPOSITION_REQUIRED`, delegate a fresh draft for the same map and phase. Revalidate and confirm mappings before redispatch. Preserve the pass count. If composition remains blocked, record the cause and continue independent work.
3. **Integrate and verify:** The root is the **single map integrator**. Serialize authorized merges, shared-file changes, issue actions, roadmap mappings, state and progress. Coordinate repository-wide writes across maps. Check branch ownership and current base before assembling an isolated integration candidate. Use that candidate for combined checks. Protected branch merges and external publication must satisfy repository policy, required review and CI, and applicable deployment authorization. A worker pass alone cannot authorize a merge.
   - **Combined-Revision Integration Gate:** Pin the integrated revision as `combined_HEAD`. Run or delegate combined build, test, and relevant acceptance checks before clearance. Treat older `PASS` results with `tested_rev != combined_HEAD` as historical until refreshed at the integrated revision. A later verified bookkeeping-only commit can reference that revision. Rerun affected checks at a new revision if any gate input changes. As each implementation slice passes acceptance at the relevant integration revision, the integrator may post its evidence and close it if authorized. Dispatch downstream slices whose actual prerequisites are then met. Leave the independent phase-exit review slice open for the gate review.
   - Dispatch a fresh, independent `ndx-verify-phase` worker at `combined_HEAD`. On `READY_TO_CLOSE`, confirm the evidence still applies. As authorized, post evidence, close verified issues, and reconcile their live states before reporting `PHASE_CLEAN`. Preserve open issues and record the publication blocker if the steps cannot be completed. On `BLOCKED`, take the available unblocking action or record it without consuming a fix pass.
4. **Bounded fixes:** On `NEEDS_FIXES`, the integrator records the proposed findings in the phase fix ledger and applies authorized issue transitions. Delegate scoped fixes to worker branches. After integration, dispatch a fresh independent reviewer for each recheck. Retain stable finding IDs and pass counts across replacements. Allow Fix Passes 1 and 2 only, then a final check-only Verify Pass 3. If findings remain, keep the ledger at the selected map, leave affected issues open, record blockers, and continue independent work under §3.

## 2a. Bounded liveness watchdogs and external peer SLA

1. **Bounded liveness watchdogs (harness-portable):**
   - Delegate monitoring directly at depth one when a slot is available. Use a harness-native one-shot timer or scheduled wakeup if available. Otherwise use bounded task/tool polls, with the root checking between other ready work if no watchdog slot is free. Set workload-specific check intervals, a hard deadline, and a retry budget. Cancel the timer when the assignment ends.
   - At each check, inspect available scoped logs, process/task state and worker transcripts. Ask the worker for a scoped update if evidence is incomplete. If an observation is unavailable, use the remaining signals and state what could not be confirmed.
   - **Advancing / healthy wait:** Continue within the deadline when logs, artifacts, CPU/I/O, stage progress, or an accounted external wait support it. Report material changes only.
   - **Confirmed failure:** On a fatal error, wrong map/base, or established deadlock, stop owned work once safe, preserve evidence, fix the failed step and rerun within the budget. **Blocked:** On missing access, permissions, or external prerequisites, report and route around the blocker without burning retries.
   - **Two unchanged bounded samples:** Probe before classifying a stall. At the hard deadline, preserve evidence and stop extending the wait. Record a blocker or safely replace owned work within the budget. Never interrupt another session's work.
2. **External and chat-room peer pickup SLA:**
   - Default external peers to advisory/read-only. Set a configurable `60s` pickup window requiring explicit `ACK` and `ETA`. Check the ETA and available progress after pickup.
   - Use the full assignment tuple `(run_id, map, phase, slice, base_rev, generation_id)`. Accept results only for the exact current tuple.
   - On missed pickup or missed ETA without verified progress, record a new generation and send a `supersede` notice if authorized. Stop or isolate a write-capable peer before reassigning their scope. If isolation cannot be confirmed, keep conflicting work blocked and continue independent work. Where authorized, dispatch a fresh independent local replacement. Discard superseded or mismatched receipts.

## 3. Aggressive initiative around unmet dependencies

Do **not** stop the run when a slice, gate, or phase hits a blocker. Act aggressively to maximize real, verified forward progress across the **entire** roadmap:

1. **Classify each blocker instead of treating it as a global stop:**
   - **External qualification / environment / credentials / hardware blocker** (for example: macOS/Windows runner unavailable on a Linux host, GUI display missing on a headless runner, external release download/harness missing, human approval or secret needed): does **not** block pure-code, library, CLI, daemon, API, MCP, test, fixture, ADR, or documentation slices in later phases.
   - **Partial phase failure after 2 fix passes** (for example: a performance threshold or secondary edge case remains open while core contracts/APIs compile and pass tests): downstream phases that rely only on the working contracts can proceed; keep the failing upstream slice/gate open.
   - **Hard compile/contract blocker:** Skip only slices that genuinely cannot compile or run without the missing artifact; immediately scan for independent slices in the same phase AND later phases that do not depend on the broken piece.
2. **Scan forward aggressively across all remaining phases:**
   - Inspect every later phase in `ROADMAP.md`. If a later phase has meaningful, independently verifiable work (even if an earlier phase is `PARTIAL` or `BLOCKED`), compose its workslices (`ndx-compose-workslices`), execute every technically unblocked slice (`ndx-phase-exec`), and run independent verification (`ndx-verify-phase`, obeying the 2-pass fix cap).
   - Where helpful, build clean interfaces, fakes/mocks, unit/integration test harnesses, CLI/daemon/MCP layers, companion skills, packaging scripts, or ADRs so human follow-up only has to resolve the truly external/unresolvable blockers.
   - Re-evaluate earlier blocked slices whenever later landed work resolves an internal dependency (without exceeding the 2-pass fix cap per phase).
3. **Non-negotiable integrity guardrails (initiative never means cheating):**
   - Never close an unverified GitHub issue, fabricate evidence, skip/weaken lints or known-bad controls, commit unsigned, bypass access/permission checks, or switch away from the configured repository agent GitHub CLI identity (never fall back to a personal account).
   - Never mark an incomplete phase `complete: true` in `ROADMAP.state.json` or delete a `phase-fix-<PHASE>.md` that still has open findings or unclosed issues.
   - Stop only when **every** phase in `ROADMAP.md` is either `PHASE_CLEAN` or has zero remaining unblocked, verifiable workslice actions left to pursue.

## 4. Write `full-auto-exit.md` and finalize

When the roadmap has been fully exhausted:

1. Refresh `ROADMAP.state.json` from a complete live fetch of all mapped issues across all phases.
2. Write **`full-auto-exit.md`** at the selected workflow root (repository root by default) containing every unresolvable blocker, deferred item, and resume instruction:

```markdown
# Full-Auto Exit Report

- **Repository:** `<owner/repo>` (`<branch>`)
- **Started UTC:** YYYY-MM-DDTHH:MM:SSZ · **Finished UTC:** YYYY-MM-DDTHH:MM:SSZ
- **Start revision:** `<sha>` · **End revision:** `<sha>`
- **Overall outcome:** `ALL_CLEAN` | `PARTIAL_WITH_BLOCKERS`
- **Phases:** `<clean>` clean · `<partial>` partial · `<blocked>` blocked · `<unplanned>` unplanned

## Phase outcome matrix

| Phase | Milestone | Status | Fix passes used | Slices closed / total | Retained fix ledger | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| `P00` | `M0` | `PHASE_CLEAN` | 0 | 5 / 5 | *(deleted)* | ... |
| `P01` | `M0` | `PARTIAL` | 2 (cap) | 4 / 6 | `phase-fix-P01.md` | ... |

## Unresolvable blockers & deferred items

- **B01** (`External qualification` | `Permissions/Credentials` | `Fix cap exceeded (2 passes)` | `Environment/Hardware` | `Upstream/Dependency`)
  - **Scope:** `<PHASE>` · Slices/Issues: `<PHASE>-Snn` (`#N`)
  - **Details:** Exact failure, missing access, or remaining `phase-fix-<PHASE>.md` finding IDs (`F01`, ...).
  - **Work completed around it (initiative):** What downstream/sibling work was completed despite this blocker.
  - **Action required to unblock:** Concrete human or follow-up steps.

## Retained `phase-fix-Pxx.md` files

- List every retained `phase-fix-<PHASE>.md` file (or `None — all phases clean.`).

## Recommended resume order

1. Ordered, actionable steps to resolve blockers and close remaining phases.
```

3. Append **one** `.progress/` entry summarizing the full-auto run (commits, phases cleared, initiative progress, and reference to `full-auto-exit.md`).
4. Publish tracked commits (`ROADMAP.state.json`, `.progress/`, and `full-auto-exit.md` if tracked per repo policy) with the default shell's configured agent Git identity and SSH signing key.
5. If goal mode was armed via `CreateGoal`, call `UpdateGoal` with status `"complete"` only after verifying `full-auto-exit.md`, `ROADMAP.state.json`, and the `.progress/` entry are on disk and accurate.
6. Present a concise final summary citing `full-auto-exit.md`, phases cleared vs partial/blocked, and the top unblocking action for the user.
