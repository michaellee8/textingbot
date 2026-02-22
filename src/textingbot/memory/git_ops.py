"""Git operations for the memory filesystem.

Provides init, add, and commit operations ONLY. No destructive operations
(reset, revert, checkout, branch) are permitted per MEMO-08.

Uses a threading.Lock to serialize git index operations and prevent
index.lock conflicts during concurrent access.
"""

import os
import threading

from git import Repo

# Module-level lock to serialize all git index operations.
# Prevents index.lock conflicts when multiple threads/coroutines
# attempt concurrent git operations on the same repository.
_git_lock = threading.Lock()


def init_memory_repo(memory_root: str) -> Repo:
    """Initialize or open the memory git repository.

    If .git does not exist in memory_root, initializes a new repo with
    a .gitignore that excludes all medias/ directories, then commits
    the .gitignore as the initial commit.

    If .git already exists, opens and returns the existing repo.

    Args:
        memory_root: Absolute or relative path to the memory directory.

    Returns:
        The git.Repo instance for the memory repository.
    """
    os.makedirs(memory_root, exist_ok=True)
    git_dir = os.path.join(memory_root, ".git")

    if not os.path.isdir(git_dir):
        repo = Repo.init(memory_root)

        # Create .gitignore to exclude media directories
        gitignore_path = os.path.join(memory_root, ".gitignore")
        with open(gitignore_path, "w") as f:
            f.write("**/medias/\n")

        with _git_lock:
            repo.index.add([".gitignore"])
            repo.index.commit("init: memory repository")

        return repo

    return Repo(memory_root)


def git_add_and_commit(memory_root: str, files: list[str], message: str) -> str:
    """Stage files and create a commit in the memory repository.

    Args:
        memory_root: Path to the memory repository root.
        files: List of file paths relative to memory_root to stage.
        message: Commit message.

    Returns:
        The hexsha of the created commit.
    """
    repo = Repo(memory_root)

    with _git_lock:
        repo.index.add(files)
        commit = repo.index.commit(message)

    return commit.hexsha


def git_stage(memory_root: str, files: list[str]) -> None:
    """Stage files in the memory repository index without committing.

    Useful for batch operations where multiple files should be staged
    before a single commit.

    Args:
        memory_root: Path to the memory repository root.
        files: List of file paths relative to memory_root to stage.
    """
    repo = Repo(memory_root)

    with _git_lock:
        repo.index.add(files)
