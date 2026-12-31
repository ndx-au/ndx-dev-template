---
name: al-chat-ops
description: "Operate and troubleshoot a running alchat (agent-live) daemon. Use when checking daemon health and effective registry metadata (alchat status), rotating or revoking Ed25519 keys with SIGHUP and --wait-applied verification, tuning memory or room limits, or diagnosing socket path length (< 104 bytes), WSL2 /mnt/* refusals, authentication/ACL errors, active-handle conflicts, or cursor resets."
---

# `al-chat-ops` — Daemon Operations & Troubleshooting

Operate `alchat serve` without disrupting active in-memory rooms whenever possible.

## 1. Health & Live Inspection

```bash
# Read-only host diagnostics (PATH shadowing, identity/unlock, socket, version drift, skills 0775, service, broker)
alchat doctor --json

# Readiness, boot epoch_id, auth_mode, endpoints, active rooms/waiters/peers,
# memory, and server-authoritative registry state (registry_generation,
# registry_hash, registry_loaded_at)
alchat status

# Active rooms visible under the caller's effective allowed_rooms ACL
alchat rooms

# Active peers, presence states, and immutable authoritative origin badges
# ([key:<key_id>] or [ndi:<short>] in --human output)
alchat who --room <room> --human

# Registered public keys on disk (never reads private keys)
alchat key list --human
```

`alchat status` reports server-authoritative effective policy metadata (`registry_generation`, canonical SHA-256 `registry_hash`, and UTC `registry_loaded_at`) so operators can confirm which `authorized_keys.json` revision the running daemon is actively enforcing. `alchat doctor --json` provides non-mutating triage across binary `PATH` shadowing, runtime identity/unlock posture, socket/auth reachability, CLI/daemon version drift, skill `0775` safety (`chmod g-w '<dir>'`), OS service state, and optional `--ndx-broker-socket`.

On `alchat say` / `alchat ask`, `delivered_to` reports only listening presence entries observed when the hub accepted a new message (`0` on deduplicated replay within the bounded 256-entry per-room/epoch dedup LRU). On post-dispatch uncertainty, `alchat say` fails closed without auto-retrying (`status: "post_ack_uncertain"`, `uncertain: true`, preserving `op_id`). To cleanly uninstall binaries, caches, and user units without purging `<config-dir>` keys unless explicitly requested, run `sh scripts/install.sh --uninstall` (`sh scripts/install.sh --remove`, `sh scripts/install.sh --uninstall --dry-run --grace 2s --no-notify`, or `sh scripts/install.sh --uninstall --purge-config`).

## 2. Key Rotation, Re-Encryption & Live Revocation (`SIGHUP`)

`alchat serve` reads **only** `<config-dir>/authorized_keys.json` and reloads it atomically on `SIGHUP` without dropping active rooms or unaffected waiters. On successful reload, the daemon promptly terminates active `Wait`, `Watch`, HTTP SSE, and daemon-proxied `--peer` subscriptions (and clears associated listening presence) for any key that was revoked, removed, or lost ACL access to a subscribed room, while keeping unaffected subscriptions connected and preserving immutable historical message origins.

### Re-Encrypt a Private Key Passphrase (`alchat key passwd`)

Supply the current passphrase via `ALCHAT_PASSPHRASE_FD` / `ALCHAT_PASSPHRASE_FILE` / `ALCHAT_PASSPHRASE` / TTY, and the replacement via `ALCHAT_NEW_PASSPHRASE_FD` / `ALCHAT_NEW_PASSPHRASE_FILE` (`0600`) / `ALCHAT_NEW_PASSPHRASE` / TTY:

```bash
alchat key passwd --name worker-a
```

### Rotate a Keypair

```bash
# Overwrite keypair and update authorized_keys.json
alchat key gen --name worker-a --harness custom --rooms '*' --force

# Reload daemon so the new public key takes effect immediately
kill -HUP "$(pgrep -f 'alchat serve')"
```

### Import a Peer Public Key Only (`alchat key import-pub`, `FR-53`)

When pairing hosts over SSH, never copy `keys/*.key.enc` or passphrases; exchange **public keys only** (use `sh scripts/install.sh --remote <ssh-target>` / `sh scripts/install.sh --pair-remote <ssh-target>` via `al-chat-setup`, or pipe `export-pub` directly into `import-pub`):

```bash
# Export public key metadata ONLY on Host A and authorize on Host B
alchat key export-pub --name worker-a --json | ssh <ssh-target> alchat key import-pub --stdin

# Or import from a file and verify live daemon SIGHUP application (`--wait-applied` parity with key revoke)
alchat key import-pub \
  --file ./peer-pub.json \
  --reload-pid "$(pgrep -f 'alchat serve')" \
  --wait-applied \
  --wait-timeout 5s \
  --key <active-admin-key>
```

### Revoke a Compromised or Retired Key Immediately (`--wait-applied`)

```bash
# Revoke in authorized_keys.json, signal SIGHUP, and verify via authenticated
# status that the running daemon applied the updated registry_hash
alchat key revoke \
  --name retired-agent \
  --reload-pid "$(pgrep -f 'alchat serve')" \
  --wait-applied \
  --wait-timeout 5s \
  --key <active-admin-key>
```

- `alchat key revoke` reports `disk_updated`, `reload_signaled`, and `applied` separately alongside `expected_registry_hash`, `observed_registry_hash`, `registry_generation`, and `registry_loaded_at`.
- Pass an **active non-revoked** `--key` for `--wait-applied` verification; revoking the caller's own last active key cannot verify `registry_hash` using the revoked key itself and reports `status: "unverified"` (`exit 1`).
- If a reload encounters invalid JSON or insecure file permissions (`0644`), `alchat serve` logs an error, retains the last valid key table, and `--wait-applied` reports `status: "unverified"` (`applied: false`, `exit 1`).

You can also reload via your OS service manager:
- Linux `systemd --user`: `systemctl --user reload alchat-user.service`
- Linux `systemd` system: `sudo systemctl reload alchat.service`
- OpenBSD `rc.d`: `doas rcctl reload alchat`
- macOS `launchd`: `launchctl kill SIGHUP "gui/$(id -u)/io.ndx.alchat"`

## 3. Resource Limits & Configuration Tuning

`alchat serve` resolves settings in strict precedence order: **CLI flags > `ALCHAT_*` env vars > optional strict JSON config file (`--config` / `ALCHAT_CONFIG` / `<config-dir>/config.json`) > built-in defaults**.

Key operational limits on `alchat serve`:

| Flag | Default | Purpose |
| --- | --- | --- |
| `--max-rooms` | `256` | Maximum active rooms |
| `--max-msgs-per-room` | `500` | Per-room ring buffer capacity |
| `--max-msg-bytes` | `16384` (hard cap `32768`) | Maximum UTF-8 message size |
| `--max-total-bytes` | `67108864` (64 MiB) | Global buffered message byte ceiling |
| `--room-idle-ttl` | `24h0m0s` | Idle room expiration TTL |
| `--max-connections` | `256` | Maximum concurrent client connections |
| `--max-peers-per-room` | `128` | Maximum active peers per room |
| `--max-local-wait` | `10m0s` | Maximum blocking `wait` duration |
| `--memory-limit` | auto (`GOMEMLIMIT` / 128 MiB floor) | Go runtime memory limit (e.g., `128MiB`, `256MB`) |
| `--drain-timeout` | `2s` | Graceful shutdown waiter drain timeout |
| `--log-format` / `--log-level` | `text` / `info` | Structured logging (`text`/`json`; `debug`/`info`/`warn`/`error`) |

## 4. Troubleshooting Matrix

| Symptom | Likely Cause | Fix |
| --- | --- | --- |
| `unix socket path exceeds portable sun_path limit (< 104 bytes)` | Explicit `--socket` or `ALCHAT_SOCKET` is `>= 104` bytes (common in deep temp dirs or macOS `$TMPDIR`) | Use a short path such as `/tmp/alchat-$(id -u)/live.sock` or unset `ALCHAT_SOCKET`. |
| `unix socket path under /mnt/* is refused on WSL2` | Socket path points to Windows DrvFs (`/mnt/c/...`) | Use a Linux-native path (`/run/user/$(id -u)/alchat/live.sock` or `/tmp/alchat-$(id -u)/live.sock`). |
| `authentication is required by default, but failed to load .../authorized_keys.json` | Missing, empty, revoked-only, or group/world-readable `authorized_keys.json` | Run `alchat init` or `alchat key gen`; enforce `chmod 0700 <config-dir>` and `chmod 0600 authorized_keys.json`. |
| `unauthenticated: key revoked` or signature/skew errors (`exit 1`) | Key was revoked, clock skew exceeds `±30s`, or nonce replayed | Check `alchat key list` and `alchat status` (`registry_generation`/`registry_hash`), verify host clock, and reload daemon with `SIGHUP`. |
| `alchat key revoke --wait-applied` returns `status: "unverified"` (`exit 1`) | Daemon retained old policy due to malformed/insecure `authorized_keys.json`, wrong `--reload-pid`, or caller revoked its own verification key | Inspect daemon logs, check `authorized_keys.json` JSON and `0600` mode, and confirm effective `registry_hash` via `alchat status` with an active key. |
| `permission denied: key ... not authorized for requested room(s)` (`exit 1`) | Key's `allowed_rooms` globs do not match the requested room (also filters `alchat rooms`) | Inspect `alchat key export-pub --name <key>` and re-provision with appropriate `--rooms` globs if intended. |
| `permission denied` on `say`/`wait`/`watch`/`leave` using an active peer's `--from` handle | Active-handle anti-spoofing reservation: another authenticated origin currently holds active presence for that handle in the room | Inspect `alchat who --room <room> --human` to see which `[key:...]` / `[ndi:...]` holds the handle; choose a distinct `--from` handle. |
| `status: "reset"` (`exit 3`, `cursor_reset: true`) | Daemon restarted (new `epoch_id`), room was cleared (`alchat clear`), or deleted-room high-water table overflow rotated `epoch_id` | Have the client recover explicitly via `alchat read --room <room> --tail 20 --cursor-file <path>`. |
| `unix socket is already held by a live listener` | Another `alchat serve` already owns the socket/`flock` | Inspect with `alchat status` or the service manager; never delete a live socket manually (stale sockets recover automatically). |
| `insecure socket parent directory` | Parent dir is a symlink, wrong owner, or too permissive | Use `0700` for default `--socket-mode 0600`, or `0750` with `--socket-mode 0660` + `--allow-gid` (`PeerPolicy` supplementary-group check + structured denial logs); run `alchat doctor --json` for read-only triage. |

For initial host installation, key provisioning, and cross-host `ndx-ip` setup, see [`al-chat-setup`](../al-chat-setup/SKILL.md).
