"""
Layer 8 — Safety Layer.

Flags destructive operations so the CLI can force an explicit
confirmation before they run, no matter what the LLM decided.
"""
import re

DANGEROUS_COMMAND_PATTERNS = [
    r"\brm\s+-rf\b",
    r"\bgit\s+reset\s+--hard\b",
    r"\bgit\s+push\s+.*--force\b",
    r"\bgit\s+clean\s+-fd\b",
    r"\bdrop\s+table\b",
    r"\bdrop\s+database\b",
    r"\btruncate\s+table\b",
    r"\bdocker\s+system\s+prune\b",
    r"\bdocker\s+volume\s+rm\b",
    r"\bmkfs\b",
    r"\b:>\s*/dev/sd",
    r"\bchmod\s+-R\s+777\b",
    r"\bcurl\b.*\|\s*sh\b",
    r"\bformat\s+[a-zA-Z]:\b",
]

DANGEROUS_TOOLS = {"delete_file", "run_command"}


def command_is_dangerous(command: str) -> bool:
    return any(re.search(p, command, re.IGNORECASE) for p in DANGEROUS_COMMAND_PATTERNS)


def step_is_dangerous(step: dict) -> bool:
    tool = step.get("tool", "")
    if tool == "delete_file":
        return True
    if tool == "run_command":
        return command_is_dangerous(step.get("command", ""))
    if tool in ("docker_stop", "docker_compose_down"):
        return True
    return False
