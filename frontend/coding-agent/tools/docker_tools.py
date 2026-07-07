"""
Docker tools — build, run, exec into, view logs, stop containers.
Mirrors the same thin-wrapper-over-terminal pattern as git_tools.py.
Requires the `docker` CLI to be installed and on PATH; every method
returns plain text so results feed straight back into the agent loop.
"""
import shutil
from tools.terminal import Terminal


class DockerTools:
    def __init__(self, cwd: str):
        self.term = Terminal(cwd, timeout=600)  # builds can be slow

    @staticmethod
    def is_available() -> bool:
        return shutil.which("docker") is not None

    def build(self, tag: str, dockerfile: str = "Dockerfile", context: str = ".") -> str:
        return self.term.run(f"docker build -t {tag} -f {dockerfile} {context}").as_text()

    def run(self, image: str, args: str = "", detach: bool = True) -> str:
        flag = "-d" if detach else ""
        return self.term.run(f"docker run {flag} {args} {image}".strip()).as_text()

    def exec(self, container: str, command: str) -> str:
        return self.term.run(f"docker exec {container} {command}").as_text()

    def logs(self, container: str, tail: int = 200) -> str:
        return self.term.run(f"docker logs --tail {tail} {container}").as_text()

    def stop(self, container: str) -> str:
        return self.term.run(f"docker stop {container}").as_text()

    def ps(self) -> str:
        return self.term.run("docker ps -a").as_text()

    def compose_up(self, detach: bool = True) -> str:
        flag = "-d" if detach else ""
        return self.term.run(f"docker compose up {flag}".strip()).as_text()

    def compose_down(self) -> str:
        return self.term.run("docker compose down").as_text()
