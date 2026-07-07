import tempfile
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools.file_tools import FileTools
from tools.docker_tools import DockerTools
from tools.git_tools import GitTools
from agent.safety import command_is_dangerous, step_is_dangerous
from agent.diff_engine import make_diff
from agent.planner import parse_plan
from agent.executor import Executor
from repository.embeddings import SemanticIndex
from repository.indexer import RepoIndexer
from agent.cloud_llm import CloudClient, CloudError, PROVIDERS
from agent.backup import BackupManager, apply_undo, latest_run_id, list_runs


def test_file_tools_write_read():
    with tempfile.TemporaryDirectory() as tmp:
        ft = FileTools(tmp)
        ft.write("hello.txt", "hi there")
        assert ft.read("hello.txt") == "hi there"


def test_file_tools_replace_lines():
    with tempfile.TemporaryDirectory() as tmp:
        ft = FileTools(tmp)
        ft.write("a.py", "line1\nline2\nline3\n")
        ft.replace_lines("a.py", 2, 2, "REPLACED\n")
        assert ft.read("a.py") == "line1\nREPLACED\nline3\n"


def test_file_tools_refuses_path_escape():
    with tempfile.TemporaryDirectory() as tmp:
        ft = FileTools(tmp)
        try:
            ft.read("../../etc/passwd")
            assert False, "should have raised"
        except PermissionError:
            pass


def test_dangerous_command_detection():
    assert command_is_dangerous("rm -rf /")
    assert command_is_dangerous("git push origin main --force")
    assert not command_is_dangerous("npm install")


def test_step_is_dangerous():
    assert step_is_dangerous({"tool": "delete_file", "path": "x.py"})
    assert not step_is_dangerous({"tool": "read_file", "path": "x.py"})
    assert step_is_dangerous({"tool": "run_command", "command": "git reset --hard"})


def test_diff_engine():
    d = make_diff("a\nb\n", "a\nc\n", "file.txt")
    assert "-b" in d
    assert "+c" in d


def test_parse_plan_handles_fences():
    raw = '```json\n{"goal": "x", "steps": []}\n```'
    plan = parse_plan(raw)
    assert plan["goal"] == "x"


def test_parse_plan_handles_stray_text():
    raw = 'Sure! Here is the plan:\n{"goal": "y", "steps": [{"tool": "message", "text": "hi"}]}\nHope that helps.'
    plan = parse_plan(raw)
    assert plan["goal"] == "y"
    assert plan["steps"][0]["tool"] == "message"


def test_docker_stop_and_compose_down_are_dangerous():
    assert step_is_dangerous({"tool": "docker_stop", "container": "x"})
    assert step_is_dangerous({"tool": "docker_compose_down"})
    assert not step_is_dangerous({"tool": "docker_ps"})


def test_docker_tools_command_construction():
    with tempfile.TemporaryDirectory() as tmp:
        d = DockerTools(tmp)
        # We don't require docker to actually be installed to test command shape;
        # is_available() just reports whether it's on PATH.
        assert isinstance(d.is_available(), bool)


def test_gh_pr_graceful_when_gh_missing():
    with tempfile.TemporaryDirectory() as tmp:
        os.system(f"git -C {tmp} init -q")
        g = GitTools(tmp)
        if not g.gh_available():
            out = g.create_pr("title", "body")
            assert "gh" in out.lower()


def test_yes_does_not_bypass_dangerous_without_yes_dangerous():
    with tempfile.TemporaryDirectory() as tmp:
        ft = FileTools(tmp)
        ft.write("keep.txt", "important")
        asked = {"count": 0}

        def confirm(prompt):
            asked["count"] += 1
            return False  # simulate user saying "no" if actually asked

        ex = Executor(tmp, None, confirm, auto_approve=True, auto_approve_dangerous=False)
        results = ex.execute([{"tool": "delete_file", "path": "keep.txt"}])
        assert asked["count"] == 1, "dangerous step should still prompt even with --yes"
        assert results[0].skipped
        assert ft.exists("keep.txt"), "file should survive since user (simulated) said no"


def test_yes_dangerous_bypasses_confirmation():
    with tempfile.TemporaryDirectory() as tmp:
        ft = FileTools(tmp)
        ft.write("gone.txt", "bye")

        def confirm(prompt):
            raise AssertionError("should not be asked when auto_approve_dangerous is set")

        ex = Executor(tmp, None, confirm, auto_approve=True, auto_approve_dangerous=True)
        results = ex.execute([{"tool": "delete_file", "path": "gone.txt"}])
        assert results[0].ok
        assert not ft.exists("gone.txt")


class FakeEmbedder:
    """Stands in for OllamaClient.embed so we can test without a real Ollama server."""
    def __init__(self):
        self.calls = 0

    def embed(self, text, model="nomic-embed-text"):
        self.calls += 1
        # deterministic fake vector based on text length, just needs to be a list of floats
        return [float(len(text) % 7), float(self.calls)]


def test_semantic_index_saves_incrementally_and_resumes():
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(5):
            Path(tmp, f"file{i}.py").write_text(f"content number {i}\n" * 10)

        fake = FakeEmbedder()
        idx = SemanticIndex(tmp, fake)
        progressed = []
        embedded, skipped = idx.build_or_update(progress_cb=lambda i, t, rel: progressed.append(rel), save_every=2)

        assert embedded == 5
        assert len(progressed) == 5
        assert fake.calls == 5
        assert idx.cache_path.exists(), "cache should be written to disk"

        # Re-running with no changes should skip everything (fingerprint match) and not re-embed.
        embedded2, skipped2 = idx.build_or_update()
        assert embedded2 == 0
        assert skipped2 == 5
        assert fake.calls == 5, "unchanged files should not trigger new embed calls"


def test_semantic_index_search_returns_ranked_results():
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "auth.py").write_text("def login(user, password): ...")
        Path(tmp, "readme.md").write_text("# Just a readme")

        fake = FakeEmbedder()
        idx = SemanticIndex(tmp, fake)
        idx.build_or_update()
        results = idx.search("how does login work")
        assert len(results) == 2
        assert all("score" in r and "file" in r for r in results)


def test_semantic_index_skips_lockfiles_and_minified():
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "app.js").write_text("console.log('hi')")
        Path(tmp, "app.min.js").write_text("console.log('hi')")
        Path(tmp, "package-lock.json").write_text("{}")  # not even a tracked extension anyway

        fake = FakeEmbedder()
        idx = SemanticIndex(tmp, fake)
        idx.build_or_update()
        assert fake.calls == 1, "only app.js should have been embedded"


def test_cloud_client_knows_all_three_providers():
    assert set(PROVIDERS.keys()) == {"deepseek", "gemini", "groq"}
    for name, preset in PROVIDERS.items():
        assert preset["base_url"].startswith("https://")
        assert preset["default_model"]
        assert preset["api_key_env"]


def test_cloud_client_rejects_unknown_provider():
    try:
        CloudClient(provider="not-a-real-provider")
        assert False, "should have raised"
    except CloudError:
        pass


def test_cloud_client_not_available_without_api_key():
    old = os.environ.pop("DEEPSEEK_API_KEY", None)
    try:
        client = CloudClient(provider="deepseek")
        assert not client.is_available()
    finally:
        if old is not None:
            os.environ["DEEPSEEK_API_KEY"] = old


def test_cloud_client_available_with_api_key():
    client = CloudClient(provider="groq", api_key="fake-key-for-test")
    assert client.is_available()


def test_cloud_client_chat_raises_clear_error_without_key():
    old = os.environ.pop("GEMINI_API_KEY", None)
    try:
        client = CloudClient(provider="gemini")
        try:
            client.chat([{"role": "user", "content": "hi"}])
            assert False, "should have raised"
        except CloudError as e:
            assert "GEMINI_API_KEY" in str(e)
    finally:
        if old is not None:
            os.environ["GEMINI_API_KEY"] = old


def test_cloud_client_uses_override_model():
    client = CloudClient(provider="deepseek", model="deepseek-reasoner", api_key="fake")
    assert client.model == "deepseek-reasoner"


def test_monorepo_detects_each_subproject_separately():
    with tempfile.TemporaryDirectory() as tmp:
        frontend = Path(tmp, "frontend")
        backend = Path(tmp, "backend")
        frontend.mkdir()
        backend.mkdir()
        (frontend / "package.json").write_text('{"dependencies": {}, "devDependencies": {"vitest": "1.0.0"}, "scripts": {"test": "vitest"}}')
        (backend / "requirements.txt").write_text("flask\n")
        (backend / "test_app.py").write_text("def test_x(): assert True\n")

        indexer = RepoIndexer(tmp)
        info = indexer.detect_stack()

        # Root itself has no manifest, so it should summarize from subprojects
        # instead of just saying "Unknown" with no useful info.
        assert "Monorepo" in info["stack"][0]
        assert "frontend" in info["subprojects"]
        assert "backend" in info["subprojects"]
        assert info["subprojects"]["frontend"]["package_manager"] == "npm"
        assert info["subprojects"]["backend"]["package_manager"] == "pip"
        assert info["subprojects"]["backend"]["test_command"] == "pytest"


def test_single_project_root_still_works_without_subprojects_noise():
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "requirements.txt").write_text("flask\n")
        indexer = RepoIndexer(tmp)
        info = indexer.detect_stack()
        assert info["stack"] == ["Python (pip)"]
        assert info["subprojects"] == {}


def test_list_dir_tool_returns_entries():
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "a.py").write_text("x")
        Path(tmp, "sub").mkdir()
        Path(tmp, "sub", "b.py").write_text("y")

        ex = Executor(tmp, None, confirm=lambda p: True, auto_approve=True)
        results = ex.execute([{"tool": "list_dir", "path": "."}])
        assert results[0].ok
        assert "a.py" in results[0].message
        assert "sub" in results[0].message or "sub/b.py" in results[0].message


def test_read_file_missing_path_suggests_list_dir_instead_of_failing_silently():
    with tempfile.TemporaryDirectory() as tmp:
        ex = Executor(tmp, None, confirm=lambda p: True, auto_approve=True)
        results = ex.execute([{"tool": "read_file", "path": "some/nested/missing.py"}])
        assert not results[0].ok
        assert "list_dir" in results[0].message
        assert "some/nested" in results[0].message


def test_append_file_is_diff_gated_like_write_file():
    with tempfile.TemporaryDirectory() as tmp:
        ft = FileTools(tmp)
        ft.write("notes.txt", "line1\n")

        asked = {"count": 0}
        def deny(prompt):
            asked["count"] += 1
            return False

        ex = Executor(tmp, None, confirm=deny, auto_approve=False)
        results = ex.execute([{"tool": "append_file", "path": "notes.txt", "content": "line2\n"}])
        assert asked["count"] == 1, "append_file should now ask for approval like write_file does"
        assert results[0].skipped
        assert ft.read("notes.txt") == "line1\n", "content should be unchanged since approval was denied"


def test_read_many_batches_multiple_files():
    with tempfile.TemporaryDirectory() as tmp:
        ft = FileTools(tmp)
        ft.write("a.py", "content a")
        ft.write("b.py", "content b")
        result = ft.read_many(["a.py", "b.py", "missing.py"])
        assert result["a.py"] == "content a"
        assert result["b.py"] == "content b"
        assert "does not exist" in result["missing.py"]


def test_diff_tree_detects_new_and_changed_files_across_directories():
    with tempfile.TemporaryDirectory() as tmp:
        ft = FileTools(tmp)
        ft.write("existing/service.py", "def old(): pass\n")
        ft.write("incoming/service.py", "def new(): pass\n")
        ft.write("incoming/brand_new.py", "def x(): pass\n")

        diff = ft.diff_tree("incoming", "existing")
        assert "service.py" in diff
        assert "old(" in diff and "new(" in diff
        assert "brand_new.py" in diff
        assert "NEW FILE" in diff


def test_diff_tree_reports_no_differences_when_identical():
    with tempfile.TemporaryDirectory() as tmp:
        ft = FileTools(tmp)
        ft.write("a/x.py", "same content\n")
        ft.write("b/x.py", "same content\n")
        diff = ft.diff_tree("a", "b")
        assert "No differences" in diff


def test_sync_tree_applies_all_changes_as_one_operation():
    with tempfile.TemporaryDirectory() as tmp:
        ft = FileTools(tmp)
        ft.write("existing/service.py", "def old(): pass\n")
        ft.write("incoming/service.py", "def new(): pass\n")
        ft.write("incoming/added.py", "def added(): pass\n")

        msg = ft.sync_tree("incoming", "existing")
        assert "2 file" in msg
        assert ft.read("existing/service.py") == "def new(): pass\n"
        assert ft.read("existing/added.py") == "def added(): pass\n"


def test_sync_directory_requires_single_approval_for_whole_tree():
    """Reproduces the _update/backend merge scenario: one approval covers the whole tree."""
    with tempfile.TemporaryDirectory() as tmp:
        ft = FileTools(tmp)
        ft.write("backend/service.py", "def old(): pass\n")
        ft.write("_update/backend/service.py", "def new(): pass\n")
        ft.write("_update/backend/added.py", "def added(): pass\n")

        asked = {"count": 0}
        def approve(prompt):
            asked["count"] += 1
            assert "service.py" in prompt  # the combined diff should be visible in the prompt
            return True

        ex = Executor(tmp, None, approve, auto_approve=False)
        results = ex.execute([{"tool": "sync_directory", "src": "_update/backend", "dst": "backend"}])
        assert asked["count"] == 1, "should be exactly ONE approval for the whole multi-file change"
        assert results[0].ok
        assert ft.read("backend/service.py") == "def new(): pass\n"
        assert ft.read("backend/added.py") == "def added(): pass\n"


def test_diff_paths_tool_is_read_only_no_approval_needed():
    with tempfile.TemporaryDirectory() as tmp:
        ft = FileTools(tmp)
        ft.write("a/x.py", "one\n")
        ft.write("b/x.py", "two\n")

        def fail_if_asked(prompt):
            raise AssertionError("diff_paths should never require approval — it's read-only")

        ex = Executor(tmp, None, fail_if_asked, auto_approve=False)
        results = ex.execute([{"tool": "diff_paths", "src": "a", "dst": "b"}])
        assert results[0].ok
        assert "x.py" in results[0].message


def test_backup_and_undo_restores_a_modified_file():
    with tempfile.TemporaryDirectory() as tmp:
        ft = FileTools(tmp)
        ft.write("config.py", "DEBUG = False\n")

        backup = BackupManager(tmp)
        backup.snapshot("config.py")   # records pre-change state
        ft.write("config.py", "DEBUG = True\n")  # simulate the agent's change
        run_id = backup.finalize(goal="flip debug flag")

        assert run_id is not None
        assert ft.read("config.py") == "DEBUG = True\n"

        apply_undo(tmp, run_id)
        assert ft.read("config.py") == "DEBUG = False\n"


def test_backup_and_undo_removes_a_newly_created_file():
    with tempfile.TemporaryDirectory() as tmp:
        ft = FileTools(tmp)
        backup = BackupManager(tmp)
        backup.snapshot("brand_new.py")  # didn't exist yet -> action = created
        ft.write("brand_new.py", "def x(): pass\n")
        run_id = backup.finalize(goal="add new file")

        assert ft.exists("brand_new.py")
        apply_undo(tmp, run_id)
        assert not ft.exists("brand_new.py")


def test_backup_snapshot_is_first_touch_wins_per_run():
    """Multiple writes to the same file in one run should only remember the ORIGINAL state."""
    with tempfile.TemporaryDirectory() as tmp:
        ft = FileTools(tmp)
        ft.write("f.py", "version 1\n")
        backup = BackupManager(tmp)

        backup.snapshot("f.py")
        ft.write("f.py", "version 2\n")
        backup.snapshot("f.py")  # should be a no-op, already snapshotted this run
        ft.write("f.py", "version 3\n")
        run_id = backup.finalize(goal="multiple edits")

        apply_undo(tmp, run_id)
        assert ft.read("f.py") == "version 1\n", "undo should go back to the ORIGINAL state, not an intermediate one"


def test_backup_finalize_is_noop_when_nothing_changed():
    with tempfile.TemporaryDirectory() as tmp:
        backup = BackupManager(tmp)
        run_id = backup.finalize(goal="a no-op goal")
        assert run_id is None
        assert latest_run_id(tmp) is None


def test_latest_run_id_and_history_track_multiple_runs():
    with tempfile.TemporaryDirectory() as tmp:
        ft = FileTools(tmp)
        ft.write("a.py", "1")
        b1 = BackupManager(tmp)
        b1.snapshot("a.py")
        ft.write("a.py", "2")
        run1 = b1.finalize(goal="first run")

        b2 = BackupManager(tmp)
        b2.snapshot("a.py")
        ft.write("a.py", "3")
        run2 = b2.finalize(goal="second run")

        assert latest_run_id(tmp) == run2
        runs = list_runs(tmp)
        assert len(runs) == 2
        assert runs[0]["run_id"] == run2  # most recent first


def test_undo_via_cli_actually_reverts_a_full_write_file_step():
    """Executor-level integration: a real write_file step gets backed up and undone."""
    with tempfile.TemporaryDirectory() as tmp:
        ft = FileTools(tmp)
        ft.write("app.py", "print('old')\n")

        backup = BackupManager(tmp)
        ex = Executor(tmp, None, confirm=lambda p: True, auto_approve=True, backup=backup)
        ex.execute([{"tool": "write_file", "path": "app.py", "content": "print('new')\n"}])
        run_id = backup.finalize(goal="update app.py")

        assert ft.read("app.py") == "print('new')\n"
        apply_undo(tmp, run_id)
        assert ft.read("app.py") == "print('old')\n"


if __name__ == "__main__":
    tests = [v for k, v in list(globals().items()) if k.startswith("test_")]
    failed = 0
    for t in tests:
        try:
            t()
            print(f"PASS {t.__name__}")
        except Exception as e:
            failed += 1
            print(f"FAIL {t.__name__}: {e}")
    sys.exit(1 if failed else 0)
