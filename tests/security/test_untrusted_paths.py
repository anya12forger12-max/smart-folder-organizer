"""Regression tests for symlink containment, forged journals and hash DoS."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from sfo.errors import PathOutsideRootError
from sfo.security.containment import require_no_symlink_components, resolve_within
from sfo.undo.reverse_plan import build_reverse_plan


def _journal(root: Path, path: Path, source: Path, destination: Path) -> Path:
    journal = root / "journal.jsonl"
    journal.write_text(
        json.dumps({"kind": "OPERATION", "root": str(root), "operation_id": "OP-1"})
        + "\n"
        + json.dumps(
            {
                "kind": "ACTION",
                "operation_id": "OP-1",
                "action_id": 1,
                "state": "VERIFIED",
                "source": str(source),
                "destination": str(destination),
                "timestamp": "2026-01-01T00:00:00.000+00:00",
            }
        )
        + "\n",
        encoding="utf-8",
    )
    return journal


def test_resolve_within_rejects_dotdot_escape(tmp_path: Path):
    root = tmp_path / "root"
    root.mkdir()
    with pytest.raises(PathOutsideRootError):
        resolve_within(root, root / ".." / "outside")


def test_symlink_components_are_rejected(tmp_path: Path):
    root = tmp_path / "root"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (root / "Uncategorized").symlink_to(outside, target_is_directory=True)

    with pytest.raises(PathOutsideRootError):
        require_no_symlink_components(root, root / "Uncategorized" / "doc.txt")


def test_forged_journal_with_dotdot_is_refused(tmp_path: Path):
    root = tmp_path / "root"
    root.mkdir()
    journal = _journal(
        root,
        root / "journal.jsonl",
        root / ".." / "secret.txt",
        root / "receivable.txt",
    )
    with pytest.raises(PathOutsideRootError):
        build_reverse_plan(journal, root)


def test_forged_journal_through_symlink_is_refused(tmp_path: Path):
    root = tmp_path / "root"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (root / "Uncategorized").symlink_to(outside, target_is_directory=True)
    journal = _journal(
        root,
        root / "journal.jsonl",
        root / "Uncategorized" / "secret.txt",
        root / "receivable.txt",
    )
    with pytest.raises(PathOutsideRootError):
        build_reverse_plan(journal, root)
