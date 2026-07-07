"""
Layer 12 — Model Context Manager.

Assembles only what's needed for a given goal instead of dumping the
whole repository into the prompt: stack info, a trimmed file tree,
known facts, and recent history.
"""
from typing import Dict
from repository.indexer import RepoIndexer
from agent.memory import Memory


def build_context(root: str, indexer: RepoIndexer, memory: Memory, max_files_shown: int = 150) -> str:
    info = indexer.load()
    files = info.get("file_tree", [])[:max_files_shown]
    truncated_note = " (truncated)" if len(info.get("file_tree", [])) > max_files_shown else ""

    parts = [
        f"Detected stack: {', '.join(info.get('stack', ['Unknown']))}",
        f"Package manager: {info.get('package_manager') or 'unknown'}",
        f"Test command: {info.get('test_command') or 'none detected'}",
    ]

    subprojects = info.get("subprojects") or {}
    if subprojects:
        parts.append("\nThis is a monorepo with multiple subprojects — use the correct one's path prefix "
                      "(e.g. 'backend/.env', not '.env') for anything specific to one of them:")
        for name, sub in subprojects.items():
            parts.append(
                f"  - {name}/: {', '.join(sub.get('stack', ['Unknown']))} "
                f"(package manager: {sub.get('package_manager') or 'unknown'}, "
                f"test command: {sub.get('test_command') or 'none detected'})"
            )

    parts += [
        f"\nKnown facts:\n{memory.facts_summary()}",
        f"\nFile tree{truncated_note}:\n" + "\n".join(files),
    ]

    history = memory.recent_history(3)
    if history:
        hist_lines = [f"- {h['goal']}: {h['summary']}" for h in history]
        parts.append("\nRecent agent history:\n" + "\n".join(hist_lines))

    return "\n".join(parts)
