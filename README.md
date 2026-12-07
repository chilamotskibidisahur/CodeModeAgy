<div align="center">

# ⚡ CodeModeAgy

**Zero-dependency persistent Python REPL & batched accelerator MCP for Google Antigravity — 2 tools, 1.5 KB schema, 0 disk spills.**

[![CI](https://github.com/chilamotskibidisahur/CodeModeAgy/actions/workflows/ci.yml/badge.svg)](https://github.com/chilamotskibidisahur/CodeModeAgy/actions/workflows/ci.yml)
[![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-3776AB?logo=python&logoColor=white)](#install)
[![Version 3.1.2](https://img.shields.io/badge/version-3.1.2-2ea44f)](#key-features-v312)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-zero-38BDF8)](#features)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

[English](README.md) · [Tiếng Việt](README.vi.md)

</div>

---

AI coding agents waste tokens and wall-clock time on serial cloud safety reviews when searching, outlining, editing, and running checks one tool call at a time.

**CodeModeAgy `v3.1.2`** solves this with a single zero-dependency Python MCP server (`py_exec` + `py_reset` — only **1.5 KB** tool schema) plus a non-blocking `SessionStart` workspace snapshot hook. Your agent packs `.gitignore`-aware searches, AST symbol outlines, forgiving `old`/`new` indent-tolerant atomic multi-file edits + undo + verify, live helper hot-reload, concurrent tree-killed checks, and stateful RAM analysis into **one call**.

## ✨ Key Features (`v3.1.2`)

* **Persistent Python REPL + Live Hot-Reload (`py_exec` / `py_reset`)**: Preserves variables, imports, and functions across calls; auto-reloads edited local `.py` modules **and hot-reloads `cm_helpers.py` updates in-place without losing session RAM**; supports named parallel sessions (`session="<name>"`); captures partial stdout + hung call stack on timeout.
* **Shared-Budget Anti-Spill (`<= 8,800 B`)**: Strips ANSI escape codes and enforces a **shared UTF-8 byte budget** across `stdout + stderr + value` so dual-stream outputs never spill to disk, while preserving full raw streams in `_last_out` / `_last_err` for `grep_out(...)`.
* **Atomic Multi-File Edits + Auto-Indent + Undo (`apply_edits`, `undo_edits`)**:
  * Accepts forgiving, natural LLM syntax (`old`/`new`, `target`/`replacement`, flat `{"path": "a.py", "old": "...", "new": "..."}` or `hunks`/`edits`, single dict or `(old, new)` tuples) while validating every hunk & overlap in RAM before touching disk (`0` files modified on error, or `best_effort=True`).
  * Enforces `cwd` & `.git` write boundaries, preserves `CRLF/LF` + `UTF-8 BOM`, auto-recovers unique `<=50`-line drifts **and uniform indentation shifts**, emits compact `±2`-line diffs, and runs inline `verify`.
  * Stores bounded pre-edit snapshots in RAM so **`undo_edits()`** reverts multi-file edits (and newly created files) in milliseconds.
* **`.gitignore`-Aware Batched Search (`batch_search`, `grep`, `fuzzy_files`, `git`, `find_files`)**: Uses `git ls-files -co --exclude-standard` inside Git repos (plus `ripgrep` when installed) to skip ignored build/vendor noise automatically; includes a strict read-only `git()` allowlist.
* **Multi-Language Outlines & Slices (`outline`, `read_slices`)**: Extracts `[startLine, endLine]` maps for up to 40 files — exact Python `ast` + lexical outlines for TS/JS (routes & tests), Vue/Svelte/HTML, CSS/SCSS, Go, Rust, C#/Java/C++, Lua/Luau, GDScript, Shell/PowerShell, Markdown, JSON/YAML/TOML.
* **Concurrent Checks with Process-Tree Kill (`run_checks`)**: Runs up to 12 independent checks in parallel, bypasses PowerShell cold-start for direct binaries on Windows, kills full process trees (`taskkill /F /T` / `killpg`) on timeout, and head-tail folds failures.
* **Non-Blocking `SessionStart` Snapshot (`session_start.py`) & Swarm CLI**: Injects a `<=1.5 KB` startup snapshot without hanging on open pipes, and exposes `python cm_helpers.py outline|search|slices|edits|checks` for subagents/swarm workers without MCP.

## 📊 4-Way Benchmark (155 Source Files + 600 `.gitignore`d Build Files, Windows 11)

Measured over live MCP stdio JSON-RPC (median of 3 warm runs):

| Benchmark Scenario | Legacy `v2.1` | `v3.0.0` | **CodeModeAgy `v3.1.0`** | `agy-fast v0.3.4` (Node) |
|---|---:|---:|---:|---:|
| **Tool schema per LLM turn** | 2 / `1,296 B` | 2 / `1,493 B` | **2 / `1,533 B`** | 5 / `5,564 B` |
| **MCP Cold Start** | `159.1 ms` | `125.2 ms` | **`125.7 ms`** | `220.4 ms` |
| **4-query search (repo w/ 600 gitignored files)** | `189.9 ms` *(leaks noise)* | `203.9 ms` | **`133.0 ms`** *(clean)* | `145.0 ms` *(clean)* |
| **5-file 10-hunk atomic edit + inline `verify`** | `101.6 ms` *(unsafe)* | `158.3 ms` | **`150.1 ms`** | `185.8 ms` |
| **Indent-shifted edit auto-recovery + `undo_edits()`** | ❌ No | ❌ No | **✅ Yes (`8.4 ms`)** | ❌ No |
| **4 concurrent checks (3 pass + 1 ANSI fail)** | `1,329.7 ms` | `441.5 ms` | **`424.7 ms`** | `500.6 ms` |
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

### Eager vs. Lazy Mode (`tool py_exec is not enabled` Troubleshooting)

Antigravity enforces a shared token budget (`customization_budget`) across skills, subagents, and eager MCP schemas. If you run many MCP servers simultaneously (or overlap with plugins like `agy-fast`), Antigravity may evict eager tools (`tool py_exec is not enabled for server code-mode`) while leaving lazy tools active. Because `py_exec` uses a 100% flat schema (`code: string`), switching to Lazy mode avoids eager eviction with zero JSON-argument corruption:

```bash
# Switch to Lazy mode (persists across future --write updates)
python install_antigravity.py --write --lazy

# Switch back to Eager mode anytime
python install_antigravity.py --write --eager
```

You can also set `CODEMODE_TOOL_LOADING=lazy` before running the one-line installer, then open a **New Chat**.

## 📄 License

MIT License — see [LICENSE](LICENSE).
