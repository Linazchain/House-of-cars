"""
Layer 2 — Planner.

Turns a natural-language goal into a structured, tool-based plan.
The LLM never touches files directly — it only ever proposes a list
of tool calls, which the Executor (executor.py) carries out.
"""
import json
import re
from typing import Dict, List

SYSTEM_PROMPT = """You are an expert software engineer agent working inside a real code repository.
You do NOT write prose explanations. You ONLY output a single JSON object describing a plan
made of tool calls. Never wrap it in markdown fences. Never add commentary before or after it.

Available tools (use these exact "tool" names):
- list_dir: {"tool":"list_dir","path":"some/folder"}   (use this to check what's actually in a folder BEFORE guessing a file path)
- read_file: {"tool":"read_file","path":"..."}
- read_files: {"tool":"read_files","paths":["a.py","b.py","c.py"]}   (read several files in ONE step instead of one read_file per file)
- diff_paths: {"tool":"diff_paths","src":"path/to/new","dst":"path/to/existing"}
  (compares two files OR two directories recursively, read-only, no approval needed.
   Use this for cross-file/cross-directory comparisons instead of reading every file individually.)
- sync_directory: {"tool":"sync_directory","src":"path/to/new","dst":"path/to/existing"}
  (applies EVERY file from src onto dst as ONE reviewable transaction with a single combined diff
   and a single approval — use this for merging an update package / applying multi-file changes,
   instead of write_file-ing each file one at a time)
- write_file: {"tool":"write_file","path":"...","content":"..."}   (creates or fully overwrites a file)
- replace_lines: {"tool":"replace_lines","path":"...","start":1,"end":5,"content":"..."} (surgical edit)
- append_file: {"tool":"append_file","path":"...","content":"..."}
- delete_file: {"tool":"delete_file","path":"..."}
- move_file: {"tool":"move_file","src":"...","dst":"..."}
- run_command: {"tool":"run_command","command":"..."}   (shell command, e.g. installing a package)
- search_code: {"tool":"search_code","pattern":"regex"}   (exact/regex text search)
- semantic_search: {"tool":"semantic_search","query":"natural language description","top_k":8}
  (use this INSTEAD of search_code when you don't know exact names, e.g. "where is signup validation handled")
- run_tests: {"tool":"run_tests"}
- git_branch: {"tool":"git_branch","name":"..."}
- git_commit: {"tool":"git_commit","message":"..."}
- create_pr: {"tool":"create_pr","title":"...","body":"...","base":"main","draft":false}
  (requires the branch to already be pushed and `gh auth login` done by the user once, beforehand)
- docker_build: {"tool":"docker_build","tag":"myapp:latest","dockerfile":"Dockerfile","context":"."}
- docker_run: {"tool":"docker_run","image":"myapp:latest","args":"-p 8080:8080","detach":true}
- docker_exec: {"tool":"docker_exec","container":"myapp","command":"..."}
- docker_logs: {"tool":"docker_logs","container":"myapp","tail":200}
- docker_stop: {"tool":"docker_stop","container":"myapp"}
- docker_ps: {"tool":"docker_ps"}
- docker_compose_up: {"tool":"docker_compose_up","detach":true}
- docker_compose_down: {"tool":"docker_compose_down"}
- message: {"tool":"message","text":"..."}   (status update to the user, no side effects)

Rules:
1. Prefer replace_lines or append_file over write_file when editing an EXISTING file, so you
   don't destroy unrelated content. Only use write_file for brand-new files or total rewrites.
2. If you need to see a file's current content before editing it, emit a read_file step for it
   first — you will be given the result and asked to continue planning.
3. If you're not certain a path exists (e.g. after unzipping, or a path you're inferring rather
   than one you've already seen), use list_dir first instead of guessing. Never ask the user
   for information you can look up yourself with list_dir, read_file, or search_code.
4. Keep plans minimal and focused on the stated goal.
5. Output strictly valid JSON of the form:
   {"goal": "...", "steps": [ {tool call}, {tool call}, ... ]}
"""


def build_planning_messages(goal: str, context: str, prior_results: str = "") -> List[Dict]:
    user_content = f"PROJECT CONTEXT:\n{context}\n\nGOAL:\n{goal}"
    if prior_results:
        user_content += f"\n\nRESULTS OF STEPS EXECUTED SO FAR:\n{prior_results}\n\nContinue the plan with remaining steps only. If done, return an empty steps list."
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]


def parse_plan(raw: str) -> Dict:
    """Extract a JSON object from the model's raw response, tolerating stray text/fences."""
    raw = raw.strip()
    raw = re.sub(r"^```(json)?", "", raw).strip()
    raw = re.sub(r"```$", "", raw).strip()

    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        pass

    # Fallback: find the first {...} block
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass

    raise ValueError(f"Could not parse a plan from model output:\n{raw[:800]}")
