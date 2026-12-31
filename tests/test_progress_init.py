import contextlib
import importlib.util
import io
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("progress_init", ROOT / "scripts/init-progress.py")
BOOTSTRAP = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(BOOTSTRAP)


class TestProgressInit(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.scratch = Path(scratch.name)
        self.source = self.scratch / "template"
        self.target = self.scratch / "project"
        for repo in (self.source, self.target):
            repo.mkdir()
            self.git(repo, "init", "-q")

    def git(self, repo, *args):
        return subprocess.check_output(["git", "-C", str(repo), *args]).strip()

    def write(self, repo, relative, content):
        path = repo / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        return path

    def snapshot(self, repo):
        self.git(repo, "add", ".")
        return self.git(repo, "write-tree")

    def test_scaffold_is_clean_and_install_is_repeatable(self):
        tracked_files = {
            path.relative_to(ROOT / ".progress-init").as_posix()
            for path in (ROOT / ".progress-init").rglob("*") if path.is_file()
        }
        self.assertEqual(tracked_files, set(BOOTSTRAP.SCAFFOLD))
        for relative in BOOTSTRAP.SCAFFOLD:
            content = (ROOT / ".progress-init" / relative).read_bytes()
            self.write(self.source, f".progress-init/{relative}", content)
            if not relative.endswith(".gitkeep"):
                self.assertEqual(content, (ROOT / ".progress" / relative).read_bytes())
        revision = self.snapshot(self.source).decode()
        contents = BOOTSTRAP.scaffold_contents(self.source, revision)
        destination = BOOTSTRAP.progress_destination(self.target, None)
        with contextlib.redirect_stdout(io.StringIO()):
            BOOTSTRAP.install_scaffold(destination, contents)
            self.assertEqual((destination / "README.md").read_bytes(), contents["README.md"])
            self.write(destination, "README.md", b"Local progress rules\n")
            self.write(destination, "general/G000001.project-setup.md", b"Keep me\n")
            BOOTSTRAP.install_scaffold(destination, contents)
        self.assertEqual((destination / "README.md").read_bytes(), b"Local progress rules\n")
        self.assertEqual((destination / "general/G000001.project-setup.md").read_bytes(), b"Keep me\n")

    def test_prune_removes_only_exact_committed_and_clean_template_entries(self):
        categories = ("clean", "committed", "staged", "unstaged", "untracked", "symlink", "mode")
        names = {
            category: f".progress/general/G{number:06d}.{category}.md"
            for number, category in enumerate(categories, 1)
        }
        original = b"Template entry\n"
        for name in names.values():
            self.write(self.source, name, original)
        source_revision = self.snapshot(self.source).decode()
        for category in ("clean", "committed", "staged", "unstaged", "mode"):
            content = b"Committed customization\n" if category == "committed" else original
            self.write(self.target, names[category], content)
        project_entry = self.write(self.target, ".progress/general/G000008.project.md", b"Project entry\n")
        target_revision = self.snapshot(self.target)
        self.write(self.target, names["staged"], b"Staged customization\n")
        self.git(self.target, "add", names["staged"])
        self.write(self.target, names["staged"], original)
        self.write(self.target, names["unstaged"], b"Worktree customization\n")
        self.write(self.target, names["untracked"], original)
        (self.target / names["symlink"]).symlink_to(self.source / names["symlink"])
        (self.target / names["mode"]).chmod(0o700)
        destination = self.target / ".progress"
        for folder in ("milestone", "fixes"):
            (destination / folder).mkdir()

        # Exercise real Git tree, index and blob reads with a baseline tree, without creating commits.
        real_git = BOOTSTRAP.git

        def git_with_baseline(repo, *args, **kwargs):
            if repo == self.target and args == ("rev-parse", "--verify", "HEAD"):
                return target_revision
            return real_git(repo, *args, **kwargs)

        stdout = io.StringIO()
        with patch.object(BOOTSTRAP, "git", side_effect=git_with_baseline), contextlib.redirect_stdout(stdout):
            BOOTSTRAP.prune_history(self.source, source_revision, self.target, destination)
            BOOTSTRAP.prune_history(self.source, source_revision, self.target, destination)
        self.assertFalse((self.target / names["clean"]).exists())
        self.assertEqual(stdout.getvalue().count("Removed inherited entry"), 1)
        for category in set(categories) - {"clean"}:
            self.assertTrue((self.target / names[category]).exists(), category)
        self.assertTrue((self.target / names["symlink"]).is_symlink())
        self.assertEqual(project_entry.read_bytes(), b"Project entry\n")

    def test_rejects_unsafe_destinations_before_installing(self):
        self.write(self.target, "product/ROADMAP.md", b"# Product roadmap\n")
        self.assertEqual(BOOTSTRAP.progress_destination(self.target, "product"), self.target / "product/.progress")
        (self.target / "alias").symlink_to(self.target / "product", target_is_directory=True)
        self.write(self.target, "product/.git", b"gitdir: elsewhere\n")
        for selector in ("alias", "product", "product/../product", "missing"):
            with self.subTest(selector=selector), self.assertRaises(ValueError):
                BOOTSTRAP.progress_destination(self.target, selector)
        (self.target / ".progress").symlink_to(self.source, target_is_directory=True)
        with self.assertRaises(ValueError):
            BOOTSTRAP.progress_destination(self.target, None)

    def test_rejects_uninitialized_submodule(self):
        oid = self.git(self.target, "write-tree").decode()
        (self.target / ".progress").mkdir()
        self.git(self.target, "update-index", "--add", "--cacheinfo", f"160000,{oid},.progress")
        with self.assertRaisesRegex(ValueError, "Nested Git checkout"):
            BOOTSTRAP.progress_destination(self.target, None)
        self.assertEqual(list((self.target / ".progress").iterdir()), [])

    def test_worktree_root_preserves_trailing_whitespace(self):
        target = self.scratch / "project "
        target.mkdir()
        self.git(target, "init", "-q")
        self.assertEqual(BOOTSTRAP.worktree_root(target), target)
