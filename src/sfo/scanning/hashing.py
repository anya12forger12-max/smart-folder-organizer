"""Local streaming hashes.

Hashing is strictly read-only and bounded in memory: files are processed in
fixed-size chunks, so a multi-gigabyte file never loads into RAM. Hashes are
used only for identity/duplicate detection — never as permission to modify
a file — and never leave the machine.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

_CHUNK_SIZE = 128 * 1024

# A hostile folder can contain many sparse files of the same huge size.
# Hashing every one of them in full is a CPU/I/O DoS during a preview, so
# cap the total bytes hashed per analysis run. Files past the budget are
# excluded from duplicate detection rather than stalling the CLI.
MAX_HASH_BYTES_PER_RUN = 2 * 1024 * 1024 * 1024  # 2 GiB
_remaining: int | None = None


class HashBudgetExhausted(OSError):
    """Raised when a hashing run has consumed its byte budget."""


def begin_hash_run(limit: int = MAX_HASH_BYTES_PER_RUN) -> None:
    global _remaining
    _remaining = limit


def end_hash_run() -> None:
    global _remaining
    _remaining = None


def budgeted_hash_file(fs, path: Path) -> str:  # noqa: ANN001 - FileSystem
    """Charge a file's size to the current run's budget, then hash it.

    Used by the duplicate CLI where hashing goes through the FileSystem
    abstraction rather than this module's direct reader.
    """
    global _remaining
    info = fs.inspect(path)
    size = info.size or 0
    if _remaining is not None:
        if _remaining < size:
            raise HashBudgetExhausted("duplicate-analysis hash budget exhausted")
        _remaining -= size
    return fs.hash_file(path)


def sha256_file(path: Path, algorithm: str = "sha256") -> str:
    global _remaining
    if algorithm != "sha256":
        raise ValueError(f"unsupported hash algorithm: {algorithm}")
    digest = hashlib.sha256()
    remaining = _remaining
    with open(path, "rb") as handle:
        while chunk := handle.read(_CHUNK_SIZE):
            if remaining is not None:
                if remaining < len(chunk):
                    _remaining = 0
                    raise HashBudgetExhausted("duplicate-analysis hash budget exhausted")
                remaining -= len(chunk)
            digest.update(chunk)
    if _remaining is not None and remaining is not None:
        _remaining = remaining
    return digest.hexdigest()
