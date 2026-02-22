"""Memory filesystem operations for per-person dossier directories.

Each person gets a directory under memory_root containing markdown files
for different aspects of the relationship. Files are initialized with
section headers only -- the agent populates them over time.
"""

import os

from textingbot.memory.git_ops import git_add_and_commit

# The 7 markdown files created for each person's dossier directory.
PERSON_DOSSIER_FILES: list[str] = [
    "important_facts.md",
    "short_term_facts.md",
    "important_dates.md",
    "personality.md",
    "preferences.md",
    "communication_style.md",
    "specific_communication_style.md",
]

# The 3 markdown files created for the me/ directory.
# No specific_communication_style.md for me/ -- that file is per-person only.
ME_DOSSIER_FILES: list[str] = [
    "communication_style.md",
    "personality.md",
    "preferences.md",
]

# Markdown section header for each dossier file.
DOSSIER_HEADERS: dict[str, str] = {
    "important_facts.md": "# Important Facts\n",
    "short_term_facts.md": "# Short Term Facts\n",
    "important_dates.md": "# Important Dates\n",
    "personality.md": "# Personality\n",
    "preferences.md": "# Preferences\n",
    "communication_style.md": "# Communication Style\n",
    "specific_communication_style.md": "# Specific Communication Style\n",
}


def create_person_dossier(
    memory_root: str, slug: str, is_me: bool = False
) -> list[str]:
    """Create a person's dossier directory with markdown files.

    Creates the directory structure under memory_root/slug with the
    appropriate markdown files (7 for regular persons, 3 for me/).
    Each file gets its section header only. A medias/ subdirectory
    is also created. All new files are committed to the memory git repo.

    Args:
        memory_root: Path to the memory repository root.
        slug: The person's slug (directory name).
        is_me: If True, create the me/ dossier with 3 files instead of 7.

    Returns:
        List of created file paths relative to memory_root.
    """
    person_dir = os.path.join(memory_root, slug)
    os.makedirs(person_dir, exist_ok=True)

    # Create medias subdirectory (gitignored)
    medias_dir = os.path.join(person_dir, "medias")
    os.makedirs(medias_dir, exist_ok=True)

    # Select file list based on is_me flag
    file_list = ME_DOSSIER_FILES if is_me else PERSON_DOSSIER_FILES

    created_files: list[str] = []
    for filename in file_list:
        file_path = os.path.join(person_dir, filename)
        # Only write if file does not already exist (idempotent)
        if not os.path.exists(file_path):
            header = DOSSIER_HEADERS.get(filename, f"# {filename}\n")
            with open(file_path, "w") as f:
                f.write(header)

        # Track relative path from memory_root for git
        rel_path = os.path.join(slug, filename)
        created_files.append(rel_path)

    # Commit all created files to the memory git repo
    if created_files:
        git_add_and_commit(
            memory_root, created_files, f"init: create dossier for {slug}"
        )

    return created_files


def get_dossier_files(memory_root: str, slug: str) -> list[str]:
    """Return list of existing markdown files for a person's dossier.

    Args:
        memory_root: Path to the memory repository root.
        slug: The person's slug (directory name).

    Returns:
        List of markdown filenames found in the person's directory.
    """
    person_dir = os.path.join(memory_root, slug)
    if not os.path.isdir(person_dir):
        return []

    return [
        f
        for f in os.listdir(person_dir)
        if f.endswith(".md") and os.path.isfile(os.path.join(person_dir, f))
    ]


def ensure_media_dir(memory_root: str, slug: str) -> str:
    """Ensure the medias/ subdirectory exists for a person.

    Args:
        memory_root: Path to the memory repository root.
        slug: The person's slug (directory name).

    Returns:
        Absolute path to the medias/ directory.
    """
    medias_dir = os.path.join(memory_root, slug, "medias")
    os.makedirs(medias_dir, exist_ok=True)
    return medias_dir
