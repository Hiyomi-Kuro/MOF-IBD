"""Shared project root and dated run-output paths for Python entry points."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def dated_run_dir(task_name: str, *, timestamp: datetime | None = None) -> Path:
    """Create a unique `.tmp/runs/YYYY-MM-DD/<task>_<time>` directory."""
    if not task_name or any(part in {".", ".."} for part in Path(task_name).parts):
        raise ValueError("task_name must be a non-empty safe path segment")
    now = timestamp or datetime.now().astimezone()
    day = now.strftime("%Y-%m-%d")
    stamp = now.strftime("%H%M%S_%f")
    output = PROJECT_ROOT / ".tmp" / "runs" / day / f"{task_name}_{stamp}"
    output.mkdir(parents=True, exist_ok=False)
    return output

