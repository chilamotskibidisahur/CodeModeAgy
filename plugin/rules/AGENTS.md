# Code Mode v3.0 (`py_exec`) — Routing & Latency Hygiene

Built-in `read_file` is locally allowlisted (0 cloud review, ~7 ms, `<=800` lines / 46 KB), while `py_exec`, `edit_file`, `write_file`, and `run_command` go through serial cloud safety review. Keep tiny/known reads on parallel `read_file`, and **pack multi-step searches, outlines, multi-file edits + verify, or checks into ONE `py_exec` call**.

| Task | Preferred Tool |
|---|---|
| `1–2` small files (`<=800` lines) or known line ranges | Built-in `read_file` (parallel) |
| `>=2` searches (`text`/`regex`/`glob`/`fuzzy`/read-only `git`) | `py_exec`: `batch_search(...)`, `grep(...)`, `fuzzy_files(...)`, `git(...)` |
| Unknown large files (`>800` lines) or `>=3` files to map | `py_exec`: `outline(paths)` / `read_slices(specs)` |
| `>=2` hunks/files in one turn, or edit + inline `verify` | `py_exec`: `apply_edits(...)` (`best_effort=True` for `>=3` files) |
| `>=2` independent build/lint/test commands (or noisy logs) | `py_exec`: `run_checks(...)` (`compact=True` default) |
| Single-file simple edit / interactive or long-running shell / browser | Built-in `edit_file` / `run_command` / `browser` |

## Rules

1. **Use the startup snapshot first:** Check the `[code-mode startup snapshot]` injected at session start before calling `tree()`, `ls`, or `git status`. Pass `cwd` on the first `py_exec` call.
2. **Preloaded helpers (no imports needed):** `find_files`, `grep` (supports `output_mode`, `file_type`, `multiline`, `context`, uses `rg` if present), `fuzzy_files`, `git` (strict read-only allowlist), `batch_search`, `outline`, `read_slices`, `apply_edits`, `run_checks`, `grep_out`, `read_json`, `tree`, `state`, `strip_ansi`.
3. **Zero-spill output (`<=8800B`):** Print summaries or key lines only. ANSI codes are stripped automatically; output exceeding `max_chars` (default `8800` UTF-8 bytes) is saved in full to `_last_out` / `_last_err` — filter via `grep_out(...)` in the next call instead of re-running heavy work.
4. **Safe batched edits & Plan Mode:** Never call `apply_edits(...)` or mutating `run_checks(...)` during read-only Plan Mode. `apply_edits` enforces `cwd` write boundaries and `.git` protection by default, preserves CRLF/LF + UTF-8 BOM, auto-recovers unique `<=50`-line drifts, and supports `dry_run=True` + inline `verify="..."`.
5. **Sessions & Context Hygiene:** Modified local `.py` modules auto-reload between calls. Pass `session="<name>"` to isolate parallel work, call `state()` to inspect RAM, and `py_reset` (or `session="*"`) when switching tasks. In long sessions (`>150k` tokens), delegate bulk screenshot/image audits to a subagent returning text-only findings to preserve prompt cache.
