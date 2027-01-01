"""Platform-aware discovery of the pinned Zeo++ executable.

Windows copies use the preserved Cygwin runtime in
``07_科研代码/environments/zeopp-lsmo-cygwin/runtime/network.exe``.
Linux/Ubuntu builds compile the pinned upstream source checkout at
``02_GitHub工具/third_party/zeopp-lsmo/source/zeo++/network`` (both the
source checkout and its build products are local, ignored by Git).

Set ``MOF_IBD_ZEOOP_BINARY`` to override the platform default. Relative
override paths are resolved against the project root.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ENV_ZEO_BINARY = "MOF_IBD_ZEOOP_BINARY"

WINDOWS_RUNTIME_REL = Path("07_科研代码") / "environments" / "zeopp-lsmo-cygwin" / "runtime"
WINDOWS_BINARY_REL = WINDOWS_RUNTIME_REL / "network.exe"
LINUX_SOURCE_BINARY_REL = (
    Path("02_GitHub工具")
    / "third_party"
    / "zeopp-lsmo"
    / "source"
    / "zeo++"
    / "network"
)


def project_root() -> Path:
    """Return the MOF_IBD project root derived from this module location."""
    return Path(__file__).resolve().parents[3]


def is_windows() -> bool:
    return os.name == "nt" or sys.platform.startswith("win")


def _root(root: Path | None) -> Path:
    return Path(root).resolve() if root is not None else project_root()


def _override(root: Path) -> Path | None:
    raw = os.environ.get(ENV_ZEO_BINARY, "").strip()
    if not raw:
        return None
    path = Path(raw).expanduser()
    if not path.is_absolute():
        path = root / path
    return path


def windows_runtime_dir(root: Path | None = None) -> Path:
    return _root(root) / WINDOWS_RUNTIME_REL


def default_cygwin_bin(root: Path | None = None) -> Path | None:
    """Windows-only Cygwin bin directory used as PATH for network.exe."""
    return windows_runtime_dir(root) if is_windows() else None


def default_binary(root: Path | None = None) -> Path:
    """Return the preferred Zeo++ executable path for this platform.

    The path is returned even when the file is missing, so callers can report
    an actionable missing-binary error.
    """
    root_path = _root(root)
    override = _override(root_path)
    if override is not None:
        return override
    if is_windows():
        return root_path / WINDOWS_BINARY_REL
    return root_path / LINUX_SOURCE_BINARY_REL


def candidate_binaries(root: Path | None = None) -> list[Path]:
    """Return existing-path candidates in precedence order (no existence test)."""
    root_path = _root(root)
    candidates: list[Path] = []
    override = _override(root_path)
    if override is not None:
        candidates.append(override)
    if is_windows():
        candidates.append(root_path / WINDOWS_BINARY_REL)
    else:
        candidates.append(root_path / LINUX_SOURCE_BINARY_REL)
    seen: set[str] = set()
    unique: list[Path] = []
    for path in candidates:
        key = str(path)
        if key not in seen:
            seen.add(key)
            unique.append(path)
    return unique


def find_binary(root: Path | None = None) -> Path | None:
    """Return the first existing Zeo++ executable candidate, if any."""
    for path in candidate_binaries(root):
        if path.is_file():
            return path
    return None


def relative_display(path: Path, root: Path | None = None) -> str:
    """Return a project-relative POSIX path when possible, otherwise an absolute path."""
    root_path = _root(root)
    resolved = Path(path).resolve()
    try:
        return resolved.relative_to(root_path).as_posix()
    except ValueError:
        return resolved.as_posix()


def runtime_environment(binary: Path, root: Path | None = None,
                        base: dict[str, str] | None = None) -> dict[str, str]:
    """Build a subprocess environment with runtime DLL/binary directories on PATH."""
    env = dict(os.environ if base is None else base)
    directories: list[str] = []
    if is_windows():
        directories.append(str(windows_runtime_dir(root)))
    directories.append(str(Path(binary).resolve().parent))
    existing = env.get("PATH", "")
    if existing:
        directories.append(existing)
    seen: set[str] = set()
    unique: list[str] = []
    for item in directories:
        if item not in seen:
            seen.add(item)
            unique.append(item)
    env["PATH"] = os.pathsep.join(unique)
    return env
