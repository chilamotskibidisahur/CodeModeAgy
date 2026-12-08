# CodeModeAgy v1.1.2 (`cm_read` + `py_exec`) — Auto Split-Privilege & MemIR Routing

> **Golden Rule:** Built-in `read_file` is locally allowlisted (**0 ms cloud review**, up to `800` lines / `46 KB`). **ALWAYS use parallel `read_file` for `1–2` known/small files or known line ranges.** For batched read-only exploration (`>=2` searches, outlines, slices, diffs, Plan Mode, or Swarm readers/auditors), use **`cm_read`** (`readOnlyHint: true`, static zero-exec JSON schema). Use **`py_exec`** for multi-file edits + `verify`, `.venv` `run_checks`, or stateful RAM logic.

| Task | Preferred Tool |
|---|---|
| **`1–2` known/small files (`<=800` lines) or known line ranges** | **Built-in `read_file` (parallel — 0 cloud review)** |
| `>=2` searches (`text`/`regex`/`glob`/`fuzzy`/read-only `git`/diff) | **`cm_read(op="search"|"diff", ...)`** (`files:`/`count:` prefixes, dir `paths`, `stat_only`, zero-exec) |
| Unknown large files (`>800` lines) or `>=3` files to map/slice | **`cm_read(op="map"|"outline"|"slices", ...)`** (`map` ASCII call-tree; `slices` accepts `f:1-40` or `mod:Class.fn`) |
| `>=2` hunks/files in one turn, or edit + inline `verify` | `py_exec`: `apply_edits([{"path": "a.py", "old": "...", "new": "..."}], verify="...")` |
| `>=2` independent build/lint/test commands (or project `.venv` tools) | `py_exec`: `run_checks([...])` (auto-activates nearest `.venv`), `use_venv()`, `venv_exec(...)` |
| Single-file simple edit / interactive or long-running shell / browser | Built-in `edit_file` / `run_command` / `browser` |

## Quick Signatures & Rules

1. **Startup snapshot first:** Check `[code-mode startup snapshot]` before calling `tree()`, `ls`, or `git status`. Pass `cwd` on the first `py_exec` call.
2. **Forgiving `apply_edits` syntax (never guess field names):**
   - Flat single-hunk: `apply_edits([{"path": "a.py", "old": "x = 1", "new": "x = 2"}], verify="pytest -q")`
   - Multi-hunk: `apply_edits([{"path": "a.py", "hunks": [{"old": "...", "new": "..."}, ("old2", "new2")]}], best_effort=True)`
   - Create file: `apply_edits([{"path": "b.py", "create": "...", "overwrite": True}])`
   - Aliases accepted: `path`/`file`, `hunks`/`edits`/`changes`, `target`/`old`/`old_str`/`search`, `replacement`/`new`/`new_str`/`replace`. Revert last batch instantly with `undo_edits()`. Never call `apply_edits` or mutating `run_checks` in read-only Plan Mode.
3. **Preloaded helpers (no imports needed):** `find_files`, `grep` (`.gitignore`-aware), `fuzzy_files`, `git` (read-only), `git_diff_summary` (numstat directory grouping + selective fair-quota hunks; `stat_only=True` for mega-diffs), `batch_search`, `outline`, `read_slices`, `repo_map`, `slice_symbol`, `find_symbol_callers`, `update_map_summaries`, `pack_handoff`, `lint_symbol_names`, `apply_memory_delta`, `compile_ir`, `apply_edits`, `undo_edits`, `run_checks` (auto `.venv`), `use_venv`, `venv_exec`, `grep_out`, `read_json`, `tree`, `state`, `strip_ansi`.
4. **Zero-spill shared budget (`<=8800B`):** Print summaries only. ANSI is stripped; `stdout+stderr+value` share an `8800B` UTF-8 cap with full text saved in `_last_out` / `_last_err` (query via `grep_out(...)`). **NEVER use `py_exec` to `print()` full source files** (hits the 8.8 KB cap and wastes turns) — use parallel built-in `read_file` (`46 KB`, 0 ms) for whole small files, or `cm_read(op="slices")` for targeted symbols.
5. **Live hot-reload & clean resets:** Edited local `.py` modules **and `cm_helpers.py`** auto-reload in-place without losing RAM; pass `reset=True` on `py_exec` to clear stale RAM + run new code in 1 call, or `session="<name>"` for parallel work. Past `>150k` tokens, delegate bulk image/screenshot checks to a subagent returning text-only findings.
6. **Eager & Lazy fallback:** Call `mcp_code-mode_cm_read` / `mcp_code-mode_py_exec` directly when Eager, or `call_mcp_tool(ServerName="code-mode", ToolName="cm_read"|"py_exec", Arguments=...)` when Lazy (both schemas are 100% flat; zero nested-JSON arg corruption). If Antigravity returns `tool ... is not enabled` (host eager-budget eviction), fall back to the bundled sandbox CLI below or built-in tools without retrying and suggest `python install_antigravity.py --write --auto` + New Chat.
7. **Swarm & Terminal Sandbox CLI:**
   - **Swarm parallel workers (`workspace: share|branch`):** Pass `session="<your-name>"` (or the `Swarm worktree:` name printed in `[code-mode startup snapshot]`) and your own `cwd` on `py_exec` so workers run concurrently without sharing RAM/cwd (up to `16` LRU-evicted sessions; colliding `default` calls from different worktrees auto-isolate). Never call `py_reset(session="*")` from a worker — use `reset=True` on your own `py_exec` or `py_reset(session="<your-name>")`.
   - **Read-only Swarm readers/verifiers/auditors, Plan Mode & lightweight models (`flash-lite`):** Use static `cm_read` (`readOnlyHint: true`, zero exec/writes); never call `apply_edits` or overwrite existing files without reading them first.
   - **No-MCP / Terminal Sandbox CLI:** Run the self-contained plugin copy at `~/.gemini/config/plugins/code-mode/cm_helpers.py`: `python ~/.gemini/config/plugins/code-mode/cm_helpers.py [--cwd DIR] map|search|outline|slices|edits|checks|diff ...` (supports `--stdin`, `--best-effort`, `--stat-only`).
8. **MemIR Map & `<verb>_<entity>` Naming Standard:** Use `cm_read(op="map", cwd=...)` on medium/large repos (`>=15` files; on tiny `<=8`-file repos parallel `read_file` is faster) for 1-shot ASCII topology (`F` with line counts, `fn`, `< callers`, `> callees`, `T`, `route`), `pattern="callers:<sym>"` for static call-site lookup (treat as a navigation heuristic — always verify dynamic dispatch/aliases/callbacks via tests), `pattern="handoff:<task>"` for subagent briefs with inline short bodies, and `pattern="stale"|"lint"|"memory"|"delta"`. Prefer `<verb>_<entity>` names over bare `handle`/`process`/`helper`.
