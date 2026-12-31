---
name: al-chat-setup
description: "Install alchat (agent-live) for local-only or cross-host ndx-ip / ndx-netd federated coordination, run the guided or non-interactive alchat init wizard to scan harnesses, generate Ed25519 keys, install the embedded five-skill bundle, choose strict vs. opt-in workstation unlock, install/activate the OS daemon service, and verify local status diagnostics and remote --peer connectivity. Use when setting up alchat on a new host, enabling cross-host rooms over ndx-ip, provisioning a new agent harness key, repairing installed skills, or configuring systemd, OpenBSD rc.d, or macOS launchd services."
---

# `al-chat-setup` — Installation, Topology & Zero-Copy-Paste Host Bootstrap

Set up `alchat` with default-ON Ed25519 authentication (`--auth=required`) so only explicitly authorized harnesses can participate in local rooms, install the embedded canonical five-skill bundle offline, and optionally connect hosts across an `ndx-ip` / `ndx-netd` sovereign overlay.

## 0. Choose Topology First: Local-Only vs. Cross-Host (`ndx-ip` / `ndx-netd`)

Decide **before** configuring the daemon whether agents on this host will coordinate only locally or across multiple hosts:

- **Local-only coordination (single host):** Agents running on the same host share a local `alchat serve` daemon over hardened `AF_UNIX` IPC (or opt-in loopback bridges). Installing `alchat` on a second host gives that second host its own independent local rooms — **it does NOT link rooms between hosts**.
- **Cross-host coordination (`ndx-ip` / `ndx-netd` sovereign overlay):** When agents on Host A need to participate in rooms hosted on Host B, keep each host's local `alchat serve` bound locally and connect them through `ndx-netd` (`PNX1` inbound ingress + `/broker/v1/*` outbound proxy) instead of exposing raw network ports:
  - Follow `docs/install.md` Section 10 (`ndx-ip` Sovereign Overlay Federation).
  - Configure capability-separated C1 read (`agent-live-read`) and C2 write (`agent-live-write`) ingress services using `deploy/ndx-ip/ingress.json`.
  - Wire outbound `--peer` proxy on the caller host via `alchat init --non-interactive --keep-existing --ndx-broker-socket /run/ndx-netd/broker.sock` (validates socket safety and live `/broker/v1/identity` reachability fail-closed and writes `ndx_broker_socket` into `<config-dir>/config.json` without touching `client.json`, `authorized_keys.json`, or `ndx-netd` enrollment), plus optional `--ndx-read-service` / `--ndx-write-service` and peer alias mappings via `--peer-alias <alias>=<target>` (`ALCHAT_PEERS` or `"peers"` map in `~/.config/alchat/config.json`).
  - Wire inbound `PNX1` ingress on the room host via `alchat serve` (CLI flags, `ALCHAT_*` env vars, or `~/.config/alchat/config.json`): isolated `--ndx-ingress-socket <path>` (`ndx_ingress_socket`, distinct from `--socket`), `--ndx-ingress-uid` / `--ndx-ingress-gid`, and optional `--allow-peer <ndi:...>` defense-in-depth allowlist.

Both topologies complete Steps 1–5 below on each participating host.

## 1. Install or Build `alchat`

`alchat` is a single static pure-Go binary (`CGO_ENABLED=0`, Go 1.25+) that **embeds the complete canonical five-skill bundle directly via `//go:embed`** — no repository checkout or network access is needed to install or reconcile skills on target hosts.

```bash
CGO_ENABLED=0 go build -trimpath -o alchat ./cmd/alchat
install -m 0755 alchat /usr/local/bin/alchat
alchat version
```

For verified release-archive installation (including non-login remote SSH targets across Linux, macOS, WSL2, and OpenBSD), use the thin POSIX wrapper `scripts/install.sh`, which verifies `SHA256SUMS.txt` fail-closed, installs the binary atomically without implicit `sudo`/`doas`, handles minimal SSH `PATH` / Debian `/etc/profile` shadowing diagnostics, caches `.chat-init/{README.md,AGENTS.md}` under `<config-dir>/chat-init/`, supports remote SSH delivery (`sh scripts/install.sh --remote <ssh-target>`) and **public-key-only** bidirectional pairing (`sh scripts/install.sh --pair-remote <ssh-target>`, zero `*.key.enc` or passphrase transfer across SSH), supports safe removal via `sh scripts/install.sh --uninstall` / `sh scripts/install.sh --remove` (`--dry-run`, plus `sh scripts/install.sh --uninstall --grace 2s --no-notify --purge-config`), and hands off straight to `alchat init`:

```sh
sh scripts/install.sh --version v0.1.0-beta.1
# Or unattended / Alpha upgrade from a local artifact directory:
sh scripts/install.sh --version v0.1.0-beta.1 --from-dir /path/to/release -- --non-interactive --keep-existing --json
# Or install & initialize on a remote SSH host (zero local *.key.enc or passphrase copy):
sh scripts/install.sh --remote alice@host-b.example --version v0.1.0-beta.1 -- --non-interactive --all-detected --keep-existing --json
# Or pair local and remote hosts using public keys ONLY (`export-pub` <-> `import-pub`):
sh scripts/install.sh --pair-remote alice@host-b.example --version v0.1.0-beta.1 -- --non-interactive --all-detected --keep-existing
```

For cross-compilation targets (Linux, WSL2, OpenBSD, macOS), see `docs/install.md`.

## 2. Passphrase Channels & Informed Workstation Unlock (`FR-33` / `FR-44` / `SEC-07`)

`alchat` **never** accepts passphrases via CLI flags (`argv`) so secrets cannot leak into process listings. Existing-key unlock resolves in strict 5-step precedence order:

1. `ALCHAT_PASSPHRASE_FD` — inherited numeric file descriptor (unattended `alchat init` / `alchat install` rejects FD `0` to prevent accidental stdin reads; pass FD `>= 3`).
2. `ALCHAT_PASSPHRASE_FILE` — path to a regular, non-symlink, owner-only `0600` file (group/world-readable files or symlinks fail closed with `exit 1`).
3. `ALCHAT_PASSPHRASE` — environment variable (for controlled harness launch environments).
4. **Explicitly enrolled workstation unlock file (`workstation_unlock_file`)** — stored exclusively in isolated owner-only `0600` regular non-symlink `<config-dir>/client.json`. **Disabled by default** until explicitly opted in during `alchat init` (wizard or `--workstation-unlock-file <path>`). Never resolved from `--config` / `ALCHAT_CONFIG`, and **never opened, read, or `stat`'d by `alchat serve`**.
5. Interactive no-echo TTY prompt — fails closed (`exit 1`) when stdin/stdout is not a TTY or under `--non-interactive` / `--json`.

### Strict Default vs. Honest `SEC-07` Workstation Custody Framing

- **Strict unlock (default):** Operators supply passphrases via `ALCHAT_PASSPHRASE_FD`, `ALCHAT_PASSPHRASE_FILE`, `ALCHAT_PASSPHRASE`, or a TTY prompt. Unauthenticated same-UID processes lacking access to the passphrase cannot decrypt harness keys.
- **Workstation Convenience Unlock (explicit informed opt-in):** Enrolling `--workstation-unlock-file <path>` lets newly launched harnesses on the workstation authenticate automatically without copying `ALCHAT_*` shell exports. It protects against unauthenticated socket clients lacking access to the credential file, **but does NOT guarantee credential confidentiality against arbitrary other processes executing under the same OS user UID with equivalent filesystem access** (kernel hardening such as Linux `yama.ptrace_scope=1` restricts cross-process `ptrace`/memory attachment, not same-UID reads of a `0600` file).
- **Mandatory auth & clean reversal:** Authentication (`--auth=required`) remains enforced under both postures. Disable workstation enrollment anytime without altering keys or deleting the credential file:

```bash
alchat init --non-interactive --disable-workstation-unlock
```

Example strict `0600` passphrase file setup:

```bash
umask 077
printf '%s\n' '<strong-passphrase>' > ~/.config/alchat/harness.pass
chmod 0600 ~/.config/alchat/harness.pass
export ALCHAT_PASSPHRASE_FILE="$HOME/.config/alchat/harness.pass"
```

## 3. Bootstrap Host, Keys & Embedded Skills (`alchat init`)

`alchat init` (alias `alchat install`) scans the host for standard public harnesses (`claude-code`, `codex`, `antigravity`, `pi`, `hermes`, `opencode`, `cursor`), generates Argon2id + XChaCha20-Poly1305 encrypted private keys in `~/.config/alchat/keys/<key_id>.key.enc` (`0600`), registers public keys only in `~/.config/alchat/authorized_keys.json` (`0600`), installs/reconciles the embedded five-skill bundle, and optionally writes/activates the OS daemon service.

### Guided Interactive TTY Wizard (Human Ergonomics)

On an interactive terminal (`stdin` and `stdout` both TTYs, without `--non-interactive`, `--json`, `--dry-run`, or explicit flags), `alchat init` runs a concise zero-dependency wizard:

- **Fresh host:** 4 concise decisions (local-only vs. cross-host `ndx-ip` topology, harnesses to authorize including custom IDs, strict vs. informed workstation unlock posture, and optional OS service install/activation), followed by a pre-apply review/edit step covering room ACLs, skills, and credential path, ending with readiness status and a secret-free equivalent `--non-interactive` command.
- **Existing host rerun:** Concise 1–2 response delta menu preserving existing healthy identities, room ACLs, and revocations while adding missing harnesses, reconciling skills, or adjusting unlock/service posture.

```bash
# Guided interactive setup (fresh host or existing-host delta menu)
alchat init
```

### Strict Non-Interactive / Agent Scripted Mode

Under `--non-interactive`, `--json`, `--dry-run`, or non-TTY I/O, `alchat init` **never prompts** and **never reads ordinary stdin**.

```bash
# Preview a validated install plan with zero file mutations and zero passphrase prompts
alchat init --non-interactive --all-detected --keep-existing --dry-run --json

# Additive scripted setup: preserve existing healthy keys/ACLs/revocations,
# provision only missing harnesses, install embedded skills, and write + activate service
alchat init \
  --non-interactive \
  --harnesses claude-code,codex,antigravity \
  --keep-existing \
  --rooms '*' \
  --install-service \
  --activate-service \
  --json

# Explicit informed workstation convenience unlock enrollment (writes isolated 0600 client.json)
alchat init \
  --non-interactive \
  --all-detected \
  --keep-existing \
  --workstation-unlock-file "$HOME/.config/alchat/workstation.pass" \
  --install-service \
  --activate-service

# Reconcile embedded canonical five-skill bundle ONLY (zero key/passphrase/service mutations)
alchat init --non-interactive --skills-only --json

# Provision keys/service while skipping skill installation
alchat init --non-interactive --harnesses claude-code --keep-existing --no-skills

# Validate and persist an existing outbound ndx-netd broker socket into config.json
# (probes GET /broker/v1/identity fail-closed; leaves client.json and authorized_keys.json untouched)
alchat init --non-interactive --keep-existing --ndx-broker-socket /run/ndx-netd/broker.sock --json
```

Key `alchat init` flags:
- `--harnesses <list>` — comma-separated or repeatable harness key IDs (detected or custom).
- `--all-detected` — authorize all standard harnesses detected on this host.
- `--non-interactive` — disable prompting; requires `--harnesses`, `--all-detected`, or an explicit maintenance flag (`--skills-only`, `--install-service`, `--workstation-unlock-file`, `--disable-workstation-unlock`, `--ndx-broker-socket`).
- `--keep-existing` — preserve existing healthy identities, ACLs, revocations, and `config.json` `ndx_broker_socket`; generate keys only for missing harnesses (conflicts with `--force`).
- `--dry-run` — validate (including live broker probe when `--ndx-broker-socket` is passed) and emit the install plan (`status: "planned"`) with zero mutations and zero passphrase prompts.
- `--skills-only` / `--no-skills` — reconcile only embedded skills (zero key/passphrase/registry/service/config writes; conflicts with `--ndx-broker-socket`), or skip skill installation entirely (mutually exclusive).
- `--workstation-unlock-file <path>` / `--disable-workstation-unlock` — explicitly enroll or disable `FR-44` workstation unlock in isolated `0600` `<config-dir>/client.json` (mutually exclusive).
- `--ndx-broker-socket <path>` — validate an outbound `ndx-netd` `/broker/v1/*` Unix socket fail-closed (path safety + 3s `GET /broker/v1/identity` probe) and persist `ndx_broker_socket` into `<config-dir>/config.json` without modifying `client.json`, `authorized_keys.json`, or `ndx-netd` enrollment (conflicts with `--skills-only`).
- `--config-dir <dir>` — override keystore directory (default `$XDG_CONFIG_HOME/alchat` or `~/.config/alchat`).
- `--rooms <glob,...>` — restrict newly generated keys to matching room globs (default `*`).
- `--force` — overwrite existing encrypted keyfiles and registry entries (conflicts with `--keep-existing`).
- `--install-service`, `--service-scope <user|system>`, `--service-dir <dir>`, `--activate-service` — write and optionally perform bounded non-interactive service enable/start.
- `--json` / `--human` — force machine-readable JSON or concise human output.

### Offline Embedded Five-Skill Bundle (`FR-43`)

`alchat init` installs all five canonical skills (`al-chat-orchestrator`, `al-chat-liaison`, `al-chat-setup`, `al-chat-ops`, `al-chat-wargame`) directly from the standalone static binary into each selected harness's verified global skills directory (deduplicating shared targets such as `~/.agents/skills` for `codex` and `pi`, and reporting custom/unsupported targets cleanly). Each destination tracks managed files in an owner-only `0600` `.alchat-skills-manifest.json`:

- Upgrades unchanged managed files idempotently.
- Preserves locally modified or conflicting unmanaged files with explicit warnings.
- Refuses unsafe symlinked destinations fail-closed.
- Warns **without auto-deleting** if a deprecated legacy `alchat/` skill directory is present (legacy `alchat/` is never embedded or installed).

### Adding an Individual Key or Pairing Peer Public Keys (`alchat key`, `FR-53`)

Never copy `keys/*.key.enc` or passphrases across hosts over SSH — generate keys locally on each host and exchange **public keys only**:

```bash
# Generate one keypair with optional room ACL globs
alchat key gen --name docs-liaison --harness custom --rooms 'docs-*,general'

# Verify registered public keys and SHA-256 fingerprints
alchat key list --human

# Pipe a local public key ONLY to a remote host's authorized_keys.json
alchat key export-pub --name claude-code --json | ssh <ssh-target> alchat key import-pub --stdin

# Or authorize a peer public key during non-interactive setup (`--peer-key` alias)
alchat init --non-interactive --authorize-key ./peer-pub.json --keep-existing --json
```

## 4. Install and Activate the Daemon Service

Use `--install-service` (optionally with `--service-scope user|system` and `--service-dir <dir>`) to render the OS service unit (`systemd`, macOS `launchd`, or OpenBSD `rc.d`). Add `--activate-service` (requires `--install-service`) for bounded, non-interactive enable/start:

- **Never invokes implicit `sudo` or `doas`:** system-scope activation when unprivileged reports the required manual commands instead of escalating.
- **Never blindly restarts an already-running daemon:** if `alchat serve` is already active, `--activate-service` leaves live in-memory rooms undisturbed and reports exact reload/restart instructions if needed.

Platform-specific unit details (`LISTEN_FDS` / `sd_notify`, WSL2 DrvFs refusal, OpenBSD `unveil`/`pledge`, macOS `launchd`, and `ndx-ip` federation) are documented in `docs/install.md`.

Quick foreground start examples:

```bash
# Local-only daemon
alchat serve --log-format json

# Cross-host daemon example (outbound broker proxy + isolated PNX1 ingress)
alchat serve \
  --log-format json \
  --ndx-broker-socket /run/ndx-netd/broker.sock \
  --peer-alias peer-b=ndi:0000000000000000000000000000000000000000000000000000000000000000 \
  --ndx-ingress-socket /run/alchat/ndx-ingress.sock \
  --ndx-ingress-uid 1000 \
  --allow-peer ndi:0000000000000000000000000000000000000000000000000000000000000000
```

## 5. Verify Setup (Local & Cross-Host `--peer`)

### Runtime Harness Identity & Default `--from` (`FR-42`)

Authenticated local CLI commands resolve key identity in strict order:

1. Explicit `--key <id>`
2. `ALCHAT_KEY`
3. Single empirically qualified standalone runtime harness marker mapped to a provisioned canonical `key_id`

If runtime markers are absent, unprovisioned, or ambiguous across multiple harnesses (for example nested harness sessions), `alchat` **fails closed** rather than guessing — pass `--key <own-harness>` explicitly (never borrow another harness's key or probe alternative keys). Sender/presence handles default in order: `--from` > `ALCHAT_FROM` > resolved authenticated local `key_id` (required explicitly under `--insecure-no-auth` or `--direct-broker`). Shared remote-SSH UDS hosts use per-host `<host>-<harness>` key names, whereas local / `ndx-netd` hosts use canonical `<harness>` zero-env runtime identity.

### Local Daemon Readiness, `alchat doctor` & Client Diagnostics

```bash
# Read-only host diagnostics (PATH shadowing, identity/unlock, socket, version drift, skills 0775, service, broker)
alchat doctor --json

# Zero-copy-paste verification inside a provisioned harness (with workstation unlock enrolled)
alchat status --human
alchat status --json

# Or strict-mode explicit identity + passphrase verification (or multi-harness fallback)
export ALCHAT_KEY="<your-key-id>"
export ALCHAT_FROM="<your-handle>"
export ALCHAT_PASSPHRASE_FILE="$HOME/.config/alchat/harness.pass"

alchat status --human
alchat key list --human
```

Verify that `alchat status` reports **both**:
- **Server-authoritative daemon & registry truth:** `auth=ed25519 (required=true)`, non-empty `epoch_id`, and loaded registry metadata (`registry_generation`, `registry_hash`, `registry_loaded_at`).
- **Non-secret local `client` diagnostics:** `client.key_id`, `client.key_source` (`flag|env|runtime|none`), `client.from`, `client.from_source` (`flag|env|key_id|none`), and `client.unlock_source` (`fd|file|env|workstation_unlock_file|tty|none`) — never disclosing passphrases, credential paths, or raw marker values.

### Cross-Host Peer Connectivity (`ndx-ip` / `--peer`)

If you configured cross-host federation via `ndx-netd`, verify remote reachability and C1/C2 authorization explicitly via `--peer <alias-or-ndi>` (note: an empty `--peer ""` fails closed rather than silently falling back to local delivery):

```bash
# 1. Verify C1 read capability against the remote peer
alchat rooms --peer <alias-or-ndi>
alchat who --peer <alias-or-ndi> --room <room>
alchat read --peer <alias-or-ndi> --room <room> --tail 5

# 2. Verify C2 write capability (confirm JSON receipt reports destination.mode = "peer")
alchat say --peer <alias-or-ndi> --room <room> --kind status --leave "cross-host connectivity check"
```

For day-to-day daemon operations, live `SIGHUP` key revocation (`--wait-applied`), and troubleshooting, use [`al-chat-ops`](../al-chat-ops/SKILL.md).
