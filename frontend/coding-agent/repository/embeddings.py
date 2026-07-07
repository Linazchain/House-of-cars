"""
Semantic search — a companion to the regex-based SearchTools.

Instead of exact pattern matching, this embeds each source file with a
free local Ollama embedding model (nomic-embed-text) and finds the
files most semantically similar to a natural-language query, e.g.
"where do we validate the signup form" without needing to know exact
function/variable names.

Embeddings are cached in .agent/embeddings.json and only recomputed
for files that changed (by mtime+size fingerprint), so repeated
`cagent` runs stay cheap.
"""
import json
import math
from pathlib import Path
from typing import Dict, List, Tuple

from agent.llm import OllamaClient, OllamaError

IGNORE_DIRS = {
    ".git", "node_modules", "__pycache__", ".venv", "venv", ".agent", "dist", "build",
    ".next", "out", "coverage", ".turbo", ".cache", "public", "vendor",
}
TEXT_EXTENSIONS = {
    ".py", ".js", ".ts", ".tsx", ".jsx", ".go", ".rs", ".java", ".rb", ".php",
    ".c", ".cpp", ".h", ".hpp", ".cs", ".md", ".css", ".html",
}
MAX_FILE_CHARS = 4000       # per-file chunk sent to the embedding model
MAX_FILE_BYTES = 200_000    # skip anything bigger (generated/minified/bundled files)
MAX_FILES = 400             # safety cap so this never runs away on a huge repo


def _fingerprint(path: Path) -> str:
    st = path.stat()
    return f"{st.st_mtime_ns}:{st.st_size}"


def _cosine(a: List[float], b: List[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


class SemanticIndex:
    def __init__(self, root: str, llm: OllamaClient, embed_model: str = "nomic-embed-text"):
        self.root = Path(root).resolve()
        self.cache_path = self.root / ".agent" / "embeddings.json"
        self.llm = llm
        self.embed_model = embed_model

    def _load_cache(self) -> Dict:
        if self.cache_path.exists():
            try:
                return json.loads(self.cache_path.read_text())
            except json.JSONDecodeError:
                pass
        return {}

    def _save_cache(self, cache: Dict):
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        self.cache_path.write_text(json.dumps(cache))

    def build_or_update(self, progress_cb=None, save_every: int = 10) -> Tuple[int, int]:
        """
        Returns (files_embedded, files_skipped_unchanged).

        progress_cb, if given, is called as progress_cb(current_index, total, relative_path)
        for every file actually embedded (not for cache hits), so callers can show real
        progress instead of a generic spinner.

        Saves the cache to disk every `save_every` embedded files (not just at the end),
        so an interrupted run (Ctrl+C, crash, closed terminal) keeps whatever progress
        it already made instead of losing everything.
        """
        cache = self._load_cache()
        embedded, skipped = 0, 0
        candidates = [
            p for p in sorted(self.root.rglob("*"))
            if p.is_file() and p.suffix in TEXT_EXTENSIONS
            and not any(part in IGNORE_DIRS for part in p.parts)
            and not any(marker in p.name for marker in (".min.", "-lock.", ".lock.", ".generated."))
        ][:MAX_FILES]
        total = len(candidates)

        try:
            for i, p in enumerate(candidates, start=1):
                rel = str(p.relative_to(self.root))
                try:
                    if p.stat().st_size > MAX_FILE_BYTES:
                        skipped += 1
                        continue
                except OSError:
                    continue
                fp = _fingerprint(p)
                if cache.get(rel, {}).get("fingerprint") == fp:
                    skipped += 1
                    continue
                try:
                    text = p.read_text(errors="ignore")[:MAX_FILE_CHARS]
                    vec = self.llm.embed(text, model=self.embed_model)
                except OllamaError:
                    continue  # embedding model not pulled; caller surfaces this via search()
                cache[rel] = {"fingerprint": fp, "vector": vec}
                embedded += 1
                if progress_cb:
                    progress_cb(i, total, rel)
                if embedded % save_every == 0:
                    self._save_cache(cache)
        finally:
            # drop entries for files that no longer exist, then always persist
            # whatever we have — even on KeyboardInterrupt / exception.
            existing = {str(p.relative_to(self.root)) for p in candidates}
            for rel in list(cache.keys()):
                if rel not in existing:
                    del cache[rel]
            self._save_cache(cache)

        return embedded, skipped

    def search(self, query: str, top_k: int = 8) -> List[Dict]:
        cache = self._load_cache()
        if not cache:
            return []
        query_vec = self.llm.embed(query, model=self.embed_model)
        scored = [
            {"file": rel, "score": round(_cosine(query_vec, entry["vector"]), 4)}
            for rel, entry in cache.items()
        ]
        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored[:top_k]
