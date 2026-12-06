<div align="center">

# ⚡ CodeModeAgy

**Zero-dependency persistent Python REPL & batched accelerator MCP for Google Antigravity — 2 tools, 1.5 KB schema, 0 disk spills.**

[![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-3776AB?logo=python&logoColor=white)](#install)
[![Version 3.0.0](https://img.shields.io/badge/version-3.0.0-2ea44f)](#whats-new-in-v30)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-zero-38BDF8)](#features)
[![MCP Stdio](https://img.shields.io/badge/MCP-stdio%20JSON--RPC%202.0-6e5494)](#install)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

[English](README.md) · [Tiếng Việt](README.vi.md)

</div>

---

AI coding agents burn tokens and wall-clock time on serial cloud safety reviews when they search, outline, edit, and run checks one tool call at a time.

**CodeModeAgy** solves this with a single zero-dependency Python MCP server (`py_exec` + `py_reset` — only **1.5 KB** tool schema) plus a fast `SessionStart` workspace snapshot hook. Your agent batches searches, multi-language symbol outlines, atomic multi-file edits + verify, concurrent build/test checks, and stateful RAM analysis into **one call**, while keeping small `<=800`-line reads on Antigravity's locally allowlisted `read_file`.

## ✨ Features

* **Persistent Python REPL (`py_exec` / `py_reset`)**: Keeps variables, imports, and functions across calls; auto-reloads edited local `.py` modules; supports named parallel sessions (`session="<name>"`); captures partial stdout + hung call stack on timeout.
* **Anti-Spill Output Hygiene**: Automatically strips ANSI escape codes and caps inline output at **`8,800` UTF-8 bytes** (zero disk spills), while saving full output in `_last_out` / `_last_err` for instant `grep_out(...)` filtering.
* **Atomic Multi-File Edits (`apply_edits`)**: Validates every hunk & overlap in RAM before writing (`0` files touched on error, or `best_effort=True`), enforces `cwd` & `.git` write boundaries, preserves `CRLF/LF` + `UTF-8 BOM`, auto-recovers unique `<=50`-line drifts, returns compact `±2`-line diffs, and runs inline `verify`.
* **Multi-Language Outlines & Slices (`outline`, `read_slices`)**: Extracts `[startLine, endLine]` maps for up to 40 files — exact Python `ast` + lexical outlines for TS/JS (incl. routes & tests), HTML/Vue/Svelte, CSS/SCSS, Go, Rust, C#/Java/C++, Lua/Luau, GDScript, Shell/PowerShell, Markdown, JSON/YAML/TOML.
* **Concurrent Batched Search (`batch_search`, `grep`, `fuzzy_files`, `git`, `find_files`)**: Up to 20 mixed queries (`text`, `regex`, `glob`, `fuzzy`, strict read-only `git`) in 1 call; auto-uses `ripgrep` (`rg`) when installed with pure-Python fallback.
* **Concurrent Checks (`run_checks`)**: Runs up to 12 independent build/lint/test commands in parallel, skips PowerShell cold-start for direct safe binaries on Windows, collapses passing checks to 1 line, and head-tail folds failures.
* **`SessionStart` Snapshot Hook (`session_start.py`)**: Injects a compact `<=1.5 KB` startup snapshot (workspace, hardened git branch/dirty status, detected stack/scripts, shallow tree, and >12 KB rule-file warning) once per session; fails closed to `{}` outside workspaces.

## 📊 Local Benchmark (155-file Mixed Repo + Git, Windows 11)

Measured over real MCP stdio JSON-RPC (median of 3 warm runs after warmup):

| Scenario | Legacy `v2.1` | **CodeModeAgy `v3.0`** | Node 5-tool MCP (`agy-fast`) |
|---|---:|---:|---:|
| **Tool schema per LLM turn** | 2 tools / `1,296 B` | **2 tools / `1,493 B`** | 5 tools / `5,564 B` |
| **Multi-file atomic edit (5 files, 10 hunks) + verify** | `101.6 ms` *(manual, non-atomic)* | **`117.7 ms`** *(atomic + CRLF + diff)* | `141.6 ms` |
| **4 concurrent checks (3 pass + 1 ANSI fail)** | `1,131.7 ms` *(serial)* | **`361.3 ms`** *(3.13× faster)* | `382.3 ms` |
| **4 mixed search queries** | `133.7 ms` | **`109.2 ms`** | `71.0 ms` |
| **Stateful JSON analysis (RAM reuse)** | Yes (`12 KB` cap) | **`4.9 ms` → `1.5 ms`** | N/A (stateless) |

## 🚀 Install

### Requirements
* **Python 3.8+** (zero external packages required)
* Optional: [`ripgrep` (`rg`)](https://github.com/BurntSushi/ripgrep) (`winget install BurntSushi.ripgrep.MSVC`) for even faster search on huge repos

### Quick Setup for Antigravity

```bash
git clone https://github.com/chilamotskibidisahur/CodeModeAgy.git
cd CodeModeAgy
python install_antigravity.py --write
python install_antigravity.py --doctor
```

Then **restart Antigravity** (or reload MCP servers) and open a new session.

### Commands
* **Dry run / print config snippet:** `python install_antigravity.py`
* **Install / sync MCP + plugin rules + `SessionStart` hook:** `python install_antigravity.py --write`
* **Health check (live JSON-RPC + hook test):** `python install_antigravity.py --doctor`
* **Run full test suite:** `python test_client.py`
* **Uninstall (with automatic backups):** `python install_antigravity.py --uninstall`

### Manual MCP Config

```json
{
  "mcpServers": {
    "code-mode": {
      "command": "python",
      "args": ["-u", "/absolute/path/to/CodeModeAgy/server.py"],
      "tools": {
        "py_exec": { "eager": true }
      }
    }
  }
}
```

## 📄 License

MIT License — see [LICENSE](LICENSE).
