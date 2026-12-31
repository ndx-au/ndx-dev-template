"""Check proactive orchestration, liveness, identity hygiene, and ignore contracts."""

from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / ".agents/skills"


class TestOrchestrationAndHygiene(unittest.TestCase):
    def test_agents_proactive_orchestration_section(self):
        agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        ci_idx = agents.index("## CI runner selection")
        proactive_idx = agents.index("## Proactive orchestration and parallelism")
        self.assertGreater(proactive_idx, ci_idx)
        section = agents[proactive_idx:]
        for marker in (
            "max_depth = 1",
            "single map integrator",
            "combined_HEAD",
            "tested_rev != combined_HEAD",
            "blocked",
            "60s",
            "ACK",
            "ETA",
            "generation_id",
            "supersede",
            ".chat/",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, section)

    def test_workflow_skill_contracts(self):
        full_auto = (SKILLS / "ndx-dev-full-auto/SKILL.md").read_text(encoding="utf-8")
        compose = (SKILLS / "ndx-compose-workslices/SKILL.md").read_text(encoding="utf-8")
        phase_exec = (SKILLS / "ndx-phase-exec/SKILL.md").read_text(encoding="utf-8")
        verify = (SKILLS / "ndx-verify-phase/SKILL.md").read_text(encoding="utf-8")

        for marker in (
            "short read-only coordination/preflight checks",
            "max_depth = 1",
            "Lookahead draft composition",
            "NEEDS_FIXES",
            "worker mode",
            "single map integrator",
            "combined_HEAD",
            "tested_rev != combined_HEAD",
            "## 2a. Bounded liveness watchdogs and external peer SLA",
            "Advancing / healthy wait",
            "Confirmed failure",
            "Blocked",
            "Two unchanged bounded samples",
            "60s",
            "ACK",
            "ETA",
            "generation_id",
            "supersede",
        ):
            with self.subTest(skill="ndx-dev-full-auto", marker=marker):
                self.assertIn(marker, full_auto)

        for marker in (
            "Semantic and shared-contract coupling",
            "Draft-only lookahead mode",
            "zero writes",
            "NEEDS_FIXES",
        ):
            with self.subTest(skill="ndx-compose-workslices", marker=marker):
                self.assertIn(marker, compose)

        for marker in (
            "Worker mode",
            "single map integrator",
            "without mutating `ROADMAP.state.json`, `.progress/`",
        ):
            with self.subTest(skill="ndx-phase-exec", marker=marker):
                self.assertIn(marker, phase_exec)

        for marker in (
            "Combined-Revision Verification Gate",
            "combined_HEAD",
            "tested_rev != combined_HEAD",
        ):
            with self.subTest(skill="ndx-verify-phase", marker=marker):
                self.assertIn(marker, verify)

    def test_draft_handoff_stops_before_publication(self):
        compose = (SKILLS / "ndx-compose-workslices/SKILL.md").read_text(encoding="utf-8")
        _, mode = compose.split("## Select draft or publish mode", 1)
        mode, _, publication = mode.partition("## Publish and reconcile")
        self.assertIn("stop before publication", mode)
        self.assertIn("base_rev", mode)
        self.assertIn("exact selector", mode)

        guard, mutation = publication.split("Create missing issues", 1)
        self.assertIn("In draft-only mode, return the draft", guard)
        self.assertIn("Map each slice ID", mutation)

    def test_executor_routes_publication_for_sequential_workers(self):
        phase_exec = (SKILLS / "ndx-phase-exec/SKILL.md").read_text(encoding="utf-8")
        preflight, steps = phase_exec.split("## 3. Execute and verify workslices", 1)
        self.assertIn("including sequential dispatch", preflight)
        self.assertIn("without pushing, posting, reopening, closing", preflight)
        _, routes = steps.split("**Record evidence and route publication:**", 1)
        worker, standalone = routes.split("In standalone mode", 1)
        self.assertIn("return evidence", worker)
        self.assertIn("Publication and closure remain pending", worker)
        self.assertIn("close as `completed`", standalone)

    def test_reviewer_returns_verdict_before_integrator_closes(self):
        verify = (SKILLS / "ndx-verify-phase/SKILL.md").read_text(encoding="utf-8")
        full_auto = (SKILLS / "ndx-dev-full-auto/SKILL.md").read_text(encoding="utf-8")
        _, handoff = verify.split("### Worker mode handoff", 1)
        worker, standalone = handoff.split("### Standalone publication", 1)
        self.assertIn("`READY_TO_CLOSE`", worker)
        self.assertIn("Stop before standalone publication", worker)
        self.assertIn("Refresh `ROADMAP.state.json`", standalone)

        verify_result = full_auto.split("On `READY_TO_CLOSE`", 1)[1]
        evidence = verify_result.index("post evidence")
        closure = verify_result.index("close verified issues")
        reconciliation = verify_result.index("reconcile their live states")
        clearance = verify_result.index("`PHASE_CLEAN`")
        self.assertLess(evidence, closure)
        self.assertLess(closure, reconciliation)
        self.assertLess(reconciliation, clearance)

    def test_peer_fence_matches_full_assignment(self):
        full_auto = (SKILLS / "ndx-dev-full-auto/SKILL.md").read_text(encoding="utf-8")
        _, peer = full_auto.split("External and chat-room peer pickup SLA:", 1)
        peer = peer.split("## 3.", 1)[0]
        self.assertIn("(run_id, map, phase, slice, base_rev, generation_id)", peer)
        self.assertIn("exact current tuple", peer)
        self.assertIn("Stop or isolate a write-capable peer before reassigning", peer)

    def test_no_hardcoded_identities(self):
        disallowed = (
            "agents@" + "ndx.video",
            "agents@" + "ndx.au",
            "ndx-" + "agent",
        )
        targets = [ROOT / "AGENTS.md", ROOT / "README.md", *sorted(SKILLS.glob("*/SKILL.md"))]
        for path in targets:
            text = path.read_text(encoding="utf-8")
            for token in disallowed:
                with self.subTest(path=str(path.relative_to(ROOT)), token=token):
                    self.assertNotIn(token, text)

    def test_gitignore_ephemeral_scratch_and_python_cache(self):
        gitignore_text = (ROOT / ".gitignore").read_text(encoding="utf-8")
        non_comment_lines = [
            line.strip()
            for line in gitignore_text.splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        ]
        self.assertNotIn("*.py[cod]", non_comment_lines)

        with tempfile.TemporaryDirectory() as scratch:
            repo = Path(scratch)
            subprocess.run(["git", "init", "-q", "--template="], cwd=repo, check=True)
            empty_excludes = repo / ".git" / "empty-excludes"
            empty_excludes.touch()
            check_ignore = ["git", "-c", f"core.excludesFile={empty_excludes}", "check-ignore", "-q"]
            (repo / ".gitignore").write_text(gitignore_text, encoding="utf-8")

            ignored = (
                ".chat/cursors/a.json",
                ".chat/transcript.md",
                ".alchat-cursor-api.json",
                "__pycache__/x.pyc",
                "mod.pyc",
                "tests/__pycache__/test_x.pyc",
            )
            not_ignored = (
                "docs/decisions/adr.md",
                ".progress/README.md",
                "docs/.chat/config.md",
                "tests/.alchat-cursor-fixture.json",
                "tests/test_full_auto.py",
                "native.pyd",
                "pkg/ext.pyd",
            )

            for rel in ignored:
                with self.subTest(ignored=rel):
                    proc = subprocess.run(
                        [*check_ignore, rel],
                        cwd=repo,
                        check=False,
                    )
                    self.assertEqual(proc.returncode, 0, f"Expected ignored: {rel}")

            for rel in not_ignored:
                with self.subTest(not_ignored=rel):
                    proc = subprocess.run(
                        [*check_ignore, rel],
                        cwd=repo,
                        check=False,
                    )
                    self.assertEqual(proc.returncode, 1, f"Expected tracked/unignored: {rel}")
