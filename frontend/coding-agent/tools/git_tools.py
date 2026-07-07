"""
Layer 11 — Git Integration.
"""
import shutil
from tools.terminal import Terminal


class GitTools:
    def __init__(self, cwd: str):
        self.term = Terminal(cwd)

    def is_repo(self) -> bool:
        return self.term.run("git rev-parse --is-inside-work-tree").ok

    def status(self) -> str:
        return self.term.run("git status --porcelain").stdout

    def diff(self, staged: bool = False) -> str:
        cmd = "git diff --cached" if staged else "git diff"
        return self.term.run(cmd).stdout

    def create_branch(self, name: str) -> str:
        res = self.term.run(f"git checkout -b {name}")
        return res.as_text()

    def commit(self, message: str) -> str:
        self.term.run("git add -A")
        res = self.term.run(f'git commit -m "{message}"')
        return res.as_text()

    def push(self, branch: str = "") -> str:
        cmd = f"git push -u origin {branch}" if branch else "git push"
        return self.term.run(cmd).as_text()

    @staticmethod
    def gh_available() -> bool:
        return shutil.which("gh") is not None

    def create_pr(self, title: str, body: str, base: str = "main", draft: bool = False) -> str:
        """
        Opens a PR via the free GitHub CLI (`gh`). Requires the repo to be
        pushed and `gh auth login` already run once by the user — the agent
        never handles credentials itself.
        """
        if not self.gh_available():
            return "GitHub CLI (`gh`) not found. Install it from https://cli.github.com then run `gh auth login` once."
        flag = "--draft" if draft else ""
        body_escaped = body.replace('"', '\\"')
        title_escaped = title.replace('"', '\\"')
        cmd = f'gh pr create --base {base} --title "{title_escaped}" --body "{body_escaped}" {flag}'.strip()
        return self.term.run(cmd).as_text()
