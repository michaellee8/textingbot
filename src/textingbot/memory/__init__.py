"""Memory filesystem module for textingbot.

Re-exports key functions for convenient imports:
    from textingbot.memory import create_person_dossier, init_memory_repo, ...
"""

from textingbot.memory.filesystem import (
    DOSSIER_HEADERS,
    ME_DOSSIER_FILES,
    PERSON_DOSSIER_FILES,
    create_person_dossier,
    ensure_media_dir,
    get_dossier_files,
)
from textingbot.memory.git_ops import (
    git_add_and_commit,
    git_stage,
    init_memory_repo,
)

__all__ = [
    "PERSON_DOSSIER_FILES",
    "ME_DOSSIER_FILES",
    "DOSSIER_HEADERS",
    "create_person_dossier",
    "get_dossier_files",
    "ensure_media_dir",
    "init_memory_repo",
    "git_add_and_commit",
    "git_stage",
]
