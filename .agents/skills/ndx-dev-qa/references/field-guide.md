# Post-run QA field guide

## Read-only collection

Use the approved repository identity (NDX Agent where configured). Record destination, identity scope, retrieval UTC and evidence revision. Keep raw logs and comments outside the execution environment. Redact excerpts and never request secret values.

For GitHub, substitute a verified owner/repository and full commit SHA. Repeat for each distinct revision. Follow all pages and use equivalent read-only APIs for other providers.

```sh
gh api --paginate "repos/$repo/commits/$sha/check-runs?filter=all&per_page=100"
gh api --paginate "repos/$repo/commits/$sha/statuses?per_page=100"
gh api --paginate "repos/$repo/actions/runs?head_sha=$sha&per_page=100"
gh api --paginate "repos/$repo/actions/runs/$run/attempts/$attempt/jobs?per_page=100"
gh run view --repo "$repo" --job "$job" --log-failed
gh api "repos/$repo/issues/$number"
gh api --paginate "repos/$repo/issues/$number/comments?per_page=100"
```

- Verify returned head SHA, event, workflow, job, attempt, step and conclusion. Check required contexts and reruns. Separate cancelled, filtered, skipped, pending, unavailable and failed checks. A passing branch tip cannot explain an earlier red run. Record absent CI explicitly.
- Compare individual failure stages. For example, if hosted fixture creation exits 128 and local setup lacks Git identity, report both observations. Hosted cause remains unknown without corroborating stderr. A green local subset cannot clear a failed required check.
- Compare repository, roadmap hash, issue state, reason, update time and evidence links. A 404 establishes visibility only for the collecting identity. Report inaccessible dependencies, stale evidence and review sampling explicitly.

## Execution preflight

Classify suites as safe in available isolation, requiring a disposable privileged guest, or unavailable. Trace discovery imports, package scripts, Git writes, account and ownership changes, absolute paths, backend initialization and teardown before invoking even a test listing command. If a helper disables signing or clears required identity, exclude affected cases even inside a guest. Use a reviewed pre-signed fixture if available.

Use a disposable guest or sandbox with a writable scratch area, isolated home and caches, no host write access, inherited credentials, agent sockets, live backend or production network. A temporary home alone is insufficient. Mount reviewed dependencies read-only and record provenance warnings. Prefer a disposable clone with verified submodules and LFS content where required. A source archive omits Git metadata and may omit required content.

## Controls and interpretation

| Exercise in disposable inputs | Check at the real decision point |
| --- | --- |
| Success then damaged input at the same path | A stale receipt cannot certify the failed attempt. Verify exit status and consumer behavior separately. |
| Restore succeeds then fails for the same resource | Last successful reference and current attempt status remain distinct. |
| Controller fixture then clean separate target | Deployment supplies required files without shared paths. |
| Cached developer setup then clean runner | No personal identity or cache prerequisite. |
| Dependency absent then restored | Fallback stays isolated and relinquishes control when real service returns. |

For each control record the defect it should catch, expected and observed failure, and whether the assertion ran. Preserve independent operator requirements. Give workload, environment, measurement boundaries and thresholds for quantitative claims.

## Report template

Replace placeholders. Use one row per phase, one per blocker or deferred item and one per decisive gate. Use `None` for empty sections. Count unique open findings separately from affected gates.

```markdown
# QA Report — <project>

- **Audited UTC** <timestamp> · **Revision** <full SHA> (<branch>)
- **full-auto-exit.md outcome** <verbatim or absent> · **Scope** <eligibility, start..end, subsequent changes, exclusions>
- **QA verdict** <verdict> · **Open** <Critical / Major / Minor / Improvement counts>

## Executive summary
<What worked, where delivery cut corners, user impact, uncertainty and decision.>

## Coverage
<Collection UTC, destinations, snapshot freshness and exceptions by ID. For issues and comments separately give fetched, compared and reviewed counts with denominators or unknown.>

| Phase and outcome | Entry point | Strongest positive evidence | Control | Blind spot and issue | QA assessment |
| --- | --- | --- | --- | --- | --- |

## Findings by severity
### Critical
- **QA-01 — <title>** · <lens and status> · <grade and citation> · <supported expectation, observation, impact> · <remedy and regression check>
### Major
### Minor
### Improvement

## Blocker and workaround audit
| IDs and affected gates | Constraint and owner | Basis, last observed UTC, confidence | Workaround safety | Feasible internal work | Next owner, environment and measurable recheck |
| --- | --- | --- | --- | --- | --- |

## Verification and test integrity
- Hosted <SHA, event, workflow, job, attempt, step, result, URL and redacted diagnostic>
- Local <isolation, tools, command, inputs, exit status, warnings, skipped IDs and reasons>
- Comparison <test IDs, setup vs assertion, divergence, misleading coverage and limits on causal claims>

| Gate | Positive result | Known-bad input | Expected vs observed | Evidence grade and gap |
| --- | --- | --- | --- | --- |

## Recommended remediation and improvement themes
1. <phase outcome and workslice groups> — <QA IDs, impact, effort, dependencies and acceptance>

## Finding history
<QA ID, prior audited revision, resolution proof and any recurrence>
```

Repeat the finding format under each severity. Critical means severe harm, Major a broken outcome or invariant, Minor a limited defect and Improvement an optional gain. State which supported contract is affected.

- **Reproduced** — QA exercised the path and recorded expected and observed results.
- **Observed upstream** — linked job or operator evidence at a named revision. Preserve observation time separately from collection time.
- **Inferred** — source implies a risk under stated conditions. Name the confirming experiment.
- **Unverified** — missing environment or evidence. Name the next admissible check.

Use **Confirmed External**, **Potentially Solvable** or **Unverified** for the constraint. Independently record **Workaround Needs Hardening**, isolated, absent or unverified. An upstream dependency can coexist with an internal defect. Request prerequisite confirmation from its owner, never vault contents. Recheck from the affected environment.

## Verdict examples

- Green subset with an unverified decisive privileged suite or inaccessible internal evidence → NEEDS_REMEDIATION. Record the evidence gap without claiming a product failure.
- External runtime absent and fixture reachable in deployment → NEEDS_REMEDIATION. Keep the external owner and the internal fix separate.
- Only live qualification remains, a documented external owner controls access and all internal checks pass → BLOCKED_ON_EXTERNAL_ONLY.
- A later active run supersedes an exit → repeat eligibility before using any earlier verdict.
