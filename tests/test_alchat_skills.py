"""Check the canonical five-skill alchat coordination bundle."""

from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / ".agents/skills"
EXPECTED_ALCHAT_SKILLS = (
    "al-chat-orchestrator",
    "al-chat-liaison",
    "al-chat-setup",
    "al-chat-ops",
    "al-chat-wargame",
)


class TestAlchatSkills(unittest.TestCase):
    def test_canonical_bundle_present_and_legacy_absent(self):
        self.assertFalse((SKILLS / "alchat").exists(), "deprecated alchat/ skill must not be bundled")
        found = sorted(p.parent.name for p in SKILLS.glob("al-chat-*/SKILL.md"))
        self.assertEqual(found, sorted(EXPECTED_ALCHAT_SKILLS))

    def test_frontmatter_and_role_routing(self):
        for skill in EXPECTED_ALCHAT_SKILLS:
            text = (SKILLS / skill / "SKILL.md").read_text(encoding="utf-8")
            self.assertTrue(text.startswith("---\n"), f"{skill}: missing YAML frontmatter start")
            parts = text.split("\n---\n", 1)
            self.assertEqual(len(parts), 2, f"{skill}: missing YAML frontmatter end")
            frontmatter = parts[0]
            self.assertIn(f"name: {skill}", frontmatter)
            self.assertRegex(frontmatter, r"(?m)^description:\s+\S+")

        orchestrator = (SKILLS / "al-chat-orchestrator/SKILL.md").read_text(encoding="utf-8").split("\n---\n", 1)[0]
        liaison = (SKILLS / "al-chat-liaison/SKILL.md").read_text(encoding="utf-8").split("\n---\n", 1)[0]
        self.assertIn("START HERE", orchestrator)
        self.assertIn("Delegated sub-agent ONLY", liaison)
