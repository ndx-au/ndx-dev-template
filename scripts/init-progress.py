#!/usr/bin/env python3
"""Install a clean dotProgress scaffold from the template checkout's HEAD."""

import argparse
import os
from pathlib import Path
import re
import stat
import subprocess
import sys


SCAFFOLD = (
    "README.md",
    "LICENSE",
    "milestone/.gitkeep",
    "general/.gitkeep",
    "fixes/.gitkeep",
)
ENTRY_PATTERNS = {
    "milestone": r"M[0-9]{3}\.[0-9]{3}\.[a-z0-9-]+\.md",
    "general": r"G[0-9]{6}\.[a-z0-9-]+\.md",
    "fixes": r"F[0-9]{6}\.[a-z0-9-]+\.md",
}
MAP_COMPONENT = r"[A-Za-z0-9_-][A-Za-z0-9_.-]*"
FILE_MODES = {b"100644", b"100755"}


def git(repo, *args, missing_ok=False):
    result = subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, check=False
    )
    if result.returncode and not missing_ok:
        detail = os.fsdecode(result.stderr).strip()
        raise ValueError(detail or f"git {args[0]} failed in {repo}")
    return result.stdout if result.returncode == 0 else None


def official_origin(repo):
    origin = git(repo, "remote", "get-url", "origin", missing_ok=True)
    if origin is None:
        return None
    url = os.fsdecode(origin).strip().lower().rstrip("/").removesuffix(".git")
    return url in {
        "https://github.com/ndx-au/ndx-dev-template",
        "git@github.com:ndx-au/ndx-dev-template",
        "ssh://git@github.com/ndx-au/ndx-dev-template",
    }


def tree_files(repo, revision, directory):
    entries = {}
    records = git(repo, "ls-tree", "-rz", "--full-tree", revision, "--", directory)
    for record in records.split(b"\0"):
        if record:
            metadata, path = record.split(b"\t", 1)
            mode, kind, oid = metadata.split()
            if kind == b"blob" and mode in FILE_MODES:
                entries[os.fsdecode(path)] = (mode, oid)
    return entries


def index_entries(repo, *paths):
    records = git(repo, "ls-files", "--stage", "-z", "--", *paths)
    for record in records.split(b"\0"):
        if record:
            metadata, path = record.split(b"\t", 1)
            mode, oid, stage = metadata.split()
            yield os.fsdecode(path), mode, oid, stage


def worktree_root(path):
    return Path(os.fsdecode(git(path, "rev-parse", "--show-toplevel").removesuffix(b"\n")))


def mode_of(path):
    try:
        return path.lstat().st_mode
    except FileNotFoundError:
        return None


def safe_directory(path, *, required=False):
    mode = mode_of(path)
    if mode is None and not required:
        return
    if mode is None or not stat.S_ISDIR(mode):
        raise ValueError(f"Expected a real directory at {path}")
    if mode_of(path / ".git") is not None:
        raise ValueError(f"Nested Git checkout at {path}")


def progress_destination(target, map_path):
    scope = target
    protected_paths = set()
    if map_path is not None:
        components = map_path.split("/")
        if any(not re.fullmatch(MAP_COMPONENT, component) for component in components):
            raise ValueError(f"Invalid map path {map_path!r}")
        for component in components:
            scope /= component
            safe_directory(scope, required=True)
            protected_paths.add(scope.relative_to(target).as_posix())
        roadmap = scope / "ROADMAP.md"
        if not stat.S_ISREG(mode_of(roadmap) or 0):
            raise ValueError(f"Expected a regular roadmap at {roadmap}")
    destination = scope / ".progress"
    safe_directory(destination)
    protected_paths.add(destination.relative_to(target).as_posix())
    for folder in ENTRY_PATTERNS:
        path = destination / folder
        safe_directory(path)
        protected_paths.add(path.relative_to(target).as_posix())
    for relative in SCAFFOLD:
        path = destination / relative
        mode = mode_of(path)
        if mode is not None and not stat.S_ISREG(mode):
            raise ValueError(f"Expected a regular scaffold file at {path}")
        protected_paths.add(path.relative_to(target).as_posix())
    for relative, mode, _, _ in index_entries(target, *sorted(protected_paths)):
        if mode == b"160000" and relative in protected_paths:
            raise ValueError(f"Nested Git checkout at {target / relative}")
    return destination


def scaffold_contents(source, revision):
    tracked = tree_files(source, revision, ".progress-init")
    contents = {}
    for relative in SCAFFOLD:
        path = f".progress-init/{relative}"
        if path not in tracked:
            raise ValueError(f"Scaffold file {path} missing at template revision {revision}")
        contents[relative] = git(source, "cat-file", "blob", tracked[path][1].decode())
    return contents


def install_scaffold(destination, contents):
    for relative, content in contents.items():
        path = destination / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            with path.open("xb") as handle:
                handle.write(content)
        except FileExistsError:
            continue
        print(f"Installed {path}")


def inherited_entry(source, target, path, relative, *, official, committed, indexed):
    upstream = official.get(relative)
    baseline = committed.get(relative)
    if upstream is None or baseline is None or baseline != indexed.get(relative):
        return False
    mode = mode_of(path)
    if not stat.S_ISREG(mode or 0):
        return False
    worktree_mode = b"100755" if mode & stat.S_IXUSR else b"100644"
    if worktree_mode != baseline[0] or upstream[0] != baseline[0]:
        return False
    content = git(source, "cat-file", "blob", upstream[1].decode())
    committed_content = git(target, "cat-file", "blob", baseline[1].decode())
    return committed_content == content and path.read_bytes() == content


def prune_history(source, revision, target, destination):
    target_head = git(target, "rev-parse", "--verify", "HEAD", missing_ok=True)
    if target_head is None:
        print("Preserved history because the target has no committed baseline.")
        return
    official = tree_files(source, revision, ".progress")
    committed = tree_files(target, target_head.strip().decode(), ".progress")
    indexed = {
        path: (mode, oid) for path, mode, oid, stage in index_entries(target, ".progress")
        if stage == b"0" and mode in FILE_MODES
    }
    for folder, pattern in ENTRY_PATTERNS.items():
        for path in sorted((destination / folder).iterdir()):
            if not re.fullmatch(pattern, path.name):
                continue
            relative = path.relative_to(target).as_posix()
            if inherited_entry(source, target, path, relative, official=official,
                               committed=committed, indexed=indexed):
                path.unlink()
                print(f"Removed inherited entry {relative}")
            else:
                print(f"Preserved entry {relative}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", type=Path, default=Path.cwd(), help="target Git worktree")
    parser.add_argument("--map", help="literal repository-relative path to a product roadmap")
    parser.add_argument("--remove-template-history", action="store_true",
                        help="prune exact inherited entries from a downstream root progress log")
    args = parser.parse_args()
    source = Path(__file__).resolve().parents[1]
    try:
        target = worktree_root(args.target)
        if args.remove_template_history:
            if args.map is not None:
                raise ValueError("Template history removal applies only to the root progress log")
            if not official_origin(source) or official_origin(target) is not False or source == target:
                raise ValueError("History removal requires the official template checkout and a separate downstream origin")
        revision = git(source, "rev-parse", "--verify", "HEAD").strip().decode()
        destination = progress_destination(target, args.map)
        contents = scaffold_contents(source, revision)
        print(f"Template revision {revision}")
        install_scaffold(destination, contents)
        if args.remove_template_history:
            prune_history(source, revision, target, destination)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Progress initialization failed. {exc}\n")


if __name__ == "__main__":
    sys.exit(main())
