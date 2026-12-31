"""Check that the template leaves agent-live skills to their upstream owner."""

from pathlib import Path
import unittest

SKILLS = Path(__file__).resolve().parents[1] / ".agents/skills"


class TestAlchatSkills(unittest.TestCase):
    def test_agent_live_skills_are_not_bundled(self):
        bundled = sorted(
            path.name
            for path in SKILLS.iterdir()
            if path.name == "alchat" or path.name.startswith("al-chat-")
        )
        self.assertEqual(bundled, [])
