#!/usr/bin/env python
"""Phase 28 evidence-JSON reader: UTF-8 BOM tolerant, byte-exact SHA.

Phase 27 recorded F27-02: every evidence reader used
``path.read_text(encoding="utf-8")`` followed by ``json.loads``.  A JSON file
written by a Windows editor with a UTF-8 BOM raised an uncaught
``JSONDecodeError`` traceback instead of a clear refusal.  The file still could
not become evidence, so this was a robustness gap, not a gate bypass — but a
traceback is not an auditable rejection.

Rules enforced here:

* the raw bytes are what SHA-256 is computed over (a BOM changes the SHA; it is
  never normalised away before hashing);
* both plain UTF-8 and UTF-8-with-BOM decode; UTF-16/UTF-32/latin-1 do not;
* an empty file, a truncated document, a non-object document and invalid JSON
  all raise :class:`EvidenceError` with a stable, printable reason;
* no caller may treat a failed read as an empty/passing payload.

``EvidenceError`` subclasses :class:`ValueError` so existing ``except ValueError``
handlers keep working and fail closed.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

PHASE = 28
SCHEMA = "phase28-evidence-json-v1"


class EvidenceError(ValueError):
    """A readable, stable rejection reason; never a scientific verdict."""


def read_bytes(path) -> bytes:
    path = Path(path)
    if not path.exists():
        raise EvidenceError(f"EVIDENCE_MISSING:{path}")
    if not path.is_file():
        raise EvidenceError(f"EVIDENCE_NOT_A_FILE:{path}")
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise EvidenceError(f"EVIDENCE_UNREADABLE:{path}:{exc}")
    if not data:
        raise EvidenceError(f"EVIDENCE_EMPTY:{path.name}")
    return data


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path) -> str:
    """SHA-256 of the original bytes (BOM included when present)."""
    return sha256_bytes(read_bytes(path))


def loads(data, *, label: str = "evidence") -> dict:
    if isinstance(data, str):
        raise TypeError("loads() takes bytes; use loads_text() for str input")
    if not isinstance(data, (bytes, bytearray)):
        raise TypeError(f"loads() needs bytes, got {type(data).__name__}")
    data = bytes(data)
    if not data.strip():
        raise EvidenceError(f"{label}:EVIDENCE_EMPTY")
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise EvidenceError(f"{label}:EVIDENCE_NOT_UTF8:{exc.reason}"
                            f"@{exc.start}")
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise EvidenceError(f"{label}:EVIDENCE_JSON_INVALID:{exc.msg}"
                            f"@line{exc.lineno}:col{exc.colno}")
    if not isinstance(payload, dict):
        raise EvidenceError(f"{label}:EVIDENCE_NOT_OBJECT:"
                            f"{type(payload).__name__}")
    return payload


def loads_text(text: str, *, label: str = "evidence") -> dict:
    if not isinstance(text, str):
        raise TypeError(f"loads_text() needs str, got {type(text).__name__}")
    return loads(text.encode("utf-8"), label=label)


def load(path, *, label: str | None = None) -> dict:
    path = Path(path)
    return loads(read_bytes(path), label=label or f"evidence:{path.name}")


def describe(path) -> dict:
    """Non-failing metadata block used in evidence records."""
    path = Path(path)
    if not path.exists():
        return {"path": path.as_posix(), "exists": False, "sha256": "",
                "bytes": 0}
    data = path.read_bytes()
    return {"path": path.as_posix(), "exists": True,
            "sha256": sha256_bytes(data), "bytes": len(data)}
