"""
Layer 1 — Conversation Engine + command-line entrypoint.

This is what the user actually types `cagent` to reach.
"""
import argparse
import os
import sys
from pathlib import Path

import yaml
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.syntax import Syntax

from agent.config import load_config, GLOBAL_CONFIG
from agent.llm import OllamaClient, OllamaError, LLMError
from agent.cloud_llm import CloudClient, CloudError, PROVIDERS
from agent.memory import Memory
from agent.planner import build_planning_messages, parse_plan
from agent.executor import Executor
from agent.context import build_context
from agent.backup import BackupManager, apply_undo, latest_run_id, list_runs
from repository.indexer import RepoIndexer
from repository.embeddings import SemanticIndex
from tools.docker_tools import DockerTools
from tools.git_tools import GitTools

console = Console()


def get_chat_client(cfg: dict):
    """Returns whichever client should handle planning: local Ollama or a cloud provider."""
    provider = cfg.get("provider", "ollama")
    if provider == "ollama":
        return OllamaClient(host=cfg["ollama_host"], model=cfg["model"])
    return CloudClient(provider=provider, model=cfg.get("cloud_model"))


def confirm(prompt: str) -> bool:
    console.print(Panel(prompt, border_style="yellow", title="Approval needed"))
    answer = console.input("[bold yellow]Proceed? [Y/n]: [/bold yellow]").strip().lower()
    return answer in ("", "y", "yes")


def print_step_result(step, result):
    tool = step.get("tool", "?")
    icon = "✅" if result.ok else ("⏭️ " if result.skipped else "❌")
    console.print(f"{icon} [bold]{tool}[/bold] {step.get('path') or step.get('command') or step.get('name') or ''}")
    if result.message:
        text = result.message.strip()
        # Diffs are exactly what you need to trust a change — don't truncate them
        # as aggressively as generic command output (grep dumps, logs, etc).
        is_diff_tool = tool in ("write_file", "replace_lines", "append_file")
        limit = 8000 if is_diff_tool else 1200
        if len(text) > limit:
            text = text[:limit] + f"\n... (truncated, {len(result.message)} chars total — re-run the underlying command directly in your terminal to see it all)"
        console.print(Syntax(text, "diff" if is_diff_tool else "text", word_wrap=True))


def run_goal(root: str, goal: str, cfg: dict, auto_approve: bool, auto_approve_dangerous: bool = False):
    llm = get_chat_client(cfg)
    if not llm.is_available():
        provider = cfg.get("provider", "ollama")
        if provider == "ollama":
            console.print(f"[bold red]Cannot reach Ollama at {cfg['ollama_host']}.[/bold red]")
            console.print("Start it with: [bold]ollama serve[/bold]  (and make sure the model is pulled)")
        else:
            console.print(f"[bold red]No API key found for provider '{provider}'.[/bold red] "
                          f"Set the matching environment variable (see `cagent config`).")
        sys.exit(1)

    memory = Memory(root)
    indexer = RepoIndexer(root)
    indexer.build()  # refresh index each run; cheap for most repos
    context = build_context(root, indexer, memory)

    # Semantic search embeddings always stay local/free regardless of which
    # provider is planning — no reason to pay for or route those through a cloud API.
    embed_llm = OllamaClient(host=cfg["ollama_host"])

    backup = BackupManager(root)

    executor = Executor(
        root, indexer.load().get("test_command"), confirm,
        auto_approve=auto_approve, auto_approve_dangerous=auto_approve_dangerous,
        llm=embed_llm, backup=backup,
    )

    console.print(Panel(
        f"[bold]{goal}[/bold]\n"
        f"[dim]Planning: {cfg.get('provider', 'ollama')} (cloud)  |  Embeddings: local Ollama[/dim]"
        if cfg.get("provider", "ollama") != "ollama" else
        f"[bold]{goal}[/bold]\n[dim]Planning: local Ollama  |  Embeddings: local Ollama[/dim]",
        title="Goal", border_style="cyan",
    ))

    prior_results = ""
    all_results = []
    for round_num in range(cfg.get("max_plan_iterations", 4)):
        with console.status("[cyan]Planning...[/cyan]"):
            messages = build_planning_messages(goal, context, prior_results)
            try:
                raw = llm.chat(messages, json_mode=True, temperature=cfg.get("temperature", 0.2))
                plan = parse_plan(raw)
            except (LLMError, ValueError) as e:
                console.print(f"[bold red]Planning failed:[/bold red] {e}")
                return

        steps = plan.get("steps", [])
        if not steps:
            break

        console.print(f"[dim]Round {round_num + 1}: executing {len(steps)} step(s)[/dim]")
        results = executor.execute(steps)
        for step, result in zip(steps, results):
            print_step_result(step, result)
            all_results.append(result)

        # If nothing was a read_file/search step, we're likely done in one round.
        needs_followup = any(s.get("tool") in ("read_file", "read_files", "search_code", "semantic_search", "list_dir", "diff_paths") for s in steps)
        prior_results = "\n\n".join(r.message[:1500] for r in results)
        if not needs_followup:
            break

    # Fix loop: if the plan ran tests and they failed, try to self-correct.
    failing = [r for r in all_results if r.step.get("tool") == "run_tests" and not r.ok]
    attempts = 0
    while failing and attempts < cfg.get("max_fix_iterations", 3):
        attempts += 1
        console.print(f"[yellow]Tests failing — attempting fix {attempts}/{cfg.get('max_fix_iterations', 3)}...[/yellow]")
        fix_goal = f"The previous attempt at '{goal}' left tests failing. Fix the code so tests pass."
        messages = build_planning_messages(fix_goal, context, failing[-1].message[:2000])
        try:
            raw = llm.chat(messages, json_mode=True, temperature=cfg.get("temperature", 0.2))
            plan = parse_plan(raw)
        except (LLMError, ValueError) as e:
            console.print(f"[bold red]Fix planning failed:[/bold red] {e}")
            break
        steps = plan.get("steps", [])
        if not steps:
            break
        results = executor.execute(steps)
        for step, result in zip(steps, results):
            print_step_result(step, result)
        failing = [r for r in results if r.step.get("tool") == "run_tests" and not r.ok]

    tests_were_run = any(r.step.get("tool") == "run_tests" for r in all_results)

    if not tests_were_run:
        test_status = " No tests were run."
    elif failing:
        test_status = " Tests still failing."
    else:
        test_status = " Tests passing."

    summary = f"Executed {len(all_results)} step(s).{test_status}"
    memory.log_event(goal, summary)

    run_id = backup.finalize(goal)
    if run_id:
        console.print(f"[dim]Backed up pre-change state — run `cagent undo` to revert this run if needed.[/dim]")

    console.print(Panel(summary, title="Done", border_style="red" if failing else "green"))


def cmd_init(args):
    root = str(Path(args.path).resolve())
    Path(root, ".agent").mkdir(parents=True, exist_ok=True)
    indexer = RepoIndexer(root)
    info = indexer.build()
    memory = Memory(root)
    for k in ("stack", "package_manager", "test_command", "subprojects"):
        memory.set_fact(k, info.get(k))
    subproject_lines = ""
    if info.get("subprojects"):
        subproject_lines = "\n\nSubprojects detected:\n" + "\n".join(
            f"  {name}/: {', '.join(sub['stack'])} "
            f"(pkg mgr: {sub.get('package_manager') or 'unknown'}, test: {sub.get('test_command') or 'none'})"
            for name, sub in info["subprojects"].items()
        )

    console.print(Panel(
        f"Stack: {', '.join(info['stack'])}\n"
        f"Package manager: {info['package_manager']}\n"
        f"Test command: {info['test_command']}\n"
        f"Indexed {len(info['file_tree'])} files."
        f"{subproject_lines}",
        title=f"Initialized {root}", border_style="green",
    ))

    if args.embed:
        cfg = load_config(root)
        llm = OllamaClient(host=cfg["ollama_host"])
        if not llm.is_available():
            console.print("[bold red]Cannot reach Ollama — skipping embeddings.[/bold red]")
            return
        console.print("[cyan]Building semantic search index (requires `ollama pull nomic-embed-text`)...[/cyan]")
        semantic = SemanticIndex(root, llm)

        def on_progress(i, total, rel):
            console.print(f"[dim]  ({i}/{total}) {rel}[/dim]")

        try:
            embedded, skipped = semantic.build_or_update(progress_cb=on_progress)
        except OllamaError as e:
            console.print(f"[bold red]{e}[/bold red]\nRun: ollama pull nomic-embed-text")
            return
        except KeyboardInterrupt:
            console.print("\n[yellow]Interrupted — progress made so far has been saved. "
                          "Run `cagent init --embed` again to pick up where you left off.[/yellow]")
            return
        console.print(f"[green]Embedded {embedded} file(s), {skipped} unchanged/skipped.[/green]")


def cmd_run(args):
    root = str(Path(args.path).resolve())
    cfg = load_config(root)
    run_goal(root, args.goal, cfg, auto_approve=args.yes, auto_approve_dangerous=args.yes_dangerous)


def cmd_chat(args):
    root = str(Path(args.path).resolve())
    cfg = load_config(root)
    provider = cfg.get("provider", "ollama")
    model_label = cfg["model"] if provider == "ollama" else f"{provider}:{cfg.get('cloud_model') or '(default)'}"
    console.print(Panel(
        "Interactive mode. Type a goal, or 'exit' to quit.\n"
        f"Provider: {provider}  |  Model: {model_label}",
        title="Coding Agent", border_style="cyan",
    ))
    while True:
        try:
            goal = console.input("\n[bold cyan]You:[/bold cyan] ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if goal.lower() in ("exit", "quit", "q"):
            break
        if not goal:
            continue
        run_goal(root, goal, cfg, auto_approve=args.yes, auto_approve_dangerous=args.yes_dangerous)


def cmd_models(args):
    cfg = load_config(str(Path(args.path).resolve()))
    llm = get_chat_client(cfg)
    if not llm.is_available():
        provider = cfg.get("provider", "ollama")
        if provider == "ollama":
            console.print(f"[bold red]Cannot reach Ollama at {cfg['ollama_host']}.[/bold red] Is it running?")
        else:
            console.print(f"[bold red]No API key set for '{provider}'.[/bold red] See `cagent config`.")
        sys.exit(1)
    try:
        models = llm.list_models()
    except (LLMError,) as e:
        console.print(f"[bold red]{e}[/bold red]")
        sys.exit(1)
    if not models:
        console.print("No models found." + (" Try: ollama pull qwen2.5-coder:7b" if cfg.get("provider", "ollama") == "ollama" else ""))
    for m in models:
        console.print(f"- {m}")


def cmd_provider(args):
    root = str(Path(args.path).resolve())
    project_config = Path(root) / ".agent" / "config.yaml"
    project_config.parent.mkdir(parents=True, exist_ok=True)
    existing = {}
    if project_config.exists():
        existing = yaml.safe_load(project_config.read_text()) or {}

    if args.name == "ollama":
        existing["provider"] = "ollama"
        existing.pop("cloud_model", None)
    else:
        if args.name not in PROVIDERS:
            console.print(f"[bold red]Unknown provider '{args.name}'.[/bold red] Choose: ollama, {', '.join(PROVIDERS)}")
            sys.exit(1)
        existing["provider"] = args.name
        if args.model:
            existing["cloud_model"] = args.model
        env_var = PROVIDERS[args.name]["api_key_env"]
        if not os.environ.get(env_var):
            console.print(f"[yellow]Note: {env_var} isn't set in this shell yet.[/yellow]\n"
                          f"Run: export {env_var}=your-key-here\n"
                          f"(get one at {PROVIDERS[args.name]['signup_url']})")

    project_config.write_text(yaml.safe_dump(existing, sort_keys=False))
    console.print(f"[green]Provider for {root} set to '{args.name}'[/green] "
                  f"(saved to {project_config})")


def cmd_undo(args):
    root = str(Path(args.path).resolve())
    run_id = args.run_id or latest_run_id(root)
    if not run_id:
        console.print("No backups found for this project — nothing to undo.")
        return

    from agent.backup import load_manifest
    manifest = load_manifest(root, run_id)
    if not manifest:
        console.print(f"[bold red]No backup found for run {run_id}.[/bold red]")
        if not args.run_id:
            console.print("Run `cagent history` to see available runs.")
        return

    console.print(Panel(
        f"Goal: {manifest.get('goal', '(unknown)')}\n\n" +
        "\n".join(f"  {f['action']}: {f['path']}" for f in manifest["files"]),
        title=f"This will revert run {run_id}", border_style="yellow",
    ))
    if not confirm("Proceed with undo?"):
        console.print("Cancelled.")
        return

    messages = apply_undo(root, run_id)
    for m in messages:
        console.print(f"  {m}")
    console.print(Panel(f"Reverted {len(messages)} file(s).", title="Undo complete", border_style="green"))


def cmd_history(args):
    root = str(Path(args.path).resolve())
    runs = list_runs(root, limit=args.limit)
    if not runs:
        console.print("No backup history yet — run a goal first.")
        return
    for r in runs:
        console.print(f"[bold]{r['run_id']}[/bold]  ({r['file_count']} file(s))  {r['goal']}")
    console.print(f"\nRun `cagent undo --run <run_id>` to revert a specific one, or `cagent undo` for the most recent.")


def cmd_doctor(args):
    root = str(Path(args.path).resolve())
    cfg = load_config(root)
    provider = cfg.get("provider", "ollama")
    checks = []

    # Planning provider
    llm = get_chat_client(cfg)
    if llm.is_available():
        checks.append(("✅", f"Planning provider '{provider}' is configured"))
    else:
        if provider == "ollama":
            checks.append(("❌", f"Ollama unreachable at {cfg['ollama_host']} — run `ollama serve`"))
        else:
            env_var = PROVIDERS.get(provider, {}).get("api_key_env", "?")
            checks.append(("❌", f"No API key set for '{provider}' — export {env_var}=..."))

    # Embeddings (always Ollama)
    embed_llm = OllamaClient(host=cfg["ollama_host"])
    if embed_llm.is_available():
        models = embed_llm.list_models()
        if any("embed" in m.lower() for m in models):
            checks.append(("✅", "Ollama reachable with an embedding model pulled"))
        else:
            checks.append(("⚠️ ", "Ollama reachable but no embedding model pulled — run `ollama pull nomic-embed-text` for semantic search"))
    else:
        checks.append(("⚠️ ", f"Ollama unreachable at {cfg['ollama_host']} — semantic search (`cagent init --embed`) won't work, everything else is unaffected"))

    # Repo state
    indexer = RepoIndexer(root)
    if (Path(root) / ".agent" / "index.json").exists():
        checks.append(("✅", "Project has been indexed (`cagent init` was run)"))
    else:
        checks.append(("⚠️ ", "Project not indexed yet — run `cagent init`"))

    # Companion CLIs
    checks.append(("✅" if DockerTools.is_available() else "⚠️ ",
                    "Docker CLI found" if DockerTools.is_available() else "Docker CLI not found (docker_* tools won't work)"))
    checks.append(("✅" if GitTools.gh_available() else "⚠️ ",
                    "GitHub CLI (gh) found" if GitTools.gh_available() else "GitHub CLI not found (create_pr won't work)"))

    # Git repo itself
    git = GitTools(root)
    checks.append(("✅" if git.is_repo() else "⚠️ ",
                    "Inside a git repository" if git.is_repo() else "Not a git repository — git_commit/create_pr won't work"))

    for icon, text in checks:
        console.print(f"{icon} {text}")

    failed = sum(1 for icon, _ in checks if icon == "❌")
    if failed:
        console.print(f"\n[bold red]{failed} blocking issue(s) found — fix these before `cagent run` will work.[/bold red]")
    else:
        console.print("\n[bold green]No blocking issues. You're good to go.[/bold green]")


def cmd_config(args):
    console.print(f"Global config: {GLOBAL_CONFIG}")
    console.print(GLOBAL_CONFIG.read_text() if GLOBAL_CONFIG.exists() else "(not created yet — run any command once)")


def main():
    # Shared --path option, valid both before AND after the subcommand
    # (e.g. `cagent --path proj/ run "x"` and `cagent run "x" --path proj/` both work).
    path_parent = argparse.ArgumentParser(add_help=False)
    path_parent.add_argument("--path", default=".", help="Project root (default: current directory)")

    parser = argparse.ArgumentParser(prog="cagent", description="A local, Ollama-powered AI software engineer.", parents=[path_parent])
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Index the current project and detect its stack", parents=[path_parent])
    p_init.add_argument("--embed", action="store_true", help="Also build a semantic search index (needs `ollama pull nomic-embed-text`)")
    p_init.set_defaults(func=cmd_init)

    p_run = sub.add_parser("run", help="Give the agent a one-shot goal", parents=[path_parent])
    p_run.add_argument("goal", help="Natural language goal, e.g. 'add input validation to the signup form'")
    p_run.add_argument("--yes", action="store_true", help="Auto-approve ordinary steps (writes, edits, commands)")
    p_run.add_argument("--yes-dangerous", action="store_true", help="ALSO auto-approve flagged destructive steps (deletes, force-push, etc). Requires --yes. Use with real care.")
    p_run.set_defaults(func=cmd_run)

    p_chat = sub.add_parser("chat", help="Interactive session", parents=[path_parent])
    p_chat.add_argument("--yes", action="store_true", help="Auto-approve ordinary steps")
    p_chat.add_argument("--yes-dangerous", action="store_true", help="ALSO auto-approve flagged destructive steps. Requires --yes.")
    p_chat.set_defaults(func=cmd_chat)

    p_models = sub.add_parser("models", help="List models available in your local Ollama", parents=[path_parent])
    p_models.set_defaults(func=cmd_models)

    p_config = sub.add_parser("config", help="Show the config file location and contents", parents=[path_parent])
    p_config.set_defaults(func=cmd_config)

    p_provider = sub.add_parser("provider", help="Switch between ollama/deepseek/gemini/groq for this project", parents=[path_parent])
    p_provider.add_argument("name", help="ollama, deepseek, gemini, or groq")
    p_provider.add_argument("--model", default=None, help="Override the provider's default model")
    p_provider.set_defaults(func=cmd_provider)

    p_undo = sub.add_parser("undo", help="Revert the changes from a previous cagent run", parents=[path_parent])
    p_undo.add_argument("--run", dest="run_id", default=None, help="Specific run ID to undo (default: the most recent run)")
    p_undo.set_defaults(func=cmd_undo)

    p_history = sub.add_parser("history", help="List recent runs that can be undone", parents=[path_parent])
    p_history.add_argument("--limit", type=int, default=10)
    p_history.set_defaults(func=cmd_history)

    p_doctor = sub.add_parser("doctor", help="Check that everything cagent needs is set up correctly", parents=[path_parent])
    p_doctor.set_defaults(func=cmd_doctor)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
