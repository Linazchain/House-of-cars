"""
Layer 3 — Task Execution Engine.

Takes the steps produced by the Planner and actually carries them
out using the tool implementations in tools/. This is the only
place that touches the filesystem, terminal, or git — the LLM never
does so directly.
"""
from typing import Callable, Dict, List, Optional
from pathlib import Path

from tools.file_tools import FileTools
from tools.terminal import Terminal
from tools.git_tools import GitTools
from tools.search_tools import SearchTools
from tools.docker_tools import DockerTools
from agent.diff_engine import make_diff
from agent.safety import step_is_dangerous
from agent.llm import OllamaClient, OllamaError
from repository.embeddings import SemanticIndex


class StepResult:
    def __init__(self, step: Dict, ok: bool, message: str, skipped: bool = False):
        self.step = step
        self.ok = ok
        self.message = message
        self.skipped = skipped


class Executor:
    def __init__(
        self,
        root: str,
        test_command: Optional[str],
        confirm: Callable[[str], bool],
        auto_approve: bool = False,
        auto_approve_dangerous: bool = False,
        llm: Optional[OllamaClient] = None,
        backup=None,
    ):
        """
        confirm: a function(prompt_text) -> bool, used to ask the human before
                 risky or destructive actions.
        auto_approve: skips confirmation for ordinary steps (writes, edits, commands). (--yes)
        auto_approve_dangerous: ALSO skips confirmation for flagged destructive steps
                 (deletes, rm -rf, force-push, DROP TABLE, etc). Off by default even
                 with --yes, because those two risk categories are not the same thing.
                 (--yes-dangerous, and only takes effect combined with --yes)
        backup: an optional BackupManager (agent/backup.py) — when given, every
                mutating operation snapshots its target(s) first, so the whole
                run can be reverted with `cagent undo`.
        """
        self.files = FileTools(root)
        self.term = Terminal(root)
        self.git = GitTools(root)
        self.search = SearchTools(root)
        self.docker = DockerTools(root)
        self.semantic = SemanticIndex(root, llm) if llm else None
        self.backup = backup
        self.test_command = test_command
        self.confirm = confirm
        self.auto_approve = auto_approve
        self.auto_approve_dangerous = auto_approve and auto_approve_dangerous

    def _ask(self, prompt: str, dangerous: bool = False) -> bool:
        if dangerous:
            if self.auto_approve_dangerous:
                return True
            return self.confirm(prompt)
        if self.auto_approve:
            return True
        return self.confirm(prompt)

    def execute(self, steps: List[Dict]) -> List[StepResult]:
        results = []
        for step in steps:
            results.append(self._execute_one(step))
        return results

    def _execute_one(self, step: Dict) -> StepResult:
        tool = step.get("tool")
        try:
            if step_is_dangerous(step):
                desc = step.get("command") or step.get("path") or ""
                if not self._ask(f"⚠️  DANGEROUS step [{tool}] {desc} — approve?", dangerous=True):
                    return StepResult(step, ok=False, message="Skipped by user (dangerous).", skipped=True)

            if tool == "list_dir":
                entries = self.files.list_dir(step.get("path", "."))
                text = "\n".join(entries) if entries else "(empty)"
                return StepResult(step, True, text)

            elif tool == "read_files":
                results = self.files.read_many(step["paths"])
                text = "\n\n".join(f"--- {path} ---\n{content[:2000]}" for path, content in results.items())
                return StepResult(step, True, text)

            elif tool == "diff_paths":
                # Read-only cross-file/cross-directory comparison — no approval needed.
                diff = self.files.diff_tree(step["src"], step["dst"])
                return StepResult(step, True, diff)

            elif tool == "sync_directory":
                preview = self.files.diff_tree(step["src"], step["dst"])
                if not self._ask(f"Apply ALL changes from {step['src']} to {step['dst']}? Combined diff:\n{preview}"):
                    return StepResult(step, False, "Skipped by user.", skipped=True)
                if self.backup:
                    if self.files.exists(step["dst"]) and not self.files.is_file(step["dst"]):
                        # dst is an existing directory: snapshot each file that will actually change
                        changed_files = [line[4:].split(" ===")[0] for line in preview.splitlines() if line.startswith("=== ")]
                        self.backup.snapshot_tree(step["dst"], changed_files)
                    else:
                        # dst is a single existing file, OR doesn't exist yet (new file/dir being created)
                        self.backup.snapshot(step["dst"])
                msg = self.files.sync_tree(step["src"], step["dst"])
                return StepResult(step, True, f"{msg}\n{preview}")

            elif tool == "read_file":
                if not self.files.exists(step["path"]):
                    parent = str(Path(step["path"]).parent)
                    return StepResult(
                        step, False,
                        f"'{step['path']}' does not exist. Use list_dir on '{parent}' to see what's "
                        f"actually there instead of guessing the path again."
                    )
                content = self.files.read(step["path"])
                preview = content[:2000]
                return StepResult(step, True, f"--- {step['path']} ---\n{preview}")

            elif tool == "write_file":
                old = self.files.read(step["path"]) if self.files.exists(step["path"]) else ""
                diff = make_diff(old, step["content"], step["path"])
                if diff.strip() and not self._ask(f"Apply write to {step['path']}? Diff:\n{diff}"):
                    return StepResult(step, False, "Skipped by user.", skipped=True)
                if self.backup:
                    self.backup.snapshot(step["path"])
                msg = self.files.write(step["path"], step["content"])
                return StepResult(step, True, msg)

            elif tool == "replace_lines":
                if self.backup:
                    self.backup.snapshot(step["path"])
                old = self.files.read(step["path"]) if self.files.exists(step["path"]) else ""
                msg = self.files.replace_lines(step["path"], int(step["start"]), int(step["end"]), step["content"])
                new = self.files.read(step["path"])
                diff = make_diff(old, new, step["path"])
                return StepResult(step, True, f"{msg}\n{diff}")

            elif tool == "append_file":
                old = self.files.read(step["path"]) if self.files.exists(step["path"]) else ""
                preview_diff = make_diff(old, old + step["content"], step["path"])
                if not self._ask(f"Apply append to {step['path']}? Diff:\n{preview_diff}"):
                    return StepResult(step, False, "Skipped by user.", skipped=True)
                if self.backup:
                    self.backup.snapshot(step["path"])
                msg = self.files.append(step["path"], step["content"])
                return StepResult(step, True, f"{msg}\n{preview_diff}")

            elif tool == "delete_file":
                if self.backup:
                    self.backup.snapshot(step["path"])
                msg = self.files.delete(step["path"])
                return StepResult(step, True, msg)

            elif tool == "move_file":
                if self.backup:
                    self.backup.snapshot(step["src"])
                    self.backup.snapshot(step["dst"])
                msg = self.files.move(step["src"], step["dst"])
                return StepResult(step, True, msg)

            elif tool == "run_command":
                res = self.term.run(step["command"])
                return StepResult(step, res.ok, res.as_text())

            elif tool == "search_code":
                hits = self.search.grep(step["pattern"])
                text = "\n".join(f"{h['file']}:{h['line']}: {h['text']}" for h in hits) or "No matches."
                return StepResult(step, True, text)

            elif tool == "semantic_search":
                if not self.semantic:
                    return StepResult(step, False, "Semantic search unavailable (no LLM client wired in).")
                try:
                    hits = self.semantic.search(step["query"], step.get("top_k", 8))
                except OllamaError as e:
                    return StepResult(step, False, f"{e}\nRun: ollama pull nomic-embed-text")
                if not hits:
                    return StepResult(step, False, "No embeddings index yet. Run `cagent init --embed` first.")
                text = "\n".join(f"{h['file']} (score {h['score']})" for h in hits)
                return StepResult(step, True, text)

            elif tool == "run_tests":
                if not self.test_command:
                    return StepResult(step, False, "No test command configured for this project.")
                res = self.term.run(self.test_command)
                return StepResult(step, res.ok, res.as_text())

            elif tool == "git_branch":
                return StepResult(step, True, self.git.create_branch(step["name"]))

            elif tool == "git_commit":
                return StepResult(step, True, self.git.commit(step["message"]))

            elif tool == "create_pr":
                out = self.git.create_pr(
                    step["title"], step["body"], step.get("base", "main"), step.get("draft", False)
                )
                return StepResult(step, True, out)

            elif tool == "docker_build":
                if not self.docker.is_available():
                    return StepResult(step, False, "Docker CLI not found on this machine.")
                out = self.docker.build(step["tag"], step.get("dockerfile", "Dockerfile"), step.get("context", "."))
                return StepResult(step, "error" not in out.lower(), out)

            elif tool == "docker_run":
                if not self.docker.is_available():
                    return StepResult(step, False, "Docker CLI not found on this machine.")
                out = self.docker.run(step["image"], step.get("args", ""), step.get("detach", True))
                return StepResult(step, True, out)

            elif tool == "docker_exec":
                out = self.docker.exec(step["container"], step["command"])
                return StepResult(step, True, out)

            elif tool == "docker_logs":
                out = self.docker.logs(step["container"], step.get("tail", 200))
                return StepResult(step, True, out)

            elif tool == "docker_stop":
                out = self.docker.stop(step["container"])
                return StepResult(step, True, out)

            elif tool == "docker_ps":
                out = self.docker.ps()
                return StepResult(step, True, out)

            elif tool == "docker_compose_up":
                out = self.docker.compose_up(step.get("detach", True))
                return StepResult(step, True, out)

            elif tool == "docker_compose_down":
                out = self.docker.compose_down()
                return StepResult(step, True, out)

            elif tool == "message":
                return StepResult(step, True, step.get("text", ""))

            else:
                return StepResult(step, False, f"Unknown tool: {tool}")

        except Exception as e:
            return StepResult(step, False, f"Error executing {tool}: {e}")
