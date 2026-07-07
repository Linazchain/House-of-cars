"""
Backup / Undo — a safety net for every mutating run.

Before write_file, replace_lines, append_file, delete_file, move_file, or
sync_directory touches a file for the first time in a given run, its
pre-change state gets snapshotted. At the end of the run, a manifest is
written so `cagent undo` can revert everything that run changed — files
that were modified get restored, files that were newly created get deleted.

This intentionally snapshots per-RUN, not per-step: the first touch to a
given path in a run wins, so undo reverts you to how things looked before
you typed the goal, not to some intermediate state mid-plan.
"""
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Dict, Optional


class BackupManager:
    def __init__(self, root: str):
        self.root = Path(root).resolve()
        self.run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")
        self.backup_dir = self.root / ".agent" / "backups" / self.run_id
        self.manifest: List[Dict] = []
        self._snapshotted = set()

    def snapshot(self, rel_path: str):
        """Records the pre-change state of a path, once per run."""
        if rel_path in self._snapshotted:
            return
        self._snapshotted.add(rel_path)
        src = self.root / rel_path
        if src.exists() and src.is_file():
            backup_file = f"{len(self.manifest)}_{Path(rel_path).name}"
            dest = self.backup_dir / backup_file
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest)
            self.manifest.append({"path": rel_path, "action": "modified", "backup_file": backup_file})
        else:
            # Didn't exist before this run touched it — undo means delete it.
            self.manifest.append({"path": rel_path, "action": "created", "backup_file": None})

    def snapshot_tree(self, dst_dir: str, files_that_will_change: List[str]):
        """For sync_directory: snapshot every destination file that's about to change."""
        for rel in files_that_will_change:
            self.snapshot(str(Path(dst_dir) / rel))

    def finalize(self, goal: str = "") -> Optional[str]:
        """Writes the manifest to disk and updates the 'latest' pointer. No-op if nothing changed."""
        if not self.manifest:
            return None
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        manifest_path = self.backup_dir / "manifest.json"
        manifest_path.write_text(json.dumps({
            "run_id": self.run_id, "goal": goal, "files": self.manifest,
        }, indent=2))

        latest_path = self.root / ".agent" / "backups" / "latest.json"
        latest_path.parent.mkdir(parents=True, exist_ok=True)
        latest_path.write_text(json.dumps({"run_id": self.run_id}))
        return self.run_id


def load_manifest(root: str, run_id: str) -> Optional[Dict]:
    path = Path(root).resolve() / ".agent" / "backups" / run_id / "manifest.json"
    if not path.exists():
        return None
    return json.loads(path.read_text())


def latest_run_id(root: str) -> Optional[str]:
    path = Path(root).resolve() / ".agent" / "backups" / "latest.json"
    if not path.exists():
        return None
    return json.loads(path.read_text()).get("run_id")


def apply_undo(root: str, run_id: str) -> List[str]:
    """Reverts every change recorded in the given run's manifest. Returns messages describing what happened."""
    root_path = Path(root).resolve()
    manifest = load_manifest(root, run_id)
    if not manifest:
        raise FileNotFoundError(f"No backup manifest found for run {run_id}")

    messages = []
    backup_dir = root_path / ".agent" / "backups" / run_id
    for entry in manifest["files"]:
        target = root_path / entry["path"]
        if entry["action"] == "created":
            if target.is_dir():
                shutil.rmtree(target)
                messages.append(f"Removed directory {entry['path']} (was created by that run)")
            elif target.exists():
                target.unlink()
                messages.append(f"Deleted {entry['path']} (was created by that run)")
            else:
                messages.append(f"{entry['path']} already gone, nothing to do")
        else:
            backup_file = backup_dir / entry["backup_file"]
            if not backup_file.exists():
                messages.append(f"⚠️  Backup missing for {entry['path']}, could not restore")
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(backup_file, target)
            messages.append(f"Restored {entry['path']}")
    return messages


def list_runs(root: str, limit: int = 10) -> List[Dict]:
    backups_root = Path(root).resolve() / ".agent" / "backups"
    if not backups_root.exists():
        return []
    runs = []
    for d in sorted(backups_root.iterdir(), reverse=True):
        if d.is_dir() and (d / "manifest.json").exists():
            m = json.loads((d / "manifest.json").read_text())
            runs.append({"run_id": m["run_id"], "goal": m.get("goal", ""), "file_count": len(m["files"])})
        if len(runs) >= limit:
            break
    return runs
