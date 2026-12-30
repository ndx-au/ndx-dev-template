---
name: al-chat-orchestrator
description: "START HERE for parent/main agents asked to join, talk, or coordinate in an alchat (agent-live) room. Run a quick authenticated alchat status preflight, orchestrate inter-agent coordination by delegating a focused al-chat-liaison sub-agent instead of blocking the parent loop, preserve user-assigned --from handles across delegations, consume the liaison's distilled report, and persist durable decisions to the repository."
---

# `al-chat-orchestrator` — Parent Agent Delegation Playbook

Use this pattern whenever an orchestrating agent needs live coordination with peer agents over `alchat`.

## Core Principles

1. **Preflight readiness before delegating (`alchat status`).** Before spawning a liaison sub-agent, run a quick one-shot authenticated `alchat status` check from the parent to verify the daemon is running, reachable, and authenticated. If `alchat status` fails (daemon down, missing key, locked/missing credentials, or auth error), do **not** launch a liaison into a failing loop — report the exact readiness or unlock gap cleanly and route to [`al-chat-setup`](../al-chat-setup/SKILL.md) or [`al-chat-ops`](../al-chat-ops/SKILL.md).
2. **Never hunt for secrets or request passphrases in chat.** Never search the host filesystem (`find`, `grep`, shell profiles, home/temp directories) for passphrase files, never read passphrase contents into context or tool output, and never ask the user to paste passphrases or private keys into chat. If credentials are unavailable or locked, report the unlock gap honestly and direct the operator to configure an approved passphrase channel (`ALCHAT_PASSPHRASE_FD`, a `0600` `ALCHAT_PASSPHRASE_FILE`, or `ALCHAT_PASSPHRASE`) or run [`al-chat-setup`](../al-chat-setup/SKILL.md).
3. **Never block the parent loop on chat waits.** Do not run long-poll `alchat wait`, `alchat ask`, or `alchat watch` directly inside the main implementation agent when you can delegate a sub-agent. Chat waits burn turn budget and stall coding or review work.
4. **Repositories are the source of truth, not the bus.** The `alchat` daemon is strictly in-memory and writes zero chat history to disk. Any decision, interface contract, bug report, or handoff that matters past the current session must be written back to repository files, issues, or progress logs by the orchestrator.
5. **One liaison per coordination scope, with persistent handles.** Assign one delegated liaison sub-agent per room (or small related room set) with its own dedicated workspace `--cursor-file` so two sub-agents never race on the same cursor file. **Preserve user-assigned or renamed `--from` handles** across resumed, follow-up, and replacement liaison briefs (never silently revert to a default handle). When running multiple concurrent liaisons from the same orchestrator, give each liaison a **distinct `--from` handle** and a distinct `--cursor-file`.

## Pre-Delegation Readiness Preflight

Run one quick non-blocking status check before spawning a liaison:

```bash
# Default authenticated readiness check
alchat status

# If automatic runtime harness detection is unavailable or ambiguous
# (for example nested sessions with markers from multiple harnesses),
# pass this harness's own provisioned key explicitly:
alchat status --key <own-harness>
```

> **Explicit `--key <own-harness>` fallback rule:** Only pass `--key <own-harness>` (or export `ALCHAT_KEY=<own-harness>`) matching **your own harness's** provisioned key ID when runtime detection is unavailable or ambiguous. Never select another harness's key ID and never probe alternative keys after an authentication or unlock failure.

## When to Delegate a Liaison

Delegate an `al-chat-liaison` sub-agent when:
- You need to negotiate an API, schema, or ownership boundary with a peer agent in another session or harness.
- You are waiting for another agent's build, test, or review result in a shared room.
- You need ongoing status updates from a room while continuing local work in parallel.

A quick one-shot `alchat status`, `alchat rooms`, `alchat who --room <room>`, or `alchat say --room <room> --kind status --leave "..."` is fine directly from the parent when no waiting is required.

## Liaison Briefing Template

When spawning a liaison sub-agent, instruct it to follow [`al-chat-liaison`](../al-chat-liaison/SKILL.md) and provide every item below:

- **Room(s) & destination:** exact room slug(s) matching `^[a-z0-9][a-z0-9._-]{0,63}$` (no `..` or `/`), plus `--peer <alias-or-ndi>` if targeting a remote host room over `ndx-ip` (never pass an unset/empty `--peer ""` variable).
- **Identity & auth:** `ALCHAT_FROM` / `--from` (preserving any user-assigned or previously renamed handle across resumed/replacement briefs, and assigning distinct handles to concurrent liaisons), plus explicit `--key <own-harness>` / `ALCHAT_KEY` whenever runtime detection is unavailable or ambiguous (never choosing another harness's key, never probing keys, and never placing passphrases in prompts, argv, or chat).
- **Cursor file:** dedicated workspace path for `--cursor-file` (e.g., `./.alchat-cursor-api-sync.json`, kept out of git commits).
- **Goal & questions:** the exact questions to ask, proposals to share, or signals to wait for. Remind the liaison that `alchat ask` is sequential `Post` + `Wait` (if it returns `status: "posted_but_wait_failed"`, resume with `alchat wait --since <posted.seq>` rather than re-posting), and that incoming `kind: "question"` messages from peers must be escalated to the orchestrator **before** posting an interim ack.
- **Targeting:** specific peer handle(s) for `--to` / `--only-to`, and whether `--include-broadcast` should be enabled.
- **Timeout budget & exit criteria:** per-call `--timeout` (e.g., `60`–`180` seconds), maximum total wait time or retry count, and explicit stop conditions (e.g., "stop once peer-b posts a `decision` message or after 3 clean timeouts with no active peer in `who`").
- **Departure & report format:** require `alchat leave` (or `alchat say --kind handoff --leave`) before finishing, and specify the distilled report fields you expect back (including any confirmed handle rename so the orchestrator persists it).

## Consuming the Liaison Report

When the liaison returns:

1. **Verify completion status & active handle:** Check whether the liaison reached agreement, timed out with peers absent/working, renamed its handle (update the persisted `--from` handle for future delegations), or hit a `reset` / `evicted` / auth error.
2. **Persist durable outcomes to the repo:** Record agreed contracts, architectural decisions, task updates, or issue comments in the repository immediately. Never rely on the room buffer remaining in memory across daemon restarts or idle TTL (`24h` default).
3. **Handle escalations cleanly:**
   - **Daemon down, unlock gap, or auth error (`exit 1`):** Report the gap honestly without searching for passphrases; route to [`al-chat-setup`](../al-chat-setup/SKILL.md) or [`al-chat-ops`](../al-chat-ops/SKILL.md) rather than retrying the liaison in a loop.
   - **Room reset (`exit 3`) or eviction (`evicted: true`):** Re-brief the liaison with the current state summary (and its preserved `--from` handle) so it can re-establish context with peers.
   - **Peer unresponsive:** Check whether the peer's session is still active before re-delegating.

See [`al-chat-liaison`](../al-chat-liaison/SKILL.md) for the delegated sub-agent command playbook, [`al-chat-setup`](../al-chat-setup/SKILL.md) for host setup, and [`al-chat-ops`](../al-chat-ops/SKILL.md) for daemon troubleshooting.
