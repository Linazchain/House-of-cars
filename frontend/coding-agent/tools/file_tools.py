"""
Layer 4 — File Manager.

All file operations the agent is allowed to perform. Nothing outside
of these functions ever touches disk, so this is the single choke
point for auditing/safety.
"""
import os
import shutil
from pathlib import Path
from typing import List, Optional, Dict


class FileTools:
    def __init__(self, root: str):
        self.root = Path(root).resolve()

    def _resolve(self, path: str) -> Path:
        """Resolve a path and refuse to escape the project root."""
        p = (self.root / path).resolve()
        if self.root not in p.parents and p != self.root:
            raise PermissionError(f"Refusing to touch path outside project root: {path}")
        return p

    def read(self, path: str) -> str:
        p = self._resolve(path)
        if not p.exists():
            raise FileNotFoundError(path)
        return p.read_text(errors="replace")

    def read_many(self, paths: List[str], max_chars_each: int = 3000) -> Dict[str, str]:
        """Read several files in one call — cuts round-trips for cross-file reasoning."""
        out = {}
        for path in paths:
            p = self._resolve(path)
            if not p.exists():
                out[path] = f"<does not exist>"
                continue
            try:
                out[path] = p.read_text(errors="replace")[:max_chars_each]
            except (UnicodeDecodeError, PermissionError) as e:
                out[path] = f"<could not read: {e}>"
        return out

    def write(self, path: str, content: str) -> str:
        p = self._resolve(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content)
        return f"Wrote {p.relative_to(self.root)} ({len(content)} bytes)"

    def append(self, path: str, content: str) -> str:
        p = self._resolve(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("a") as f:
            f.write(content)
        return f"Appended to {p.relative_to(self.root)}"

    def replace_lines(self, path: str, start: int, end: int, content: str) -> str:
        """Replace a 1-indexed inclusive line range with new content."""
        p = self._resolve(path)
        lines = p.read_text().splitlines(keepends=True) if p.exists() else []
        new_lines = content.splitlines(keepends=True)
        if new_lines and not new_lines[-1].endswith("\n"):
            new_lines[-1] += "\n"
        lines[start - 1:end] = new_lines
        p.write_text("".join(lines))
        return f"Replaced lines {start}-{end} in {p.relative_to(self.root)}"

    def delete(self, path: str) -> str:
        p = self._resolve(path)
        if p.is_dir():
            shutil.rmtree(p)
        elif p.exists():
            p.unlink()
        else:
            return f"{path} did not exist"
        return f"Deleted {path}"

    def copy(self, src: str, dst: str) -> str:
        s, d = self._resolve(src), self._resolve(dst)
        d.parent.mkdir(parents=True, exist_ok=True)
        if s.is_dir():
            shutil.copytree(s, d, dirs_exist_ok=True)
        else:
            shutil.copy2(s, d)
        return f"Copied {src} -> {dst}"

    def _walk_files(self, dir_path: Path, ignore: set) -> List[Path]:
        return [
            p for p in sorted(dir_path.rglob("*"))
            if p.is_file() and not any(part in ignore for part in p.relative_to(dir_path).parts)
        ]

    def diff_tree(self, src: str, dst: str) -> str:
        """
        Compares two directories (or two single files) file-by-file and returns
        one combined unified diff — the cross-directory equivalent of make_diff().
        Read-only; doesn't touch either side.
        """
        import difflib
        ignore = {".git", "node_modules", "__pycache__", ".venv", "venv", ".agent", "dist", "build"}
        s_path, d_path = self._resolve(src), self._resolve(dst)

        if s_path.is_file() or d_path.is_file():
            s_text = s_path.read_text(errors="replace") if s_path.exists() else ""
            d_text = d_path.read_text(errors="replace") if d_path.exists() else ""
            diff = "".join(difflib.unified_diff(
                d_text.splitlines(keepends=True), s_text.splitlines(keepends=True),
                fromfile=f"dst:{dst}", tofile=f"src:{src}",
            ))
            return diff or f"No differences between {src} and {dst}."

        s_files = self._walk_files(s_path, ignore) if s_path.exists() else []
        report = []
        for sf in s_files:
            rel = sf.relative_to(s_path)
            df = d_path / rel
            try:
                s_text = sf.read_text(errors="replace")
            except UnicodeDecodeError:
                report.append(f"=== {rel} === (binary, skipped)")
                continue
            if not df.exists():
                report.append(f"=== {rel} === (NEW FILE, does not exist in {dst})")
                continue
            d_text = df.read_text(errors="replace")
            if s_text == d_text:
                continue
            diff = "".join(difflib.unified_diff(
                d_text.splitlines(keepends=True), s_text.splitlines(keepends=True),
                fromfile=f"dst:{rel}", tofile=f"src:{rel}",
            ))
            report.append(f"=== {rel} ===\n{diff}")

        if not report:
            return f"No differences found between {src} and {dst}."
        return "\n".join(report)

    def sync_tree(self, src: str, dst: str) -> str:
        """
        Applies every file from src onto dst (creating/overwriting as needed).
        Call diff_tree first and get approval — this makes no safety decisions
        of its own, it just executes.
        """
        ignore = {".git", "node_modules", "__pycache__", ".venv", "venv", ".agent", "dist", "build"}
        s_path, d_path = self._resolve(src), self._resolve(dst)
        if not s_path.exists():
            raise FileNotFoundError(src)

        if s_path.is_file():
            return self.copy(src, dst)

        count = 0
        for sf in self._walk_files(s_path, ignore):
            rel = sf.relative_to(s_path)
            df = d_path / rel
            df.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(sf, df)
            count += 1
        return f"Synced {count} file(s) from {src} to {dst}"
        s, d = self._resolve(src), self._resolve(dst)
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(s), str(d))
        return f"Moved {src} -> {dst}"

    def list_dir(self, path: str = ".", max_entries: int = 200) -> List[str]:
        p = self._resolve(path)
        ignore = {".git", "node_modules", "__pycache__", ".venv", "venv", ".agent", "dist", "build"}
        out = []
        for entry in sorted(p.rglob("*")):
            if any(part in ignore for part in entry.parts):
                continue
            out.append(str(entry.relative_to(self.root)))
            if len(out) >= max_entries:
                out.append("... (truncated)")
                break
        return out

    def exists(self, path: str) -> bool:
        return self._resolve(path).exists()

    def is_file(self, path: str) -> bool:
        return self._resolve(path).is_file()
