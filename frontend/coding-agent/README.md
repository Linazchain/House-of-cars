# Coding Agent (`cagent`)

A local, free, install-once AI software engineer that lives in your terminal.
Point it at a repo, give it a goal in plain English, and it plans a set of
concrete file/terminal/git actions, shows you diffs before applying them, runs
your tests, and tries to fix failures — all powered by a **free local model
via [Ollama](https://ollama.com)**. No API keys, no per-token cost, no cloud
dependency.

Works the same way on your local machine or inside a GitHub Codespace.

## Install (one time)

```bash
git clone <this-folder-or-repo> coding-agent
cd coding-agent
./install.sh
```

The installer:
1. Installs Ollama if missing (Linux/WSL/Codespaces auto; macOS prints a `brew` command).
2. Starts the Ollama server.
3. Pulls a free local coding model (`qwen2.5-coder:7b` by default — good balance of
   speed and quality; swap for `qwen2.5-coder:14b` if you have 16GB+ RAM, or
   `qwen2.5-coder:1.5b` on a laptop with limited resources).
4. `pip install -e .` so the `cagent` command is on your PATH.

You only need to do this once. After that, `cagent` is available everywhere,
in any project, forever, for free.

## Usage

```bash
cd your-project/
cagent init                              # detects your stack, builds a repo index
cagent init --embed                      # also builds a semantic search index (optional)
cagent run "add input validation to the signup form"
cagent chat                              # interactive, multi-turn session
cagent models                            # see which local models you have
cagent config                            # see/edit your config file
```

Every mutating step (writing files, deleting files, running shell commands)
is shown to you with a diff or command preview and asks `Proceed? (Y/n)`
before running.

**Two separate approval levels, on purpose:**
- `--yes` auto-approves ordinary steps (writes, edits, regular commands).
- `--yes-dangerous` (only takes effect combined with `--yes`) *also* auto-approves
  flagged destructive steps: file deletes, `rm -rf`, force-push, `DROP TABLE`,
  `docker compose down`, etc. These stay gated separately so a blanket "stop
  asking me" doesn't quietly also mean "you can delete things without telling me."

## Architecture

This mirrors the layered design in the original spec, mapped onto real files:

| Layer | File(s) | Responsibility |
|---|---|---|
| 1. Conversation Engine | `agent/cli.py` | Talks to you, runs the `chat`/`run` loop |
| 2. Planner | `agent/planner.py` | Turns your goal into a strict JSON tool-call plan |
| 3. Task Execution Engine | `agent/executor.py` | Dispatches each planned step to the right tool |
| 4. File Manager | `tools/file_tools.py` | read/write/replace_lines/append/delete/move, sandboxed to project root |
| 5. Terminal Runner | `tools/terminal.py` | Runs shell commands, captures stdout/stderr/exit code |
| 6. Memory | `agent/memory.py` | Persists project facts + rolling history in `.agent/memory.json` |
| 7. Repository Understanding | `repository/indexer.py` | Builds a file tree + detects stack/package manager/test command |
| 8. Safety Layer | `agent/safety.py` | Flags destructive commands/deletes for mandatory confirmation |
| 9. Diff Engine | `agent/diff_engine.py` | Unified diff preview before any write is applied |
| 10. Testing Loop | `agent/cli.py` (`run_goal`) | Runs tests, feeds failures back to the planner, retries |
| 11. Git Integration | `tools/git_tools.py` | branch / commit / push / PR creation via `gh` |
| 12. Model Context Manager | `agent/context.py` | Assembles only relevant context (stack, trimmed tree, facts) per call |
| 13. Docker Tools | `tools/docker_tools.py` | build / run / exec / logs / compose up-down, via the `docker` CLI |
| 14. Semantic Search | `repository/embeddings.py` | Free local embeddings (`nomic-embed-text`) for "find where X happens" queries, cached per-file by mtime |
| 15. PR Generation | `tools/git_tools.py::create_pr` | Wraps the free GitHub CLI (`gh pr create`) — agent never handles credentials |

The LLM **never touches your disk or shell directly** — it only ever emits a
JSON plan. All actual I/O happens in `tools/`, and every destructive action
routes through the safety + diff layers first.

## Configuration

Global config (created on first run): `~/.config/coding-agent/config.yaml`
Project-local override: `<project>/.agent/config.yaml`

```yaml
ollama_host: "http://localhost:11434"
model: "qwen2.5-coder:7b"
temperature: 0.2
auto_approve: false
max_fix_iterations: 3
max_plan_iterations: 4
```

You can also override per-invocation with env vars: `OLLAMA_HOST`, `CODING_AGENT_MODEL`.

## Choosing a model

All free, all via `ollama pull <name>`:

| Model | Good for |
|---|---|
| `qwen2.5-coder:1.5b` | Old laptop / low RAM, quick edits |
| `qwen2.5-coder:7b` | **Recommended default** — solid quality/speed balance |
| `qwen2.5-coder:14b` | Better reasoning, needs ~16GB RAM |
| `deepseek-coder-v2:16b` | Strong alternative for larger repos |
| `codellama:13b` | Meta's coding model, widely compatible |

## Using a cloud model instead of local Ollama

On weaker machines (e.g. small Codespaces), local models can be too slow or
too big to load. Switch the *planning* model to a cheap cloud API while
keeping everything else — file/git/docker tools, safety checks, diffs,
semantic search embeddings — exactly the same and still local/free:

```bash
export DEEPSEEK_API_KEY=your-key-here    # or GEMINI_API_KEY / GROQ_API_KEY
cagent provider deepseek                 # or: gemini, groq
cagent run "add a health-check endpoint"
```

Switch back anytime with `cagent provider ollama`. Get a free key at:
[platform.deepseek.com](https://platform.deepseek.com) (DeepSeek),
[aistudio.google.com/apikey](https://aistudio.google.com/apikey) (Gemini),
[console.groq.com/keys](https://console.groq.com/keys) (Groq).

DeepSeek's V4 Flash tier (`deepseek-chat`) is the cheapest capable coding
option as of this writing — a `cagent run` typically costs a fraction of a
cent. Prices change often; check each provider's pricing page before
relying on a specific number.

Embeddings for semantic search (`cagent init --embed`) always stay on local
Ollama regardless of this setting — there's no reason to pay for or route
those through a cloud API.

## Optional companion tools (all free)

Some capabilities activate automatically once these are installed — nothing
breaks if they're missing, the agent just reports "not found" for those steps.

| Tool | Enables | Install |
|---|---|---|
| `nomic-embed-text` (Ollama model) | `semantic_search` | `ollama pull nomic-embed-text` |
| `docker` CLI | `docker_build`/`docker_run`/etc. | https://docs.docker.com/engine/install/ |
| `gh` CLI | `create_pr` | https://cli.github.com, then `gh auth login` once |

## Running the tests

```bash
python3 tests/test_basic.py
```

These test the tool layer, safety detection, diff engine, and plan parsing
without needing Ollama running.

## Extending it

Because each layer is an independent module, adding a new capability means
adding a new tool function + a case in `executor.py` + a line in the
planner's tool list — nothing else changes about the rest of the codebase.
That's how Docker tools, semantic search, and PR generation above were
added on top of the original build without touching the core loop.

**Still on the roadmap, not yet built:**
- **Multi-file transaction diff** — currently each write applies (with
  approval) as it's planned; a "stage everything, show one combined diff,
  one approval" mode would feel safer for large multi-file goals.
- **Language-aware editing (tree-sitter)** — replace line-number-based
  `replace_lines` with AST-target edits ("the `login` function") so edits
  survive the model miscounting lines.
- **Browser automation** (Playwright, free) — let the agent visually verify
  frontend changes instead of only running unit tests.
- **Goal-driven "keep improving until told to stop" mode** — an open-ended
  loop on top of the existing test-fix loop, with a stopping condition
  (time budget or diminishing returns). Needs the multi-file diff safety
  net above built first.
- **Model routing** — use a small/fast model for trivial steps (reading
  files, running commands) and reserve the bigger model for actual planning,
  to cut latency on modest hardware.
