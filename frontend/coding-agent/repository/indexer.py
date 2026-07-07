"""
Layer 7 — Repository Understanding.

Builds a lightweight index of the project so the agent doesn't have
to dump every file into the prompt. Detects the stack (language,
framework, package manager, test runner) and caches a file tree.
"""
import json
from pathlib import Path
from typing import Dict, List

IGNORE_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", ".agent", "dist", "build"}

STACK_SIGNATURES = [
    ("package.json", "Node.js"),
    ("requirements.txt", "Python (pip)"),
    ("pyproject.toml", "Python (pyproject)"),
    ("Cargo.toml", "Rust"),
    ("go.mod", "Go"),
    ("Gemfile", "Ruby"),
    ("composer.json", "PHP"),
    ("pom.xml", "Java (Maven)"),
    ("build.gradle", "Java/Kotlin (Gradle)"),
]

TEST_RUNNER_HINTS = {
    "vitest": "npx vitest run",
    "jest": "npx jest",
    "pytest": "pytest",
    "cargo": "cargo test",
    "go.mod": "go test ./...",
}


class RepoIndexer:
    def __init__(self, root: str):
        self.root = Path(root).resolve()
        self.index_path = self.root / ".agent" / "index.json"

    def build_file_tree(self, max_files: int = 500) -> List[str]:
        files = []
        for p in sorted(self.root.rglob("*")):
            if any(part in IGNORE_DIRS for part in p.parts):
                continue
            if p.is_file():
                files.append(str(p.relative_to(self.root)))
            if len(files) >= max_files:
                break
        return files

    def _detect_stack_at(self, path: Path) -> Dict:
        """Runs the same manifest-file detection logic against any directory."""
        detected = []
        package_manager = None
        test_command = None

        for filename, label in STACK_SIGNATURES:
            if (path / filename).exists():
                detected.append(label)

        if (path / "package.json").exists():
            try:
                pkg = json.loads((path / "package.json").read_text())
            except json.JSONDecodeError:
                pkg = {}
            deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
            if (path / "pnpm-lock.yaml").exists():
                package_manager = "pnpm"
            elif (path / "yarn.lock").exists():
                package_manager = "yarn"
            else:
                package_manager = "npm"
            if "vitest" in deps:
                test_command = f"{package_manager} run test" if "test" in pkg.get("scripts", {}) else "npx vitest run"
            elif "jest" in deps:
                test_command = f"{package_manager} test"
            elif "test" in pkg.get("scripts", {}):
                test_command = f"{package_manager} test"

        if (path / "requirements.txt").exists() or (path / "pyproject.toml").exists():
            package_manager = package_manager or "pip"
            if list(path.rglob("test_*.py")) or list(path.rglob("*_test.py")):
                test_command = test_command or "pytest"

        if (path / "Cargo.toml").exists():
            package_manager = "cargo"
            test_command = test_command or "cargo test"

        if (path / "go.mod").exists():
            package_manager = "go"
            test_command = test_command or "go test ./..."

        return {
            "stack": detected or ["Unknown"],
            "package_manager": package_manager,
            "test_command": test_command,
        }

    def detect_stack(self) -> Dict:
        """
        Detects the stack at the root, PLUS one level of subdirectories —
        so a monorepo like frontend/ + backend/ gets each detected separately
        instead of reporting "Unknown" just because neither manifest sits at
        the very top.
        """
        root_info = self._detect_stack_at(self.root)

        subprojects = {}
        try:
            children = [c for c in self.root.iterdir() if c.is_dir() and c.name not in IGNORE_DIRS and not c.name.startswith(".")]
        except OSError:
            children = []

        for child in sorted(children):
            sub_info = self._detect_stack_at(child)
            if sub_info["stack"] != ["Unknown"]:
                subprojects[child.name] = sub_info

        # If the root itself has no manifest but subprojects do, summarize
        # from those instead of just saying "Unknown" with no useful info.
        if root_info["stack"] == ["Unknown"] and subprojects:
            parts = [f"{name} ({info['stack'][0]})" for name, info in subprojects.items()]
            root_info["stack"] = ["Monorepo: " + ", ".join(parts)]

        root_info["subprojects"] = subprojects
        return root_info

    def build(self) -> Dict:
        info = {
            "file_tree": self.build_file_tree(),
            **self.detect_stack(),
        }
        self.index_path.parent.mkdir(parents=True, exist_ok=True)
        self.index_path.write_text(json.dumps(info, indent=2))
        return info

    def load(self) -> Dict:
        if self.index_path.exists():
            return json.loads(self.index_path.read_text())
        return self.build()
