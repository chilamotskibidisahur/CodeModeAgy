# CodeModeAgy v3.1.2 (`py_exec`) — Routing & Latency Hygiene

> **Golden Rule:** Built-in `read_file` is locally allowlisted (**0 ms cloud review**, up to `800` lines / `46 KB`). **ALWAYS use parallel `read_file` for `1–2` known/small files or known line ranges** — calling `py_exec` for 1 small file read is slower. Use `py_exec` to **pack `>=2` searches, outlines, multi-file edits + verify, or checks into ONE call** (cutting serial cloud reviews from `N` down to `1`).

| Task | Preferred Tool |
|---|---|
| **`1–2` known/small files (`<=800` lines) or known line ranges** | **Built-in `read_file` (parallel — 0 cloud review)** |
| `>=2` searches (`text`/`regex`/`glob`/`fuzzy`/read-only `git`) | `py_exec`: `batch_search([...])`, `grep(...)`, `fuzzy_files(...)`, `git(...)` |
| Unknown large files (`>800` lines) or `>=3` files to map | `py_exec`: `outline(paths)` / `read_slices(specs)` |
| `>=2` hunks/files in one turn, or edit + inline `verify` | `py_exec`: `apply_edits([{"path": "a.py", "old": "...", "new": "..."}], verify="...")` |
| `>=2` independent build/lint/test commands (or noisy logs) | `py_exec`: `run_checks([...])` (`compact=True` default; kills process tree on timeout) |
| Single-file simple edit / interactive or long-running shell / browser | Built-in `edit_file` / `run_command` / `browser` |

## Quick Signatures & Rules

1. **Startup snapshot first:** Check `[code-mode startup snapshot]` before calling `tree()`, `ls`, or `git status`. Pass `cwd` on the first `py_exec` call.
2. **Forgiving `apply_edits` syntax (never guess field names):**
   - Flat single-hunk: `apply_edits([{"path": "a.py", "old": "x = 1", "new": "x = 2"}], verify="pytest -q")`
   - Multi-hunk: `apply_edits([{"path": "a.py", "hunks": [{"old": "...", "new": "..."}, ("old2", "new2")]}], best_effort=True)`
   - Create file: `apply_edits([{"path": "b.py", "create": "...", "overwrite": True}])`
   - Aliases accepted: `path`/`file`, `hunks`/`edits`/`changes`, `target`/`old`/`old_str`/`search`, `replacement`/`new`/`new_str`/`replace`. Revert last batch instantly with `undo_edits()`. Never call `apply_edits` or mutating `run_checks` in read-only Plan Mode.
3. **Preloaded helpers (no imports needed):** `find_files`, `grep` (`.gitignore`-aware; `output_mode="content"|"files_with_matches"|"count"`, `file_type`, `multiline`, `context`), `fuzzy_files`, `git` (read-only), `batch_search`, `outline`, `read_slices`, `apply_edits`, `undo_edits`, `run_checks`, `grep_out`, `read_json`, `tree`, `state`, `strip_ansi`.
4. **Zero-spill shared budget (`<=8800B`):** Print summaries only. ANSI is stripped; `stdout+stderr+value` share an `8800B` UTF-8 cap with full text saved in `_last_out` / `_last_err` (query via `grep_out(...)`).
5. **Live hot-reload & sessions:** Edited local `.py` modules **and `cm_helpers.py`** auto-reload in-place without losing session RAM variables; pass `session="<name>"` for parallel work and `py_reset` when switching tasks. Past `>150k` tokens, delegate bulk image/screenshot checks to a subagent returning text-only findings.
6. **Eager & Lazy fallback:** Call `mcp_code-mode_py_exec` directly when Eager, or `call_mcp_tool(ServerName="code-mode", ToolName="py_exec", Arguments=...)` when Lazy. If Antigravity returns `tool py_exec is not enabled` (host eager-budget eviction), fall back to built-in tools immediately without retrying and suggest `python install_antigravity.py --write --lazy` + New Chat.
