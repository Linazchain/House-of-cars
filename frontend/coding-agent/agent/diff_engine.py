"""
Layer 9 — Diff Engine.

Shows a unified diff of what a write/edit step *would* do before it
happens, so review is possible instead of blind file rewrites.
"""
import difflib


def make_diff(old_content: str, new_content: str, path: str) -> str:
    old_lines = old_content.splitlines(keepends=True)
    new_lines = new_content.splitlines(keepends=True)
    diff = difflib.unified_diff(old_lines, new_lines, fromfile=f"a/{path}", tofile=f"b/{path}")
    return "".join(diff)
