"""Small write helpers for Phase 17 scripts.

The project lives on a cloud-synced drive (BaiduSyncdisk).  The sync client can
hold a destination file open for a few seconds, which makes a direct
``write_text`` fail with ``PermissionError`` on Windows.  These helpers write to
a unique temporary file and then retry an atomic replace.  They do not change
file contents or encoding.
"""
from __future__ import annotations

import csv
import io
import os
import time
from pathlib import Path


def _replace_with_retry(tmp: Path, dst: Path, attempts: int = 40) -> None:
    last = None
    for _ in range(attempts):
        try:
            os.replace(tmp, dst)
            return
        except PermissionError as exc:  # destination briefly locked by sync
            last = exc
            time.sleep(0.5)
    if last is not None:
        raise last


def write_text_retry(path: Path, text: str, encoding: str = "utf-8") -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp{os.getpid()}")
    tmp.write_text(text, encoding=encoding)
    _replace_with_retry(tmp, path)


def write_bytes_retry(path: Path, data: bytes) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp{os.getpid()}")
    tmp.write_bytes(data)
    _replace_with_retry(tmp, path)


def write_csv_retry(path: Path, rows, fieldnames=None, encoding: str = "utf-8-sig") -> None:
    buf = io.StringIO(newline="")
    if fieldnames is None:
        fieldnames = list(rows[0].keys())
    w = csv.DictWriter(buf, fieldnames=fieldnames, extrasaction="ignore")
    w.writeheader()
    w.writerows(rows)
    write_text_retry(path, buf.getvalue(), encoding=encoding)
