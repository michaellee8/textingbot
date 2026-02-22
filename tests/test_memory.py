"""Tests for the memory filesystem and git operations.

Covers dossier creation (7-file person and 3-file me/), medias directory,
git initialization, gitignore for medias, header-only file content,
git commit tracking, and idempotent dossier creation.
"""

import os

import pytest
from git import Repo

from textingbot.memory.filesystem import (
    DOSSIER_HEADERS,
    ME_DOSSIER_FILES,
    PERSON_DOSSIER_FILES,
    create_person_dossier,
    get_dossier_files,
)
from textingbot.memory.git_ops import init_memory_repo


@pytest.fixture
def memory_root(tmp_path):
    """Create and initialize a temporary memory repository."""
    root = str(tmp_path / "memory")
    init_memory_repo(root)
    return root


def test_init_memory_repo(tmp_path):
    """init_memory_repo creates .git dir and .gitignore with medias pattern."""
    root = str(tmp_path / "memory")
    repo = init_memory_repo(root)

    assert os.path.isdir(os.path.join(root, ".git"))
    assert isinstance(repo, Repo)

    gitignore_path = os.path.join(root, ".gitignore")
    assert os.path.isfile(gitignore_path)

    with open(gitignore_path) as f:
        content = f.read()
    assert "**/medias/" in content


def test_create_person_dossier_7_files(memory_root):
    """Create person dossier, verify exactly 7 files exist with correct names."""
    created = create_person_dossier(memory_root, "sarah")

    assert len(created) == 7

    person_dir = os.path.join(memory_root, "sarah")
    md_files = sorted(
        f for f in os.listdir(person_dir)
        if f.endswith(".md")
    )
    expected = sorted(PERSON_DOSSIER_FILES)
    assert md_files == expected


def test_create_me_dossier_3_files(memory_root):
    """Create me/ dossier, verify exactly 3 files (no specific_communication_style.md)."""
    created = create_person_dossier(memory_root, "me", is_me=True)

    assert len(created) == 3

    me_dir = os.path.join(memory_root, "me")
    md_files = sorted(
        f for f in os.listdir(me_dir)
        if f.endswith(".md")
    )
    expected = sorted(ME_DOSSIER_FILES)
    assert md_files == expected

    # Ensure specific_communication_style.md is NOT present
    assert "specific_communication_style.md" not in md_files


def test_medias_dir_created(memory_root):
    """Verify medias/ subdirectory exists after dossier creation."""
    create_person_dossier(memory_root, "mike")

    medias_dir = os.path.join(memory_root, "mike", "medias")
    assert os.path.isdir(medias_dir)


def test_medias_gitignored(memory_root):
    """Create dossier, add a file in medias/, verify git treats it as ignored."""
    create_person_dossier(memory_root, "alex")

    # Create a file inside medias/
    medias_dir = os.path.join(memory_root, "alex", "medias")
    test_file = os.path.join(medias_dir, "photo.jpg")
    with open(test_file, "w") as f:
        f.write("fake image data")

    repo = Repo(memory_root)
    # The file in medias/ should be ignored by git
    ignored = repo.ignored(test_file)
    assert len(ignored) > 0, "medias/ file should be gitignored"


def test_dossier_files_have_headers_only(memory_root):
    """Verify each file contains only the section header line."""
    create_person_dossier(memory_root, "emma")

    for filename in PERSON_DOSSIER_FILES:
        file_path = os.path.join(memory_root, "emma", filename)
        with open(file_path) as f:
            content = f.read()

        expected_header = DOSSIER_HEADERS[filename]
        assert content == expected_header, (
            f"{filename} should contain only header, got: {content!r}"
        )


def test_git_commit_on_dossier_creation(memory_root):
    """Verify git log shows commit for dossier creation."""
    create_person_dossier(memory_root, "jake")

    repo = Repo(memory_root)
    commits = list(repo.iter_commits())

    # Should have at least 2 commits: init + dossier creation
    assert len(commits) >= 2

    # Most recent commit should reference the slug
    latest_msg = commits[0].message
    assert "jake" in latest_msg


def test_duplicate_dossier_creation_idempotent(memory_root):
    """Call create_person_dossier twice for same slug, verify no error and files unchanged."""
    first_result = create_person_dossier(memory_root, "lily")
    second_result = create_person_dossier(memory_root, "lily")

    # Both calls should return the same file list
    assert first_result == second_result

    # Files should still have headers only (not duplicated)
    for filename in PERSON_DOSSIER_FILES:
        file_path = os.path.join(memory_root, "lily", filename)
        with open(file_path) as f:
            content = f.read()
        expected_header = DOSSIER_HEADERS[filename]
        assert content == expected_header


def test_get_dossier_files(memory_root):
    """get_dossier_files returns all markdown files for a person."""
    create_person_dossier(memory_root, "noah")

    files = get_dossier_files(memory_root, "noah")
    assert len(files) == 7
    assert all(f.endswith(".md") for f in files)


def test_get_dossier_files_nonexistent(memory_root):
    """get_dossier_files returns empty list for nonexistent person."""
    files = get_dossier_files(memory_root, "nonexistent")
    assert files == []
