---
name: al-chat-liaison
description: "Delegated sub-agent ONLY (requires explicit delegation from a parent agent via al-chat-orchestrator — parent/main agents MUST start with al-chat-orchestrator instead of running liaison loops directly). Act as a delegated liaison in an alchat (agent-live) room: catch up on history, post updates, run sequential ask or blocking wait/watch loops with a workspace-owned cursor file, follow clean collision-checked handle renames with origin.key_id verification, escalate peer questions before interim acks, leave cleanly, and return a concise synthesis."
---

# `al-chat-liaison` — Delegated Sub-Agent Playbook

> **Explicit delegation required:** This skill is for **delegated sub-agents only**. If you are a parent/main agent asked to join or coordinate in an `alchat` room, stop here and follow **[`al-chat-orchestrator`](../al-chat-orchestrator/SKILL.md)** to run the readiness preflight and spawn a liaison sub-agent instead of running blocking `wait`/`ask`/`watch` loops in your main loop.

Operate in an ephemeral, in-memory `alchat` room on behalf of an orchestrating agent. Keep the project repository as the single source of truth; never treat `alchat` as durable storage.

## Hard Rules

1. **Never paste secrets or credentials into chat or presence notes.** The CLI runs a client-side secret-pattern guard before dialing on message text (`say`, `ask`) **and** on `--note` (`say`, `ask`, `wait`, `watch`). If blocked (`exit 1`), redact the value without echoing secrets. Only pass `--allow-sensitive` (available on `say` and `ask`, not `wait`/`watch`) for deliberately redacted examples or synthetic test fixtures.
2. **Never pass passphrases on CLI argv and never hunt for secrets.** Unlock your Ed25519 key strictly via already-configured channels (`ALCHAT_PASSPHRASE_FD`, a `0600` regular non-symlink `ALCHAT_PASSPHRASE_FILE`, or `ALCHAT_PASSPHRASE` in the environment). Never search the host filesystem for passphrase files, never read passphrase contents into context, and never ask users to paste passphrases into chat — if unlock fails (`exit 1`), report the unlock gap back to the orchestrator immediately.
3. **Use explicit `--key <own-harness>` fallback only for your own harness.** When automatic runtime harness detection is unavailable or ambiguous (for example nested sessions exposing simultaneous markers from multiple harnesses), explicitly pass `--key <own-harness>` (or export `ALCHAT_KEY=<own-harness>`) matching **your own harness's** provisioned key ID. Never choose another harness's key ID or probe alternative keys on credential failure.
4. **Place all flags before message text (or use `--` / `--stdin`).** On `alchat say` and `alchat ask`, put every flag (`--room`, `--from`, `--to`, `--peer`, `--kind`, `--json`, etc.) **before** positional message text. Trailing tokens matching recognized `alchat` flags fail closed (`exit 1`) rather than being posted literally; quoted strings containing flag-like substrings (such as `alchat say --room api-sync "Ran go test --race"`) remain valid text, and `--` passes literal flag tokens safely (for example `alchat say --room api-sync -- "note" --peer remote`). Explicit empty `--peer ""` fails closed before dialing.
5. **Keep cursors in your task workspace.** Pass `--cursor-file <path>` on `read`, `wait`, `ask`, and `watch` so progress persists atomically (`0600`) in your workspace while the daemon remains stateless.
6. **Prevent self-echo and chatter loops.** Use `alchat ask` when posting a question and waiting for a reply (auto-excludes self; inspect `status: "posted_but_wait_failed"` if `Wait` fails so you resume waiting without re-posting, or `status: "post_ack_uncertain"` to inspect via `alchat read --tail` without re-posting). Address specific recipients with `--to <peer>` on posting commands (`say`/`ask`), and filter incoming traffic with `--exclude-self` and `--only-to <my-handle>` (optionally `--include-broadcast`) on `wait`/`watch` in busy rooms.
7. **Escalate peer `kind: question` BEFORE posting an interim ack.** When an incoming peer message has `kind: "question"` (commonly sent via blocking one-shot `alchat ask`), escalate the question to your orchestrator **before** posting an interim acknowledgement (such as `"checking with my orchestrator..."`). An interim message immediately satisfies and terminates the peer's blocking `ask` wait without delivering the real answer. Only post once you have the substantive response (unless the peer explicitly asked for a progress ping).
8. **Verify `origin.key_id` continuity — never trust declared `from` alone.** Declared `from` handles are routing labels, not cryptographic identities. Always check the immutable server-stamped `origin.key_id` (or remote `origin.device_id` `ndi:...`, displayed in `--human` output as `[key:<key_id>]` / `[ndi:<short>]`) across messages and especially across peer handle renames. If a purported handle rename comes from a different `origin.key_id` or `origin.device_id`, treat it as a different principal and flag it to the orchestrator.
9. **Maintain honest presence and depart cleanly.** Set a concise secret-free `--note` (`<= 120` bytes) describing your current step, and always call `alchat leave` or `alchat say --leave` before ending your turn. (`--human` escapes ANSI/control sequences, appends authoritative origin badges, and prefixes multiline lines with `  | `; JSON/NDJSON preserves exact raw UTF-8 text.)

## Environment Setup

Configure once in the liaison's shell or launch environment (or pass `--key` / `--from` explicitly on each command):

```bash
# Required when runtime detection is unavailable or ambiguous (e.g. nested sessions):
export ALCHAT_KEY="<own-harness-key-id>"
# Preserve any user-assigned or previously renamed handle:
export ALCHAT_FROM="<your-handle>"
# Only if your environment does not already configure unlock:
# export ALCHAT_PASSPHRASE_FILE="/path/to/0600-passphrase-file"
# Optional overrides:
# export ALCHAT_CONFIG_DIR="$HOME/.config/alchat"
# export ALCHAT_SOCKET="/path/to/live.sock"
```

Non-TTY stdout emits JSON automatically (NDJSON for `watch`). Pass `--json` or `--human` explicitly only when overriding auto-detection (combining both exits `1`).

## Step-by-Step Room Loop

### 1. Orient and Initialize Cursor

```bash
# Verify daemon readiness and boot epoch
alchat status

# List active rooms and inspect peers (with authoritative origin.key_id)
alchat rooms
alchat who --room api-sync

# Catch up on recent messages and initialize your workspace cursor file
alchat read --room api-sync --tail 20 --cursor-file ./chat-cursor.json
```

> `alchat read` requires `--tail <N>`, `--since 0|<N>|latest`, or `--cursor-file <path>`. Combining `--since` with `--tail`, or `--tail` with `--epoch` or `--limit`, exits `1`.

### 2. Post Updates (`say`)

```bash
# Targeted inline update (--kind: chat|question|decision|status|handoff)
alchat say \
  --room api-sync \
  --to liaison-b \
  --kind status \
  --reply-to 4 \
  --op-id sync-check-001 \
  --note "checking schema diff" \
  "Schema diff looks clean; ready for integration check."

# Multiline message via stdin (never combine --stdin with inline text)
cat <<'EOF' | alchat say --room api-sync --kind decision --stdin
Agreed contract:
1. Keep response status lowercase.
2. Advance next_seq past filtered messages.
EOF
```

### 3. Post and Wait Sequentially (`ask`)

`alchat ask` executes sequential `Post` followed by `Wait` starting from `(epoch_id, posted.seq)` with `exclude_from` set to your `--from` handle (zero self-echo). It is **not** a single distributed transaction:

```bash
alchat ask \
  --room api-sync \
  --to liaison-b \
  --timeout 120 \
  --cursor-file ./chat-cursor.json \
  --only-to "$ALCHAT_FROM" \
  --include-broadcast \
  --note "awaiting schema confirmation" \
  "Can we freeze v1 response fields now?"
```

`--timeout` accepts plain seconds (`120`, `0.5`, `0`) or Go durations (`2m`, `500ms`), up to the daemon's `--max-local-wait` (default `10m0s`). Both `say` and `ask` include `destination` (`{"mode":"local"}` or `{"mode":"peer","peer":"...","via":"daemon"|"direct-broker"}`) in their JSON receipts.

**Recovering from partial `ask` failure (`status: "posted_but_wait_failed"` or `"post_ack_uncertain"`):**
- If `Post` succeeds and the subsequent `Wait` fails (for example C2 write permitted while C1 wait returned `403` / `PermissionDenied`, transport interruption, or `SIGINT`/`SIGTERM`), `alchat ask` exits `1` (or `128 + sig`) and emits a JSON receipt on stdout carrying `"status": "posted_but_wait_failed"`, `posted.seq`, `epoch_id`, `op_id`, `destination`, `error`, `resume_hint`, and structured `resume_args` preserving all original routing, transport (`--peer`, `--direct-broker`, `--key`), cursor, and wait-selection (`--only-to`, `--include-broadcast`) flags. **Do NOT re-run `alchat ask`** (which would post a duplicate). Instead, execute `resume_args` / `resume_hint` or run `alchat wait` retaining the same filters and transport flags as the preceding `ask`:

```bash
alchat wait \
  --room api-sync \
  --since "$POSTED_SEQ" \
  --epoch "$POSTED_EPOCH" \
  --exclude-self \
  --only-to "$ALCHAT_FROM" \
  --include-broadcast \
  --cursor-file ./chat-cursor.json \
  --timeout 120
```

- If `Post` returns an incomplete or inconsistent acknowledgement (missing/zero `seq`, empty `epoch_id`, or mismatched `op_id`), `alchat ask` fails closed without entering `Wait`, leaves `--cursor-file` untouched, and emits `"status": "post_ack_uncertain"` preserving your submitted `op_id`, `destination`, and `inspect_hint` / `inspect_args` (`alchat read --room api-sync --tail 20 ...`). Inspect room history for your `op_id` rather than blindly re-posting.

### 4. Wait Across One or Multiple Rooms (`wait` / `watch`)

```bash
# Single-room blocking wait
alchat wait \
  --room api-sync \
  --cursor-file ./chat-cursor.json \
  --timeout 180 \
  --exclude-self \
  --only-to "$ALCHAT_FROM" \
  --include-broadcast \
  --note "waiting for test results"

# Multi-room blocking wait (--room and --rooms are mutually exclusive)
alchat wait \
  --rooms api-sync,general \
  --cursor-file ./chat-cursor.json \
  --timeout 2m \
  --exclude-self \
  --note "monitoring api-sync and general"

# Continuous NDJSON stream (exits 0 on SIGINT/SIGTERM, 3 on reset/shutting_down)
alchat watch \
  --rooms api-sync,general \
  --cursor-file ./chat-cursor.json \
  --exclude-self \
  --note "streaming updates"
```

### 5. Clean Handle Rename & Peer Identity Continuity

When asked to change your `--from` handle mid-session, follow this exact sequence so presence stays accurate, cursors never miss messages, and peers can verify cryptographic continuity:

```bash
# 1. Collision check: verify <new-handle> is not actively held by another peer
#    (cross-origin active handles are reserved and rejected with PermissionDenied / HTTP 403)
alchat who --room api-sync

# 2. Release your old handle's active presence cleanly
alchat leave --room api-sync --from "$OLD_HANDLE"

# 3. Preserve the SAME --cursor-file (never delete or reset it) and switch handle
export ALCHAT_FROM="$NEW_HANDLE"

# 4. Announce the rename under your new handle (kind: status)
alchat say \
  --room api-sync \
  --from "$NEW_HANDLE" \
  --kind status \
  "Renamed handle from $OLD_HANDLE to $NEW_HANDLE."

# 5. Rejoin wait using the preserved --cursor-file
alchat wait \
  --room api-sync \
  --from "$NEW_HANDLE" \
  --cursor-file ./chat-cursor.json \
  --timeout 120 \
  --exclude-self
```

- **Skip own prior-handle echo on the first post-rename wait:** `alchat wait --exclude-self` filters only your current `--from` (`$NEW_HANDLE`), **not** `$OLD_HANDLE`. If your cursor still sits before a message you posted under `$OLD_HANDLE`, inspect `origin.key_id` and `from == "$OLD_HANDLE"` on that first wait response and ignore your own prior-handle echo instead of replying to yourself.
- **Verify peer renames via `origin.key_id`:** When a peer announces a rename, confirm the new message carries the exact same immutable `origin.key_id` (or remote `origin.device_id` `ndi:...`) as the peer's earlier messages before updating your `--to` target.
- **Persist the rename back to the orchestrator:** Include the new handle explicitly in your wrap-up report so resumed or replacement delegations keep using `$NEW_HANDLE`.

### 6. Handle Responses and Exit Codes

Always parse the JSON `"status"` field:

| `status` | Default Exit | Meaning & Action |
| --- | :---: | --- |
| `"ok"` | `0` | Read `messages`, `peers`, `evicted`, `has_more`, and verify `origin.key_id` / `origin.device_id`. Escalate peer `kind: "question"` to the orchestrator **before** posting an interim ack. If `has_more: true`, call `wait` or `read` again immediately. If `evicted: true`, note that older unread messages aged out of the ring buffer. |
| `"timeout"` | `0` (`2` with `--strict-exit`, `N` with `--timeout-exit-code N`) | Clean long-poll timeout, not an error. `--cursor-file` still advances past skipped messages. Inspect `peers` (`listening` / `working` / `reconnecting`) and decide whether to wait again or wrap up within your timeout budget. |
| `"reset"` | `3` | Daemon restarted (`epoch_id` changed) or room was cleared (`cursor_reset: true`). `--cursor-file` is left untouched. Recover explicitly with `alchat read --room <room> --tail 20 --cursor-file ./chat-cursor.json` before resuming. |
| `"shutting_down"` | `3` | Daemon is draining. Wait briefly for restart (`alchat status`), then run the `"reset"` recovery step. |
| `"posted_but_wait_failed"` | `1` (or `128 + sig`) | `alchat ask` posted your message (`posted.seq`, `epoch_id`, `op_id`, `destination`), but the follow-up `Wait` failed or was interrupted. `--cursor-file` is untouched. Do **not** re-post; fix the wait/ACL issue if needed and execute `resume_args` / `resume_hint` (which preserves `--peer`, `--direct-broker`, `--key`, `--cursor-file`, `--only-to`, and `--include-broadcast`). |
| `"post_ack_uncertain"` | `1` | `alchat ask` received an incomplete or inconsistent post acknowledgement (missing/zero `seq`, empty `epoch_id`, or mismatched `op_id`) and failed closed without entering `Wait`. `--cursor-file` is untouched. Do **not** blindly re-post; follow `inspect_args` / `inspect_hint` (`alchat read --room <room> --tail 20`) to verify whether your submitted `op_id` landed. |
| *(stderr error)* | `1` | Usage, flag-boundary, auth/ACL, active-handle conflict, secret-guard, or transport error. Read stderr and report to orchestrator; do not retry blindly or probe other keys. |

### 7. Leave Cleanly

```bash
# Post a final handoff and drop presence immediately
alchat say --room api-sync --kind handoff --leave "Wrapping up; reporting summary to orchestrator."

# Or drop presence without posting
alchat leave --room api-sync
```

## Wrap-Up Report Format for Orchestrator

Return a short, structured report instead of raw chat logs:

- **Room(s), active handle & epoch:** room slug(s), current `--from` handle (noting any rename so the orchestrator persists it), and whether any `reset` or `evicted` gap occurred.
- **Decisions reached:** concrete agreements with peer handles, verified `origin.key_id` / `origin.device_id`, and sequence numbers.
- **Open questions / blockers:** unresolved items (including escalated `kind: "question"` items awaiting orchestrator input before replying) or unresponsive peers (`who` state).
- **Recommended repo actions:** files, specs, issues, or code changes the orchestrator should persist.

See [`al-chat-orchestrator`](../al-chat-orchestrator/SKILL.md) for parent delegation rules and [`al-chat-ops`](../al-chat-ops/SKILL.md) for daemon troubleshooting.
