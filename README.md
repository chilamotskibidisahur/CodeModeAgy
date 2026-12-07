<div align="center">

# ⚡ CodeModeAgy

**Zero-dependency persistent Python REPL & batched accelerator MCP for Google Antigravity — 2 tools, 1.5 KB schema, 0 disk spills.**

[![CI](https://github.com/chilamotskibidisahur/CodeModeAgy/actions/workflows/ci.yml/badge.svg)](https://github.com/chilamotskibidisahur/CodeModeAgy/actions/workflows/ci.yml)
[![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-3776AB?logo=python&logoColor=white)](#install)
[![Version 3.3.0](https://img.shields.io/badge/version-3.3.0-2ea44f)](#key-features-v330)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-zero-38BDF8)](#features)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

[English](README.md) · [Tiếng Việt](README.vi.md)

</div>

---

AI coding agents waste tokens and wall-clock time on serial cloud safety reviews when searching, outlining, editing, and running checks one tool call at a time.

**CodeModeAgy `v3.3.0`** solves this with a single zero-dependency Python MCP server (`py_exec` + `py_reset` — only **1.5 KB** tool schema) plus a non-blocking `SessionStart` workspace snapshot hook. Your agent packs `.gitignore`-aware searches, AST symbol outlines, forgiving `old`/`new` indent-tolerant atomic multi-file edits + undo + verify, live helper hot-reload, concurrent tree-killed checks, and stateful RAM analysis into **one call**.

## ✨ Key Features (`v3.3.0`)

* **First-Class Antigravity `/swarm` & Terminal Sandbox Support**:
  * **16-Session Concurrent Pool with LRU Eviction & Auto-Isolation**: Parallel Swarm workers (`session="<worker-name>"`) run simultaneously in isolated Python processes; even if two workers forget `session` and hit `default` from different worktrees at the same time, `server.py` automatically isolates the colliding worktree into `wt_<name>` with zero RAM/cwd corruption.
  * **Swarm Worktree Auto-Detection**: `SessionStart` detects git worktrees (`.git` file) and prints the exact `Swarm worktree: <name>` + `session="<name>"` hint in the startup snapshot.
  * **Self-Contained Plugin Sandbox CLI**: `--write` bundles `cm_helpers.py` + `session_start.py` directly inside `~/.gemini/config/plugins/code-mode/`, so Swarm subagents and sandboxed terminals can run `python ~/.gemini/config/plugins/code-mode/cm_helpers.py search|outline|slices|edits|checks|diff` (`--cwd`, `--stdin`, `--best-effort`, `--stat-only`) even without MCP access!

* **Project `.venv` Awareness (`use_venv`, `venv_exec`, `run_checks(..., use_venv=True)`)**: Automatically detects the nearest `.venv`/`venv` and prepends it to `run_checks` subprocesses (`pytest`, `ruff`, `python` just work), or run isolated code inside any project `.venv` via `venv_exec(...)`.
* **Fast Fair-Quota Git Diff (`git_diff_summary`)**: Uses single-pass `--numstat -z` with compact directory grouping (100% file visibility even on 140+ file mega-diffs), skips diffing bulky lockfiles entirely, supports `stat_only=True`, and fetches fair-quota hunks selectively.
* **Single-Call Reset & Drift Guard (`py_exec(..., reset=True)`)**: Clear stale session RAM and execute fresh code in one call, with automatic gentle notices when switching repos or accumulating long-lived RAM state.
* **Actionable `apply_edits` Diagnostics**: Duplicate-match aborts print inline `±1` line context for every match plus a `best_effort=True` tip so multi-file batches recover in 1 turn with zero extra reads.

* **Persistent Python REPL + Live Hot-Reload (`py_exec` / `py_reset`)**: Preserves variables, imports, and functions across calls; auto-reloads edited local `.py` modules **and hot-reloads `cm_helpers.py` updates in-place without losing session RAM**; supports named parallel sessions (`session="<name>"`); captures partial stdout + hung call stack on timeout.
* **Shared-Budget Anti-Spill (`<= 8,800 B`)**: Strips ANSI escape codes and enforces a **shared UTF-8 byte budget** across `stdout + stderr + value` so dual-stream outputs never spill to disk, while preserving full raw streams in `_last_out` / `_last_err` for `grep_out(...)`.
* **Atomic Multi-File Edits + Auto-Indent + Undo (`apply_edits`, `undo_edits`)**:
  * Accepts forgiving, natural LLM syntax (`old`/`new`, `target`/`replacement`, flat `{"path": "a.py", "old": "...", "new": "..."}` or `hunks`/`edits`, single dict or `(old, new)` tuples) while validating every hunk & overlap in RAM before touching disk (`0` files modified on error, or `best_effort=True`).
  * Enforces `cwd` & `.git` write boundaries, preserves `CRLF/LF` + `UTF-8 BOM`, auto-recovers unique `<=50`-line drifts **and uniform indentation shifts**, emits compact `±2`-line diffs, and runs inline `verify`.
  * Stores bounded pre-edit snapshots in RAM so **`undo_edits()`** reverts multi-file edits (and newly created files) in milliseconds.
* **`.gitignore`-Aware Batched Search (`batch_search`, `grep`, `fuzzy_files`, `git`, `find_files`)**: Uses `git ls-files -co --exclude-standard` inside Git repos (plus `ripgrep` when installed) to skip ignored build/vendor noise automatically; includes a strict read-only `git()` allowlist.
* **Multi-Language Outlines & Slices (`outline`, `read_slices`)**: Extracts `[startLine, endLine]` maps for up to 40 files — exact Python `ast` + lexical outlines for TS/JS (routes & tests), Vue/Svelte/HTML, CSS/SCSS, Go, Rust, C#/Java/C++, Lua/Luau, GDScript, Shell/PowerShell, Markdown, JSON/YAML/TOML.
* **Concurrent Checks with Process-Tree Kill (`run_checks`)**: Runs up to 12 independent checks in parallel, bypasses PowerShell cold-start for direct binaries on Windows, kills full process trees (`taskkill /F /T` / `killpg`) on timeout, and head-tail folds failures.
* **Non-Blocking `SessionStart` Snapshot (`session_start.py`) & Swarm CLI**: Injects a `<=1.5 KB` startup snapshot (including Swarm worktree hints and read-only eager-risk warnings) without hanging on open pipes, bundled alongside the self-contained CLI in `~/.gemini/config/plugins/code-mode/`.

## 📊 4-Way Benchmark (Synthetic + Real Monorepo, Windows 11)

Measured over live MCP stdio JSON-RPC (median of 3 warm runs):

| Benchmark Scenario | Legacy `v2.1` | `v3.0.0` | **CodeModeAgy `v3.2–3.3`** | `agy-fast v0.3.4` (Node) |
|---|---:|---:|---:|---:|
| **Tool schema per LLM turn** | 2 / `1,241 B` | 2 / `1,438 B` | **2 / `1,317 B`** (`py_exec` `~1 KB`) | 5 / `5,222 B` |
| **MCP Cold Start** | `113.5 ms` | `115.6 ms` | **`83.7 ms`** | `78.4 ms` |
| **Real 4-query search (455-file Luau/Py monorepo)** | `5,523.9 ms` | `806.1 ms` | **`117.4 ms`** (`4,571 B`) | `164.9 ms` (`8,423 B`) |
| **Real outline of top 10 `.luau` files (`1.90 MB`)** | ❌ No | `71.9 ms` | **`75.7 ms`** (`1.8×` faster) | `136.3 ms` |
| **5-file 10-hunk atomic edit + inline `verify`** | ❌ Unsafe | `103.9 ms` | **`97.8 ms`** | `149.1 ms` |
| **Indent-shifted edit auto-recovery + `undo_edits()`** | ❌ No | ❌ No | **✅ Yes (`8.5 ms`)** | ❌ No |
| **4 concurrent checks (3 pass + 1 ANSI fail)** | `1,289.1 ms` | `392.3 ms` | **`394.4 ms`** | `412.1 ms` |
| **Real 147-file mega `git diff` (`+50K/-15K` lines)** | ❌ Spills | `175.9 ms` (`43/144`) | **`473.0 ms` (`144/144` = 100%) / `355.8 ms` (`stat_only`)** | `411.1 ms` (`5/144`) |
| **Project `.venv` import (`run_checks` / `venv_exec`)** | ❌ Fail | ❌ Fail | **✅ Auto `.venv` (`272 ms`)** | ❌ Fail |
| **Dual 8KB stdout + 8KB stderr inline bytes** | `16,023 B` *(spills)* | `16,023 B` *(spills)* | **`8,637 B` (0 spill)** | N/A |

## 🚀 Install

### One-Command Install

**Windows (PowerShell):**
```powershell
irm https://raw.githubusercontent.com/chilamotskibidisahur/CodeModeAgy/main/install.ps1 | iex
```

**macOS / Linux:**
```bash
curl -fsSL https://raw.githubusercontent.com/chilamotskibidisahur/CodeModeAgy/main/install.sh | sh
```

### Manual Clone & Setup

```bash
git clone https://github.com/chilamotskibidisahur/CodeModeAgy.git
cd CodeModeAgy
python install_antigravity.py --write
python install_antigravity.py --doctor
```

Restart Antigravity (or reload MCP servers) and start a new session.

### Safe Auto Eager/Lazy Mode (`tool py_exec is not enabled` Prevention)

Antigravity enforces a shared `customization_budget` across skills, subagents, and eager MCP schemas. By default (`--auto`), `install_antigravity.py --write` inspects your host MCP setup and automatically chooses **`eager`** on light setups (`< 8` MCP servers, no `agy-fast` overlap) or **`lazy`** on heavy setups (`>= 8` MCP servers, `agy-fast` enabled, or `>= 4` other eager tools). In addition, `SessionStart` performs a read-only `< 3 ms` check (never mutating config silently) and warns if you later add enough MCP servers to risk eager eviction:

```bash
# Re-evaluate host MCP load automatically (default)
python install_antigravity.py --write --auto

# Or explicitly pin Lazy / Eager mode
python install_antigravity.py --write --lazy
python install_antigravity.py --write --eager
```

You can also set `CODEMODE_TOOL_LOADING=auto|lazy|eager` before running the one-line installer, then open a **New Chat**.

## 📄 License

MIT License — see [LICENSE](LICENSE).
