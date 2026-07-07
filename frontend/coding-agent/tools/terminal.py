"""
Layer 5 — Terminal Runner.

Executes shell commands and captures stdout/stderr/exit code so the
agent can react to build/test failures.
"""
import subprocess
from dataclasses import dataclass


@dataclass
class CommandResult:
    command: str
    stdout: str
    stderr: str
    exit_code: int

    @property
    def ok(self) -> bool:
        return self.exit_code == 0

    def as_text(self, max_len: int = 4000) -> str:
        out = f"$ {self.command}\n[exit {self.exit_code}]\n"
        if self.stdout:
            out += f"stdout:\n{self.stdout[-max_len:]}\n"
        if self.stderr:
            out += f"stderr:\n{self.stderr[-max_len:]}\n"
        return out


class Terminal:
    def __init__(self, cwd: str, timeout: int = 300):
        self.cwd = cwd
        self.timeout = timeout

    def run(self, command: str) -> CommandResult:
        try:
            proc = subprocess.run(
                command,
                shell=True,
                cwd=self.cwd,
                capture_output=True,
                text=True,
                timeout=self.timeout,
            )
            return CommandResult(command, proc.stdout, proc.stderr, proc.returncode)
        except subprocess.TimeoutExpired:
            return CommandResult(command, "", f"Command timed out after {self.timeout}s", -1)
