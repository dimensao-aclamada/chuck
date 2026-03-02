"""Chuck — main orchestrator class."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Dict, List, Optional, Union

from .context import ContextDef
from .digest import build_diff_digest, build_digest
from .snapshot import Snapshot, SnapshotDiff, build_snapshot, diff_snapshots


class ChuckError(Exception):
    """Base exception for Chuck errors."""


class ContextNotFoundError(ChuckError):
    """Raised when a named context does not exist."""


class NoSnapshotError(ChuckError):
    """Raised when no snapshot exists for a context."""


class Chuck:
    """
    Main Chuck interface. One instance per project root.

    Usage:
        c = chuck.init(".")
        c.context("src", ["src/**/*.py"])
        c.snapshot("src")
        digest = c.digest("src")
    """

    CHUCK_DIR = ".chuck"
    CONFIG_FILE = "config.json"

    def __init__(self, root: Path):
        self.root = root.resolve()
        self.chuck_dir = self.root / self.CHUCK_DIR
        self._config: Dict = {"contexts": {}, "settings": {}}
        self._token_cache: Dict[str, int] = {}
        if self.chuck_dir.exists():
            self._load_config()

    # ─── Initialization ───────────────────────────────────────────────────────

    @classmethod
    def init(cls, path: str = ".") -> "Chuck":
        """Initialize .chuck/ at the given path. Idempotent."""
        root = Path(path).resolve()
        chuck_dir = root / cls.CHUCK_DIR
        chuck_dir.mkdir(parents=True, exist_ok=True)
        (chuck_dir / "contexts").mkdir(exist_ok=True)

        instance = cls(root)
        instance._save_config()
        return instance

    # ─── Config ───────────────────────────────────────────────────────────────

    def _config_path(self) -> Path:
        return self.chuck_dir / self.CONFIG_FILE

    def _load_config(self):
        config_path = self._config_path()
        if config_path.exists():
            try:
                self._config = json.loads(config_path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                self._config = {"contexts": {}, "settings": {}}

    def _save_config(self):
        self.chuck_dir.mkdir(parents=True, exist_ok=True)
        self._config_path().write_text(
            json.dumps(self._config, indent=2), encoding="utf-8"
        )

    # ─── Context management ───────────────────────────────────────────────────

    def context(
        self,
        name: str,
        paths: List[str],
        ignore: Optional[List[str]] = None,
    ) -> "Chuck":
        """Define or update a named context."""
        ctx = ContextDef(name=name, paths=paths, ignore=ignore or [])
        self._config.setdefault("contexts", {})[name] = ctx.to_dict()
        self._save_config()
        # Ensure context directory exists
        ctx_dir = self.chuck_dir / "contexts" / name
        ctx_dir.mkdir(parents=True, exist_ok=True)
        (ctx_dir / "snapshots").mkdir(exist_ok=True)
        return self

    def contexts(self) -> List[str]:
        """List all defined context names."""
        return list(self._config.get("contexts", {}).keys())

    def _get_context_def(self, name: str) -> ContextDef:
        ctx_data = self._config.get("contexts", {}).get(name)
        if ctx_data is None:
            raise ContextNotFoundError(f"No context named '{name}'. Define it with chuck.context().")
        return ContextDef.from_dict(ctx_data)

    def _context_dir(self, name: str) -> Path:
        return self.chuck_dir / "contexts" / name

    def _snapshots_dir(self, name: str) -> Path:
        return self._context_dir(name) / "snapshots"

    def _manifest_path(self, name: str) -> Path:
        return self._context_dir(name) / "manifest.json"

    # ─── Snapshot management ──────────────────────────────────────────────────

    def snapshot(
        self,
        name: str,
        token_counter: Optional[Callable[[str], int]] = None,
    ) -> Snapshot:
        """Take a snapshot of the named context."""
        ctx_def = self._get_context_def(name)
        chuckignore_path = self.root / ".chuckignore"
        files = ctx_def.resolve_files(self.root, chuckignore_path)

        snap = build_snapshot(
            context_name=name,
            files=files,
            root=self.root,
            token_counter=token_counter,
            token_cache=self._token_cache,
        )

        snap_dir = self._snapshots_dir(name)
        snap_dir.mkdir(parents=True, exist_ok=True)

        # Use ISO timestamp as filename (colons replaced for filesystem compat)
        safe_ts = snap.timestamp.replace(":", "-")
        snap_path = snap_dir / f"{safe_ts}.json"
        snap.save(snap_path)

        # Also update manifest
        snap.save(self._manifest_path(name))

        return snap

    def _list_snapshot_paths(self, name: str) -> List[Path]:
        """Return snapshot paths sorted oldest-first."""
        snap_dir = self._snapshots_dir(name)
        if not snap_dir.exists():
            return []
        return sorted(snap_dir.glob("*.json"))

    def _load_snapshot(self, name: str, snap_path: Path) -> Snapshot:
        return Snapshot.load(snap_path, self.root)

    def _latest_snapshot(self, name: str) -> Optional[Snapshot]:
        paths = self._list_snapshot_paths(name)
        if not paths:
            return None
        return self._load_snapshot(name, paths[-1])

    def _previous_snapshot(self, name: str) -> Optional[Snapshot]:
        """Return the second-to-last snapshot."""
        paths = self._list_snapshot_paths(name)
        if len(paths) < 2:
            return None
        return self._load_snapshot(name, paths[-2])

    # ─── Diff ─────────────────────────────────────────────────────────────────

    def diff(
        self,
        name: str,
        from_snapshot: Optional[str] = None,
        to_snapshot: Optional[str] = None,
        token_counter: Optional[Callable[[str], int]] = None,
    ) -> SnapshotDiff:
        """
        Compare snapshots. Defaults: from=previous snapshot, to=current working state.
        Pass snapshot timestamps to compare specific snapshots.
        """
        self._get_context_def(name)  # validates context exists

        if to_snapshot is None:
            # Take a fresh snapshot of current state without persisting
            ctx_def = self._get_context_def(name)
            files = ctx_def.resolve_files(self.root, self.root / ".chuckignore")
            to_snap = build_snapshot(name, files, self.root, token_counter, self._token_cache)
        else:
            to_snap = self._find_snapshot_by_ts(name, to_snapshot)

        if from_snapshot is None:
            from_snap = self._latest_snapshot(name)
        else:
            from_snap = self._find_snapshot_by_ts(name, from_snapshot)

        return diff_snapshots(name, from_snap, to_snap, self.root)

    def _find_snapshot_by_ts(self, name: str, ts: str) -> Optional[Snapshot]:
        safe_ts = ts.replace(":", "-")
        paths = self._list_snapshot_paths(name)
        for p in paths:
            if safe_ts in p.stem:
                return self._load_snapshot(name, p)
        raise ChuckError(f"Snapshot '{ts}' not found for context '{name}'.")

    # ─── Digest ───────────────────────────────────────────────────────────────

    def digest(
        self,
        name: str,
        token_budget: Optional[int] = None,
        format: str = "markdown",
        token_counter: Optional[Callable[[str], int]] = None,
    ) -> Union[str, List[str]]:
        """Produce a digest of the named context from the latest snapshot."""
        snap = self._latest_snapshot(name)
        if snap is None:
            raise NoSnapshotError(
                f"No snapshot for context '{name}'. Run chuck.snapshot('{name}') first."
            )
        return build_digest(
            context_name=name,
            snapshot=snap,
            root=self.root,
            token_budget=token_budget,
            format=format,
            token_counter=token_counter,
        )

    def diff_digest(
        self,
        name: str,
        token_budget: Optional[int] = None,
        format: str = "markdown",
        token_counter: Optional[Callable[[str], int]] = None,
    ) -> Union[str, List[str]]:
        """Produce a digest of only what changed since the last snapshot."""
        snap = self._latest_snapshot(name)
        if snap is None:
            raise NoSnapshotError(
                f"No snapshot for context '{name}'. Run chuck.snapshot('{name}') first."
            )
        diff = self.diff(name, token_counter=token_counter)
        return build_diff_digest(
            context_name=name,
            diff=diff,
            snapshot=snap,
            root=self.root,
            token_budget=token_budget,
            format=format,
            token_counter=token_counter,
        )

    # ─── Status ───────────────────────────────────────────────────────────────

    def status(self, name: Optional[str] = None) -> Dict:
        """Return metadata about a context (or all contexts)."""
        if name is not None:
            return self._context_status(name)
        return {n: self._context_status(n) for n in self.contexts()}

    def _context_status(self, name: str) -> Dict:
        ctx_def = self._get_context_def(name)
        snap = self._latest_snapshot(name)
        snap_paths = self._list_snapshot_paths(name)

        current_files = ctx_def.resolve_files(self.root, self.root / ".chuckignore")
        current_count = len(current_files)

        result = {
            "name": name,
            "paths": ctx_def.paths,
            "file_count": current_count,
            "snapshot_count": len(snap_paths),
            "last_snapshot": snap.timestamp if snap else None,
            "total_tokens": snap.total_tokens if snap else 0,
            "files_changed_since_snapshot": None,
        }

        if snap:
            diff = self.diff(name)
            result["files_changed_since_snapshot"] = len(diff.changed_files)

        return result

    # ─── Reset ────────────────────────────────────────────────────────────────

    def reset(self, name: Optional[str] = None):
        """Remove snapshots for a context (or all contexts). Does not delete source files."""
        import shutil
        targets = [name] if name else self.contexts()
        for ctx_name in targets:
            snap_dir = self._snapshots_dir(ctx_name)
            if snap_dir.exists():
                shutil.rmtree(snap_dir)
                snap_dir.mkdir(parents=True, exist_ok=True)
            manifest = self._manifest_path(ctx_name)
            if manifest.exists():
                manifest.unlink()

    # ─── Docs generation ─────────────────────────────────────────────────────

    def docs(self, name: str) -> Dict[str, str]:
        """
        Generate CHUCK.md (human-readable) and AGENTS.md (LLM-optimized) at project root.
        Returns dict with paths to generated files.
        """
        ctx_def = self._get_context_def(name)
        snap = self._latest_snapshot(name)

        # Build file tree
        files = ctx_def.resolve_files(self.root, self.root / ".chuckignore")
        tree_lines = []
        for f in sorted(files):
            try:
                rel = f.relative_to(self.root)
            except ValueError:
                rel = f
            token_info = ""
            if snap and rel.as_posix() in snap.files:
                token_info = f" ({snap.files[rel.as_posix()].tokens} tokens)"
            tree_lines.append(f"  {rel}{token_info}")

        # CHUCK.md — human-readable summary
        chuck_md_lines = [
            f"# Chuck Context: {name}",
            "",
            f"Generated: {datetime.now(timezone.utc).isoformat()}",
            f"Files: {len(files)}",
            f"Total tokens: {snap.total_tokens if snap else 'not snapshotted'}",
            f"Last snapshot: {snap.timestamp if snap else 'none'}",
            "",
            "## File Tree",
            "",
            *tree_lines,
            "",
        ]

        if snap:
            diff = self.diff(name)
            if diff.has_changes:
                chuck_md_lines += [
                    "## Changes Since Last Snapshot",
                    "",
                    f"- Added: {len(diff.added)} files",
                    f"- Removed: {len(diff.removed)} files",
                    f"- Modified: {len(diff.modified)} files",
                    "",
                ]

        chuck_md = "\n".join(chuck_md_lines)
        chuck_path = self.root / "CHUCK.md"
        chuck_path.write_text(chuck_md, encoding="utf-8")

        # AGENTS.md — machine-readable, LLM-optimized
        digest_content = self.digest(name, format="markdown") if snap else (
            f"# Context: {name}\n\nNo snapshot taken yet. Run: chuck snap {name}\n"
        )
        if isinstance(digest_content, list):
            digest_content = digest_content[0]  # First chunk for AGENTS.md

        agents_path = self.root / "AGENTS.md"
        agents_path.write_text(digest_content, encoding="utf-8")

        return {
            "chuck_md": str(chuck_path),
            "agents_md": str(agents_path),
        }
