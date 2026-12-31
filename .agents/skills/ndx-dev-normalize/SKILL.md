---
name: ndx-dev-normalize
description: Normalize a legacy repository onto the ndx-dev workflow from ndx-au/ndx-dev-template and ndx-au/dotProgress. Checks ndx-au/ndx-dev-template for upstream updates, strips competing context-engineering frameworks while preserving project facts, installs dotProgress and template scaffolding, downloads missing NDX skills into the repo if not globally installed, and confirms agent adoption. Use when onboarding or migrating an existing project to the NDX development framework.
---

# Normalize a legacy repository to `ndx-dev`

## Select the roadmap before any other step

Accept one optional standalone `map:<path>` anywhere in the invocation. Remove it before parsing the remaining arguments. Without it preserve the original single-roadmap workflow. With it the following rules override all default paths and repository-wide actions below.

1. Resolve from the target Git worktree top level, even when invoked in a subdirectory or installed globally. `map:sleepi` selects `sleepi/ROADMAP.md`, `map:sub/folder` selects `sub/folder/ROADMAP.md`. Require an existing regular roadmap. Each slash-separated component must match `[A-Za-z0-9_-][A-Za-z0-9_.-]*` exactly, including case. Reject duplicates, conflicting explicit paths, symlinks, nested checkouts, missing maps and escapes before writes. Never search or fall back to root. Revalidate output paths and scope after switching worktrees or resuming.
2. Read root and applicable nested instructions. Keep Git, remotes, issue destination, shared templates and workspace tooling at repository scope. Resolve PRD, roadmap, state and its hash, decisions, .progress counters, fix ledgers, audits, QA, feedback and exit reports under the selected directory. Include the exact selector in reports, goals, handoffs and every child skill invocation, including retries and reviews. Stop if a child cannot honor it.
3. Scope traversal, eligibility, counts, evidence and issue mutations to that map. Use `[map:sleepi] [P00-S01]` style titles with the actual selector. Match the complete map and ID, never a bare phase or a substring. Root runs exclude tagged submap issues. Verify legacy mappings by explicit URL and ownership before adoption. Treat sibling dependencies as read-only links.
4. Give concurrent writers distinct worktrees and branches, one writer per map. Check active ownership before starting. Stage explicit owned paths only. Coordinate shared files separately. Never reset, stash or publish another session's changes. Run product checks from the appropriate workspace with explicit package targets.

For mapped runs limit normalization to the selected product. Skip repository-wide cleanup, shared CI, harness rule edits and global skill installation. Report any missing shared prerequisites. Preserve the existing map and its history.

Example invocation: `$ndx-dev-normalize`. Resolve paths, git state, and target repository details from the **project being normalized**, even when this skill is installed globally.

Authoritative upstream sources:
- Template repository: `ndx-au/ndx-dev-template` (`https://github.com/ndx-au/ndx-dev-template`, default branch `main`)
- Progress log spec (bundled in template): `ndx-au/dotProgress` (`https://github.com/ndx-au/dotProgress`)

## 1. Check `ndx-au/ndx-dev-template` for upstream updates (mandatory)

Before changing any file in the target repository:

1. Verify the configured Git agent identity and signing settings. Before using authenticated GitHub operations, verify the configured agent GitHub identity. Use anonymous Git access for the upstream check when agent GitHub authentication is unavailable and the upstream is publicly accessible.
2. Query the latest commit on `ndx-au/ndx-dev-template` (`main`), for example via `gh api repos/ndx-au/ndx-dev-template/commits/main` or `git ls-remote https://github.com/ndx-au/ndx-dev-template.git refs/heads/main`.
3. Fetch the latest upstream template into a temporary directory (or fast-forward a local mirror only if the user owns it; prefer a clean shallow temp clone `git clone --depth 1 https://github.com/ndx-au/ndx-dev-template.git <tmp>` so no sibling checkout is disturbed). Record the exact template commit SHA and `dotProgress` upstream revision referenced by the template.
4. If GitHub is unreachable, **stop and report** that upstream update verification failed rather than silently normalizing from stale files (proceed with a local fallback only on explicit user approval).

### Prepare the normalization branch

- For a standalone run, create a dedicated branch before editing. Use the base required by the target repository's policy or specified by the user. Use a separate worktree when needed to preserve existing changes or respect active ownership. Revalidate the selected map and its output paths in the branch worktree.
- When invoked by `ndx-dev-overhaul`, use the parent workflow's branch and worktree. The parent owns publication.
- Proceed without a routine confirmation. Ask when a decision is needed to continue safely, such as an ambiguous target repository or a legacy file whose project facts cannot be confidently preserved before removal.

## 2. Inventory and strip competing context-engineering frameworks

Search the target repository for existing agent rules, prompt scaffolds, and competing context-engineering / task-management frameworks:

- Agent entrypoints & IDE rules: `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `CODEX.md`, `.cursorrules`, `.windsurfrules`, `.clinerules`, `.github/copilot-instructions.md`, `.github/instructions/**`.
- Harness directories: `.cursor/rules/`, `.cursor/commands/`, `.claude/rules/`, `.claude/commands/`, `.claude/skills/`, `.agents/`, `.codex/`, `.gemini/`, `.opencode/`.
- Competing workflow / memory scaffolds: BMAD (`.bmad*`), Spec-Kit (`.specify/`), OpenSpec (`openspec/`), Taskmaster (`.taskmaster/`), Beads (`.beads/`), Conductor, Superpowers, `.ai/`, `docs/ai/`, or custom `MEMORY.md` / `CONTEXT.md` / `PLAN.md` / `PROGRESS.md` / `WORKFLOW.md` / `AGENT_NOTES.md` process files, plus GitHub issue templates that conflict with `workslice.md`.

**Preserve real product knowledge before deleting anything:**

1. Extract genuine **project-specific technical facts** from legacy files before removing competing directives: architecture boundaries, tech stack, build/test/lint commands, environment/deploy footguns, security invariants, `NDX_REPO_STATUS` markers, ADRs (`docs/decisions/`), and product requirements (`PRD.md` or equivalent).
2. Remove competing context-engineering workflow directives, duplicate harness rule files, and obsolete agent memory/task-tracker files so agents receive **one** unambiguous process authority (`AGENTS.md`).
3. Preserve product source code, real ADRs, user documentation, and existing `.progress/` entries. The `dotProgress` installation below handles any verified, unchanged entries inherited from the official template. If an obsolete planning/changelog file holds useful project history, distill key facts into the normalization `dotProgress` entry before removing the obsolete scaffold.

## 3. Install `ndx-dev` and `ndx-au/dotProgress` from latest template

Copy canonical template assets from the verified `ndx-au/ndx-dev-template` revision:

1. **`AGENTS.md`:** Replace competing workflow rules with the latest template `AGENTS.md`. Merge preserved project-specific technical standards (build/test/lint commands, architecture/security invariants, host/deploy facts) into a clearly scoped project section. Preserve any `NDX_REPO_STATUS:` marker line directly beneath the H1 if present.
2. **Harness pointer cleanup:** Remove competing `CLAUDE.md` / `.cursorrules` / `GEMINI.md` / `.github/copilot-instructions.md` process rules. Only keep a 1-line pointer (`Follow AGENTS.md at the repository root.`) if project tooling strictly requires that filename.
3. **`dotProgress` (`ndx-au/dotProgress`):**
   - Run `python3 <verified-template-checkout>/scripts/init-progress.py --target <target-worktree>` using the official checkout fetched in step 1. Bootstrap installs missing assets from `.progress-init/` without copying template development entries. For a mapped run, pass `--map <path>` using the resolved selector path and preserve every existing entry there.
   - For a downstream root log, add `--remove-template-history` when the target's history establishes that the matching entries were inherited from the official template. The helper removes only clean, tracked entries matching the verified upstream paths and contents. Preserve project-authored, modified, and uncertain entries, and continue from the highest retained entry for each counter.
   - For repository-wide normalization, install `.claude/rules/dotprogress.md` and `.claude/skills/dotprogress/SKILL.md`.
   - Confirm the scoped `.progress/` is **not** ignored in `.gitignore`.
4. **GitHub templates & CI:**
   - Install `.github/ISSUE_TEMPLATE/workslice.md`.
   - Preserve existing working CI workflows; install `.github/workflows/ci.yml` only if no conflicting `ci.yml` exists (defaulting to ephemeral GitHub-hosted runners such as `ubuntu-latest`; private repositories opting into private or self-hosted runners configure them separately).
5. **Roadmap & README alignment:**
   - If no `ROADMAP.md` exists, copy the template `ROADMAP.md` scaffold. If an existing `ROADMAP.md` exists, preserve its real product content and report any gaps against the Milestone → Phase (`P00`+) → Workslice (`Pnn-Snn`) structure.
   - Ensure `README.md` links to `AGENTS.md`, `ROADMAP.md`, `.progress/README.md`, and preserves the `dotProgress` upstream MIT attribution notice.

## 4. Verify global skills or install missing skills into the project

List every skill directory present under `<latest-template>/.agents/skills/` (for example `ndx-compose-workslices`, `ndx-phase-exec`, `ndx-verify-phase`, `ndx-dev-full-auto`, `ndx-dev-qa`, `ndx-dev-normalize`, `ndx-dev-overhaul`, plus any newer upstream skills):

1. Check global user-profile / active-harness skill locations (`~/.agents/skills`, `~/.codex/skills`, `~/.claude/skills`, `~/.cursor/skills`, `~/.gemini/skills`, `~/.gemini/antigravity-cli/skills`).
2. For any skill **not** installed globally (or already tracked locally under `.agents/skills/` in the target repo), copy the latest upstream version from `<latest-template>/.agents/skills/<skill>/` into `<repo>/.agents/skills/<skill>/`.
3. Record clearly in the final report which skills are satisfied globally vs installed locally in `.agents/skills/`.

## 5. Confirm agent adoption and log `dotProgress`

Run an explicit verification pass before finishing:

1. **Zero-conflict check:** Confirm no competing context-engineering rules or legacy harness directives remain in the tree.
2. **Completeness check:** Verify `AGENTS.md`, `.progress/README.md`, `.progress/LICENSE`, `.claude/rules/dotprogress.md`, `.claude/skills/dotprogress/SKILL.md`, `.github/ISSUE_TEMPLATE/workslice.md`, `ROADMAP.md`, and all relative markdown links resolve cleanly, and `git check-ignore .progress/` returns no match.
3. **Skill resolution check:** Confirm every template workflow skill has a readable `SKILL.md` either globally or under `.agents/skills/`.
4. **Adoption sanity check:** Verify that a fresh agent reading `README.md` → `AGENTS.md` → `ROADMAP.md` → `.progress/README.md` receives one coherent workflow with zero contradictory instructions.
5. **Record `dotProgress`:** For a standalone run, scan the scoped `.progress/general/G*.md` after bootstrap and append the next `G######.normalize-ndx-dev-workflow.md`. When invoked by `ndx-dev-overhaul`, pass the findings to the parent for its session entry. Record the exact `ndx-au/ndx-dev-template` SHA, any removed inherited entries and their provenance, removed frameworks and files, preserved project facts, global and repo-local skill coverage, and adoption check results.

## 6. Commit and hand off or open a PR

1. After verification passes, stage only normalization-owned paths and commit any changes with the configured agent identity and signature. Verify the commit identity and signature.
2. For a standalone run with changes, push the branch and open a PR against the target repository's intended base when the user or applicable repository policy authorizes publication. Summarize the migration, preserved project facts and verification in the PR. Follow the repository's review and infrastructure rules. If publication is unauthorized, unavailable, or fails, retain the local commit and report the branch, revision and publication status.
3. When invoked by `ndx-dev-overhaul`, return the normalization findings and revision to the parent on its branch for the audit and any later publication.

Report the upstream template SHA, removed directives, preserved facts, `dotProgress` and skill installation status, adoption verification outcome, branch and revision, and PR link or publication status where applicable.
