"""
Layer 3 — Search tool. Simple, dependency-free text search across the repo.
"""
import re
from pathlib import Path
from typing import List, Dict

IGNORE_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", ".agent", "dist", "build"}
TEXT_EXTENSIONS = {
    ".py", ".js", ".ts", ".tsx", ".jsx", ".go", ".rs", ".java", ".rb", ".php",
    ".c", ".cpp", ".h", ".hpp", ".cs", ".md", ".txt", ".json", ".yaml", ".yml",
    ".toml", ".css", ".html", ".sh",
}


class SearchTools:
    def __init__(self, root: str):
        self.root = Path(root).resolve()

    def grep(self, pattern: str, max_results: int = 50) -> List[Dict]:
        regex = re.compile(pattern)
        results = []
        for path in self.root.rglob("*"):
            if any(part in IGNORE_DIRS for part in path.parts):
                continue
            if not path.is_file() or path.suffix not in TEXT_EXTENSIONS:
                continue
            try:
                for i, line in enumerate(path.read_text(errors="ignore").splitlines(), start=1):
                    if regex.search(line):
                        results.append({
                            "file": str(path.relative_to(self.root)),
                            "line": i,
                            "text": line.strip()[:200],
                        })
                        if len(results) >= max_results:
                            return results
            except (UnicodeDecodeError, PermissionError):
                continue
        return results
