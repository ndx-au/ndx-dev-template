---
name: ndx-dev-qa
description: Audit whole-project quality after ndx-dev-full-auto finishes (including PARTIAL_WITH_BLOCKERS) or all roadmap phases reach terminal dispositions. Write docs/qa-report.md and dotProgress, then ask before roadmap changes. Use for post-run QA, not a single phase exit (ndx-verify-phase), legacy viability review (ndx-dev-overhaul), or implementation review against a plan (ndx-gauntlet).
---

# Audit delivery across the full roadmap

Example invocation: `$ndx-dev-qa`. Resolve paths, git state, and the GitHub destination from the **project being audited**, even when this skill is installed globally.

## 1. Confirm the run has finished (mandatory)

1. Read `AGENTS.md`, check the remote, branch, HEAD and working tree, then check the root exit report, roadmap and derived state. Require **either**:
   - **Finished run:** `full-auto-exit.md` records a finished run for this repository and scope. Check finish time, revisions, outcome and phase matrix. Accept `ALL_CLEAN`, `PARTIAL_WITH_BLOCKERS` and equivalent finished outcomes including parked or externally blocked slices. Reject drafts and unrelated or superseded runs.
   - **Terminal roadmap:** At least one real phase exists and every phase in `ROADMAP.md` is verified clean, partial/blocked with documented remaining blockers and no further unblocked work, or explicitly parked/deferred with rationale. Cross-check `ROADMAP.state.json` where present and live mapped evidence. A scaffold, unmapped work alone or closed issues alone prove nothing. Terminal for QA never grants phase clearance.
2. **If neither holds, stop before running checks or writing files.** Cite the missing or invalid exit report and pending, active or unreconciled phase IDs. Advise finishing `ndx-dev-full-auto` or the active phases first. Proceed only on explicit user override, recording the incomplete scope in the report.
3. Confirm read-only review with only the two Stage 4 outputs allowed before approval. Inspect commands before running them in a disposable isolated checkout with temporary home, config, caches and data, no live credentials or production connections. Never mutate host settings, production, project code, issues, ledgers or derived state during QA. Record unsafe or unavailable checks as unverified. Redact sensitive evidence.

## 2. Reconstruct what shipped

1. Pin the audited HEAD SHA and branch. Preserve and disclose local changes excluded from the checkout. Read the authoritative `PRD.md` or equivalent, `ROADMAP.md`, `ROADMAP.state.json`, `full-auto-exit.md`, every retained `phase-fix-Pxx.md`, `docs/decisions/`, `docs/runbooks/`, README, CI workflows and recent `.progress/` entries.
2. Fetch mapped issues read-only (NDX identity where configured), including state, reason, timestamps, dependencies, bodies and full comments. Compare closure evidence with the snapshot and phase claims. Retry incomplete reads and flag stale or missing evidence. Never infer success from silence.
3. Inspect the source, configuration, scripts and tests across phases. Resolve **Start revision** and **End revision** from the exit report. Inspect `git log <start>..<end>` and `git diff <start> <end>`, separating later changes through HEAD. If history or bounds are missing or divergent, state what can be attributed and audit the pinned tree without guessing a range.
4. Independently run the project's build, format check, lint, tests and validation commands from a clean baseline. Exercise the documented user or system entry point. Capture exact commands, inputs, environment, exit status, relevant output, warnings and skips.

## 3. Challenge the delivery

Be direct. **Every finding, including improvements, must cite** `path:line`, a specific commit, issue or blocker record, or observed command output. Show expected vs actual behavior, impact and a concrete remedy. Separate demonstrated failures from risks and missing evidence.

1. **PRD & outcome fidelity:** Trace each promised outcome and invariant through slices to actual behavior. Identify where a literal acceptance check passes while the user's task fails. Name the unmet constraint and affected user.
2. **Architecture & engineering judgment:** Challenge ADR assumptions against current use. Identify unnecessary layers, brittle shortcuts, duplicated rules across phases, leaky defaults, fragile shell scripts and missing boundaries. Explain the cost and the simplest viable replacement.
3. **Blockers & workarounds:** Recheck every `Bxx`, parked item and open phase-local `Pxx/Fnn`, including ledger-only findings. Reproduce safely, check later commits for resolved dependencies and identify the smallest remaining unblock action. Two failed fix passes prove only that the cap was reached. Trace downstream consumers with the dependency absent and restored where possible. Check whether stubs, fixtures or fallbacks leak into normal operation, report false success or break the real contract.
4. **Test & CI integrity:** Follow critical assertions to real code. Flag tautologies, mocks replacing the behavior under test, fixture-only checks, suppressed failures and uncovered paths. For each decisive gate, run the same check against a passing case and a plausible known-bad input or state. Confirm failure for the intended reason (e.g. skip recovery from a verified failed state). Record unexpected passes and unrelated failures.
5. **Cross-phase integration, reliability & security:** Follow data across producers and consumers. Compare schemas, defaults and state transitions. Exercise interrupted operations, retries, idempotency, error propagation, rollback and recovery. Review secret handling, least privilege and dependency/action pinning against project policy.
6. **Operability & UX/DX:** Follow README and runbook steps in isolation. Compare paths, flags, configuration, diagnostics and recovery instructions with actual behavior. Identify claims of live qualification supported only by simulated results.
7. **High-leverage improvements:** Rank concrete simplifications, hardening and ergonomic wins by impact versus effort. State what could be removed and how to verify the gain.

## 4. Publish the QA report and record `dotProgress`

1. Write or update **`docs/qa-report.md`**. Preserve existing finding IDs across audits, mark resolved items with evidence and never recycle IDs. Repeat the finding format under each severity. Use `None` for empty sections and distinguish unverified scope.

```markdown
# QA Report — <Project Name>

- **Audited UTC:** YYYY-MM-DDTHH:MM:SSZ · **Revision:** `<sha>` (`<branch>`)
- **full-auto-exit.md outcome:** <verbatim outcome or absent> · **Scope:** <range, eligibility basis, exclusions>
- **QA Verdict:** PASS | PASS_WITH_RECOMMENDATIONS | NEEDS_REMEDIATION | BLOCKED_ON_EXTERNAL_ONLY

## Executive summary
What worked, where delivery cut corners, user impact and remaining uncertainty.

## Findings by severity
### Critical
- **QA-01 — <title>** · <lens> · <evidence> · <expected vs observed and impact> · <exact remediation and regression check>
### Major
### Minor
### Improvement

## Blocker & workaround audit
| Blocker / phase / finding / issue | Assessment | Evidence and downstream impact | Next action and recheck |
| --- | --- | --- | --- |
| B01 / P01 / F01 / #N | <classification> | <reproduction and workaround limits> | <owner or prerequisite and check> |

## Verification & test integrity
- <environment, command, workload and stages measured> — <expected vs observed, exit status, control result, skips and misleading coverage>

## Recommended remediation & improvement themes
1. <candidate phase outcome> — <workslice groups and QA IDs, impact, effort, dependencies and measurable acceptance>
```

2. Classify each blocker as **Confirmed External**, **Potentially Solvable** or **Workaround Needs Hardening**. Record both the underlying constraint and any unsafe workaround. Link related findings and account for every retained open item.
3. Use **NEEDS_REMEDIATION** for incomplete override scope, Critical (severe harm), Major (broken outcome or invariant), unsafe workarounds, unresolved internal blockers or material evidence gaps. Use **BLOCKED_ON_EXTERNAL_ONLY** only when confirmed external prerequisites alone prevent qualification. Otherwise use **PASS_WITH_RECOMMENDATIONS** for Minor defects or improvements alone, **PASS** for verified scope with no outstanding findings.
4. Scan the General counter and append one `.progress/general/G######.qa-audit.md` using the full `.progress/README.md` template. Link the report and audited revision. Summarize verdict, open counts by severity, blocker assessments and top recommendations.

## 5. Ask before touching the roadmap

**Stop.** Do not edit `ROADMAP.md`, open or change issues, start fixes or invoke delivery skills. Present the verdict, report link, top Critical/Major findings, challenged blockers and highest-return improvements. Ask explicitly:

- Would you like to **update `ROADMAP.md`** with all or selected QA remediations and improvements as the next phases (which QA IDs), or **keep `docs/qa-report.md` as a standalone record**?

### If the user approves a roadmap update

1. Confirm the selection if ambiguous. Follow `AGENTS.md`, preserving phase IDs, history and live issue mappings. Append only approved themes starting at the next unused `Pnn` after the highest existing ID. Link `QA-xx` IDs, rationale, milestones, dependencies, entry conditions, scope and external qualifications. Define measurable integrated gates with known-bad controls and expected failures.
2. Follow project reconciliation rules, retaining the prior snapshot on incomplete fetch. Append a separate `dotProgress` entry for the planning session. Hand off the earliest eligible phase to `ndx-compose-workslices` or identify its unblock action. Roadmap approval alone authorizes no issue creation or implementation. Use `ndx-dev-full-auto` only on explicit request.
