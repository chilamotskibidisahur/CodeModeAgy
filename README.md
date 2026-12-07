<div align="center">

# ⚡ CodeModeAgy

**Zero-Dependency Persistent Python REPL, Batched Accelerator & Swarm Engine for Google Antigravity**

[![CI](https://github.com/chilamotskibidisahur/CodeModeAgy/actions/workflows/ci.yml/badge.svg)](https://github.com/chilamotskibidisahur/CodeModeAgy/actions/workflows/ci.yml)
[![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-3776AB?logo=python&logoColor=white)](#quick-start)
[![Version 1.0.1](https://img.shields.io/badge/version-1.0.1-2ea44f)](#the-3-mcp-tools--18-preloaded-helpers)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-zero-38BDF8)](#policy-compliance--safety)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

English · [Tiếng Việt](README.vi.md) · [Quick Start](#quick-start) · [How It Works](#how-it-works) · [Benchmarks](#benchmarks) · [Tools & Helpers](#the-3-mcp-tools--18-preloaded-helpers) · [Swarm & Sandbox CLI](#swarm--terminal-sandbox-cli) · [Safety](#policy-compliance--safety) · [FAQ](#faq)

</div>

---

**CodeModeAgy** is a zero-dependency, policy-compliant local [MCP](https://modelcontextprotocol.io/) server and Antigravity plugin for **Google Antigravity** (Desktop 2.0, IDE, and CLI `agy`) — and any standard MCP stdio host. It uses an **Auto Split-Privilege Architecture** exposing **3 ultra-compact flat-schema tools (`2,673 B` total — ~2× smaller than 5-tool plugins)**: a **static zero-exec read-only tool `cm_read`** (`1,065 B`, `readOnlyHint: true`, safe for Plan Mode, auto-allow rules, and small models) alongside a persistent Python REPL (`py_exec` `1,140 B` + `py_reset` `468 B`) packing **18 preloaded helpers**, a 16-session `/swarm` isolation pool, a sub-200 ms `SessionStart` hook, and a self-contained plugin CLI for sandboxed terminals — without patching client binaries or bypassing Antigravity's built-in safety evaluations.

| Flagship 2-Project A/B Build | Auto Split-Privilege Schema | Real Monorepo Search & Diff | Spills & Client Intrusion |
| :---: | :---: | :---: | :---: |
| **`-31.0%` turns · `-68.0%` work calls**<br>**`-37.1%` cache · `-13.2%` out · `-15.8%` time** | **`3` tools / `2,673 B`**<br>`cm_read` `1,065 B` (read-only) · `py_exec` `1,140 B` | **`117.4 ms`** 4-query search (**47×** vs legacy)<br>**`144 / 144` (100%)** 147-file `git diff` | **`0` disk spills**<br>`<= 8,800 B` shared UTF-8 cap · Zero patching |

---

## Quick Start

**Requirements:** Python `>= 3.8` (no `pip install` needed — 100% Python standard library).  
**Optional:** [ripgrep (`rg`)](https://github.com/BurntSushi/ripgrep) for faster code search (automatically falls back to `.gitignore`-aware pure Python when absent).

### One-Command Install (Recommended)

Clones/updates `CodeModeAgy`, registers the MCP server in `~/.gemini/config/mcp_config.json` using **safe `--auto` mode**, bundles the self-contained plugin (`AGENTS.md`, `hooks.json`, `cm_helpers.py`, `session_start.py`) into `~/.gemini/config/plugins/code-mode`, and runs `--doctor` live verification:

**Windows (PowerShell):**
```powershell
irm https://raw.githubusercontent.com/chilamotskibidisahur/CodeModeAgy/main/install.ps1 | iex
```

**macOS / Linux:**
```bash
curl -fsSL https://raw.githubusercontent.com/chilamotskibidisahur/CodeModeAgy/main/install.sh | sh
```

> [!TIP]
> **Activating in Antigravity Desktop / IDE / CLI:** Restart Antigravity (or reload MCP servers) and open a **New Chat** so the host loads the updated `SessionStart` hook, `AGENTS.md` routing rules, and `code-mode` MCP tools.
>
> **Safe `--auto` Eager/Lazy loading (default):** On light setups (`< 8` MCP servers, no `agy-fast` overlap, `< 4` other eager tools), `install_antigravity.py` configures `py_exec` as **`eager`**. On heavy MCP setups (`>= 8` servers or overlapping plugins), it automatically selects **`lazy`** (`call_mcp_tool`) so Antigravity never evicts `py_exec` under `customization_budget` pressure.

<details>
<summary><b>More installation options (Manual clone, Standalone MCP for Claude Code / Cursor / Codex, Forced Eager/Lazy, Ask Antigravity)</b></summary>

#### Manual Clone & Setup (Any OS)
```bash
git clone https://github.com/chilamotskibidisahur/CodeModeAgy.git
cd CodeModeAgy
python install_antigravity.py --write --auto
python install_antigravity.py --doctor
```

#### Pin Lazy or Eager Explicitly (Persists Across Updates)
```bash
# Force Lazy mode (immune to Antigravity eager-tool eviction; flat schema = 0 arg corruption)
python install_antigravity.py --write --lazy

# Force Eager mode (direct mcp_code-mode_py_exec)
python install_antigravity.py --write --eager

# Or via environment variable with the one-line installer
CODEMODE_TOOL_LOADING=lazy curl -fsSL https://raw.githubusercontent.com/chilamotskibidisahur/CodeModeAgy/main/install.sh | sh
```

#### Standalone Pure MCP Server (Claude Code, Cursor, Codex, Generic MCP Hosts)
Add `server.py` directly to any standard MCP stdio configuration (zero host-specific dependencies):
```json
{
  "mcpServers": {
    "code-mode": {
      "command": "python",
      "args": ["-u", "/path/to/CodeModeAgy/server.py"]
    }
  }
}
```

#### Ask Antigravity Directly
Paste this prompt into Antigravity:
```text
Clone https://github.com/chilamotskibidisahur/CodeModeAgy.git to ~/.gemini/tools/CodeModeAgy, run `python -u ~/.gemini/tools/CodeModeAgy/install_antigravity.py --write --auto`, and verify with `--doctor`.
```

</details>

---

## How It Works

AI coding agents lose most wall-clock time not to token generation, but to **serial tool round-trips, cloud safety reviews on fragmented calls, oversized raw tool dumps, environment mismatches, and multi-agent collisions**. CodeModeAgy eliminates these bottlenecks directly:

| Bottleneck in Real Coding Sessions | How CodeModeAgy (`v1.0.1`) Eliminates It |
|---|---|
| **Serial cloud safety reviews & fragmented calls** | Consolidates `>= 2` searches, outlines, multi-file edits + `verify`, or up to 12 concurrent checks into **1 `py_exec` call** (cutting `N` serial reviews down to `1`). |
| **Cold-start repo exploration** | Non-blocking `SessionStart` hook (`<= 1.5 KB`, `~165–190 ms`) injects git status, manifest summary, 2-level tree, Swarm worktree hint, oversized-rule alerts, and read-only eager-risk warnings once per session. |
| **Token bloat, disk spills & truncated middle diffs** | Strips ANSI and enforces a **shared `<= 8,800 B` UTF-8 inline cap** across `stdout + stderr + value` (full text kept in RAM `_last_out` / `_last_err`). `git_diff_summary()` uses `--numstat -z` directory grouping so **100% of modified code files** stay visible even on 140+ file diffs. |
| **Broken `.venv` imports & brittle edit schemas** | `run_checks(..., use_venv=True)` auto-detects and prepends the nearest project `.venv`; `venv_exec()` runs directly in the `.venv` Python binary. `apply_edits` accepts `old`/`new` aliases, auto-recovers indent/line drifts, and prints `±1` line context on duplicate matches. |
| **Multi-agent `/swarm` collisions & Terminal Sandbox blocks** | 16-session LRU pool with automatic concurrent worktree isolation (`wt_<name>`), plus a self-contained CLI bundled inside `~/.gemini/config/plugins/code-mode/cm_helpers.py` that runs inside Terminal Sandbox even when MCP is off. |

### Hybrid Execution Architecture

CodeModeAgy never replaces Antigravity's locally allowlisted `read_file` (**0 ms cloud review**, up to 800 lines / 46 KB). It pairs native fast reads with batched Python execution and a sandbox-safe CLI fallback:

```text
  1–2 known small files (<= 800 lines)      ──► Built-in read_file (parallel, 0 ms local allowlist)
  >= 2 searches / outlines / edits / checks ──► CodeModeAgy py_exec (1 MCP call, persistent RAM, auto .venv)
  Swarm parallel workers (share / branch)   ──► py_exec(session="<worker>", cwd="<worktree>") or auto-isolated wt_*
  Subagents / Terminal Sandbox (no MCP)     ──► python ~/.gemini/config/plugins/code-mode/cm_helpers.py <cmd>
  Long interactive shells / visuals / live  ──► Built-in run_command (background) / read_file (images) / live MCPs
```

### Runtime & Plugin Components

| Component | Path | Role |
|---|---|---|
| **MCP Stdio Server** | [server.py](server.py) | Thread-safe JSON-RPC 2.0 server (`cm_read` static read-only + `py_exec`/`py_reset`, plus `--readonly` / `--minimal` modes), 16-session LRU pool, concurrent Swarm isolation |
| **Persistent Worker** | [worker.py](worker.py) | Isolated per-session Python REPL, shared `8,800 B` inline budget (`_last_out`/`_last_err`), live hot-reload for local `.py` + `cm_helpers.py`, timeout stack capture |
| **18 Helpers + Sandbox CLI** | [cm_helpers.py](cm_helpers.py) | All preloaded helpers + self-contained CLI (`outline`, `search`, `slices`, `edits`, `checks`, `diff`), bundled into `~/.gemini/config/plugins/code-mode/` |
| **Startup Snapshot Hook** | [session_start.py](session_start.py) | Non-blocking `SessionStart` hook (`<= 1.5 KB`), Swarm worktree hint, `> 12 KB` rule warning, read-only eager-eviction check |
| **Routing Rules & Manifest** | [plugin/rules/AGENTS.md](plugin/rules/AGENTS.md) · [plugin/plugin.json](plugin/plugin.json) | Compact (`~3.3 KB`) hybrid routing rules for Eager, Lazy, Swarm workers, and Sandbox CLI |
| **Installer & Diagnostics** | [install_antigravity.py](install_antigravity.py) · [install.ps1](install.ps1) · [install.sh](install.sh) | Safe `--auto` / `--lazy` / `--eager` setup, plugin bundling, backups, and live `--doctor` check |

---

## Benchmarks

All numbers below were measured directly over live **MCP stdio JSON-RPC** on Windows 11 (median of 3 warm runs after warmup; zero synthetic extrapolation).

### 1. Real Production Monorepo Benchmark (100% Read-Only)

Measured on a real multi-language production workspace (`455` tracked files, top 10 `.luau` files totaling **`1,900.6 KB`**, **`147` modified files** / `+50,091 -14,944` lines, real project `.venv` with `PIL` + `anyio`):

| Real-World Scenario | Legacy Prototype | Early `0.x` | **CodeModeAgy `v1.0.1`** | `agy-fast v0.3.4` (Node) |
|---|---:|---:|---:|---:|
| **4-query search** (regex + count + fuzzy + `git status`) | `5,523.9 ms` *(47× slower)* | `806.1 ms` (`6,030 B`) | **`117.4 ms` (`4,571 B`)** *(29% faster, 46% fewer bytes)* | `164.9 ms` (`8,423 B`) |
| **Outline top 10 `.luau` files (`1.90 MB` real code)** | ❌ No | `71.9 ms` (`181` sym) | **`75.7 ms` (`7,477 B`)** *(**1.8× faster**)* | `136.3 ms` (`8,409 B`) |
| **Read 4 slices across 4 huge `.luau` files** | ❌ No | — | `19.1 ms` (`6,324 B`) | **`8.6 ms`** (`8,450 B`) |
| **147-file mega `git diff HEAD` (`+50K/-15K` lines)** | ❌ Spills | `175.9 ms` (`43/144` files) | **`473.0 ms` (`144/144` = 100%)**<br>**`355.8 ms` (`stat_only`, 100%)** | `411.1 ms` (**`5/144`** files) |
| **Import `PIL, anyio` inside project `.venv`** | ❌ Fail | ❌ Fail | **✅ PASS (`272.4 ms` auto-`.venv` / `321.2 ms` `venv_exec`)** | ❌ Fail |
| **`SessionStart` hook (`195` dirty entries + eager-risk check)** | ❌ No | `163.2 ms` (`1,500 B`) | `165.4 ms` (`1,500 B`) | **`150.1 ms`** (`1,490 B`) |
| **Dry-run edit on `417 KB` Luau + duplicate-match diagnostics** | ❌ No | No context | **`56.6 ms`** dry-run / **`51.4 ms`** inline `±1` ctx + `best_effort` tip | No context |

### 2. Reproducible 4-Way Synthetic Benchmark

Measured on a clean synthetic repo (`155` source files + `600` `.gitignore`d noise files + `28 KB` `package-lock.json` diff + isolated `.venv`):

| Synthetic Scenario | Legacy Prototype | Early `0.x` | **CodeModeAgy `v1.0.1`** | `agy-fast v0.3.4` (Node) |
|---|---:|---:|---:|---:|
| **Tool schema per LLM turn** | 2 / `1,241 B` | 2 / `1,438 B` | **3 / `2,673 B`** (`cm_read` `1,065 B`, `py_exec` `1,140 B`, `py_reset` `468 B`; `--readonly` `1,065 B`) | 5 / `5,222 B` *(~2× larger)* |
| **MCP Cold Start (`initialize` + `tools/list`)** | `113.5 ms` | `115.6 ms` | **`83.7 ms`** | `78.4 ms` |
| **4-query search (600 `.gitignore`d noise files)** | `133.0 ms` *(❌ leaks noise)* | `92.0 ms` *(✅ clean)* | **`81.4 ms`** *(✅ clean)* | `73.7 ms` *(✅ clean)* |
| **5-file 10-hunk atomic edit + inline `verify`** | ❌ Unsafe | `103.9 ms` | **`97.8 ms`** *(34% faster)* | `149.1 ms` |
| **Indent-shifted edit auto-recovery + `undo_edits()`** | ❌ No | ❌ No | **✅ Yes (`8.5 ms`)** | ❌ No |
| **4 concurrent checks (3 pass + 1 ANSI fail)** | `1,289.1 ms` *(serial)* | `392.3 ms` | **`394.4 ms`** *(3.27× speedup)* | `412.1 ms` |
| **Dual 8 KB `stdout` + 8 KB `stderr` inline bytes** | `16,023 B` *(❌ spills)* | `16,023 B` *(❌ spills)* | **`8,637 B`** *(✅ 0 spill)* | N/A |
| **Reset RAM + run fresh code** | 2 MCP calls | 2 MCP calls | **1 MCP call (`reset=True`)** | N/A |

### 3. Live A/B Agent Transcript Benchmark (`flash-lite` vs `flash` — 12 Runs)

Measured from exact Antigravity `transcript_full.jsonl` telemetry across 3 end-to-end tasks (multi-search on a 3,247-line file, 147-file mega-diff + signatures, 3-file edit + `.venv` verification):

| Model Tier | Mode | Accuracy | Tool Calls | Tool Errors | Wall Time | Tool Payload | Recommended Mode |
|---|---|---:|---:|---:|---:|---:|---|
| **`gemini-3.5-flash-lite`** | Baseline vs **CodeMode** | 100% vs 77.1% *(shortcut risk on `py_exec`)* | 24 → **7 (-71%)** | 9 → **0** | 86s → **35s (2.46×)** | 28 KB → **13.7 KB (-52%)** | **`--readonly` (`cm_read`)** |
| **`gemini-4-hydrogen` (`flash`)** | Baseline vs **CodeMode** | **100.0%** vs **100.0%** | 21 → **16 (-24%)** | **0** → **0** | 83s → **82s** (*T1 -33%*) | 128 KB → **70 KB (-45%)** | **`--split` (`cm_read` + `py_exec`)** |

### 4. Flagship 2-Project Full-Lifecycle A/B Benchmark (`gemini-4-neon-xhigh`)

End-to-end controlled A/B build of **2 complete zero-dependency multi-module projects** (`TaskFlow` Python 3.12 — 8 modules, Kanban/Rules/HTTP API/CLI + v1→v2 schema migration, subtasks, epic rollup, rate-limited webhooks; and `LedgerLite` Node.js 24 ESM — 10 files, double-entry ledger, banker's rounding `Money`/FX, budgets, invoices, SHA-256 NDJSON journal + idempotent CSV importer, recurring schedules, FX revaluation, compaction). Each project ran **2 sequential stages** (Stage 1 greenfield build → Stage 2 cross-cutting v2 feature upgrade) inside isolated subagents (`Baseline`: built-in tools only with native parallel calls enabled; `CodeModeAgy v1.0.1`: built-in `read_file` + `code-mode` MCP). Every metric below was parsed directly from Antigravity's `transcript_full.jsonl` logs and verified against SHA-256-locked automated test suites (**100% pass, 26/26 suites, 0 tool errors on both arms**).

| Combined 2-Project Metric (`P1 + P2`, ~3,500–3,700 LOC) | Baseline (Built-in) | **CodeModeAgy `v1.0.1`** | Delta |
|---|---:|---:|---:|
| **Test Pass Rate / Tool Errors** | `100%` (26/26) · `0` err | **`100%` (26/26) · `0` err** | Parity |
| **Active Wall-Clock Time** | `1,052.0 s` *(17m 32s)* | **`886.0 s`** *(14m 46s)* | **`-166.0 s` (`-15.8%`, `1.19×`)** |
| **LLM Turns** | `29` | **`20`** | **`-9` (`-31.0%`)** |
| **Work Tool Calls** *(excl. subagent report)* | `50` *(54 total)* | **`16`** *(20 total)* | **`-34` (`-68.0%`)** |
| **Fresh Input Tokens (`input_tokens`)** | `195,125` | **`177,710`** | **`-17,415` (`-8.9%`)** |
| **Cached Prompt Tokens (`cache_read_tokens`)** | `1,570,942` | **`988,296`** | **`-582,646` (`-37.1%`)** |
| **Output Tokens (`output_tokens`, thinking + code)** | `108,192` | **`93,951`** | **`-14,241` (`-13.2%`)** |
| **Total Tokens Processed (`in + cache + out`)** | `1,874,259` | **`1,259,957`** | **`-614,302` (`-32.8%`)** |
| **Effective Input (`fresh + 0.1×cache`)** | `352,219` | **`276,540`** | **`-75,679` (`-21.5%`)** |
| **Blended Quota Units (`1×in + 0.1×cache + 4×out`)** | `784,987` | **`652,344`** | **`-132,643` (`-16.9%`)** |
| **Ref. API-Equivalent Cost** *($1.25 / $0.125 / $10 per 1M)* | `$1.522` | **`$1.285`** | **`-$0.237` (`-15.6%`)** |

<details>
<summary><b>Per-project & per-stage breakdown (Stage 1 greenfield vs Stage 2 cross-cutting upgrade)</b></summary>

| Run | Stage | Wall (s) | Turns | Work Calls | Fresh In | Cache Read | Output Tok | Billable Eq |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **P1 Python (`TaskFlow`)** — Baseline | Stage 1 (Greenfield) | `295.0` | `8` | `14` | `65,475` | `315,228` | `33,951` | `232,802` |
| **P1 Python (`TaskFlow`)** — Baseline | Stage 2 (v2 Upgrade) | `169.0` | `6` | `11` | `31,295` | `432,441` | `20,078` | `154,851` |
| **P1 Python (`TaskFlow`)** — **CodeMode** | Stage 1 (Greenfield) | **`217.0`** | **`5`** | **`4`** | **`58,146`** | **`152,135`** | **`28,335`** | **`186,700`** |
| **P1 Python (`TaskFlow`)** — **CodeMode** | Stage 2 (v2 Upgrade) | **`142.0`** | **`5`** | **`4`** | **`30,120`** | **`330,031`** | **`18,839`** | **`138,479`** |
| **P2 Node.js (`LedgerLite`)** — Baseline | Stage 1 (Greenfield) | `369.0` | `9` | `15` | `69,508` | `371,256` | `39,046` | `262,818` |
| **P2 Node.js (`LedgerLite`)** — Baseline | Stage 2 (v2 Upgrade) | `219.0` | `6` | `10` | `28,847` | `452,017` | `15,117` | `134,517` |
| **P2 Node.js (`LedgerLite`)** — **CodeMode** | Stage 1 (Greenfield) | **`289.0`** | **`5`** | **`4`** | **`62,652`** | **`160,624`** | **`31,762`** | **`205,762`** |
| **P2 Node.js (`LedgerLite`)** — **CodeMode** | Stage 2 (v2 Upgrade) | `238.0`\* | **`5`** | **`4`** | **`26,792`** | **`345,506`** | **`15,015`** | **`121,403`** |

- **Why output tokens also fell (`-13.2%`):** Batching all `8–9` created files (and `6–8` edited files across `12–20` hunks) plus inline `verify` into a single `py_exec` call eliminated 9 intermediate orchestration turns and their reasoning overhead.
- **Why cache replay dropped `-37.1%` (`-582,646` tokens):** Every extra turn at `55k–85k` context replays the full history; cutting 9 turns avoids ~600k cached input tokens, compounding further on `> 150k` sessions.
- **\*Honest note on P2 Stage 2 wall time (`238s` vs `219s`):** CodeMode used fewer turns (`5` vs `6`), fewer work calls (`4` vs `10`), and `-9.7%` less billable quota (`121k` vs `134k`), but hit `+35s` higher LLM cloud queue latency on identical non-MCP steps (`read_file`: `49s` vs `34s`; `send_message`: `26s` vs `15s`). Also note Stage 2 ran immediately inside the warm Stage 1 session where Baseline already held its files in context; on cold unfamiliar multi-hundred-file repos (Benchmark #3 above), tool-payload reduction reaches **`-45%` to `-52%`**.

</details>

<details>
<summary><b>Fixed prompt overhead breakdown</b></summary>

- Compact split MCP schemas: **`2,673 B` total** (`cm_read` `1,065 B`, `py_exec` `1,140 B`, `py_reset` `468 B` — every tool stays under Antigravity's `1,280 B` per-tool eager budget; in `lazy` mode, **0 B** eager budget is consumed).
- `plugin/rules/AGENTS.md`: **`~3.3 KB`** (concise routing table + signatures, well under Antigravity's `12 KB` rule cap).
- `SessionStart` workspace snapshot: **`<= 1.5 KB`** (injected once per session).

</details>

---

## The 3 MCP Tools & 18 Preloaded Helpers

| Task | Preferred Tool | Why |
|---|---|---|
| **Read `1–2` small files (`<= 800` lines) or known line ranges** | Built-in `read_file` (parallel) | Locally allowlisted (**0 ms cloud review**, 46 KB inline) |
| **`>= 2` searches, outlines, slices, or fair-quota `git diff`** | **`cm_read`** (`readOnlyHint: true`, zero exec) | Static flat JSON schema; Plan Mode, auto-allow & small-model safe |
| **`>= 2` hunks/files in one turn, or edit + inline `verify`** | `py_exec`: `apply_edits`, `undo_edits` | Forgiving `old`/`new`, atomic or `best_effort=True`, indent auto-recovery |
| **`>= 2` independent build/lint/test commands or `.venv` scripts** | `py_exec`: `run_checks`, `use_venv`, `venv_exec` | Concurrent pool, auto-activates nearest `.venv`, kills process trees on timeout |
| **Clear stale RAM + run new task in 1 turn** | `py_exec(..., reset=True)` (or `py_reset`) | Drops stale globals without spending an extra round-trip |

### Preloaded Helper Highlights

1. **Search & Fair-Quota Git (`batch_search`, `grep`, `find_files`, `fuzzy_files`, `git`, `git_diff_summary`)**
   - Uses `rg --hidden` + `git ls-files -co --exclude-standard -z` with pure-Python fallback so `.gitignore` rules are always respected identically across OSes.
   - `git()` enforces a strict read-only subcommand allowlist and hardened flags (`-c core.fsmonitor=false`, `GIT_OPTIONAL_LOCKS=0`).
   - `git_diff_summary(rev="HEAD", paths=None, max_bytes=7800, stat_only=False)` scans `--numstat -z`, groups paths by directory on large diffs (`> 25` files), skips diffing bulky lockfiles (`package-lock.json`, `*.lock`, `*.min.js`, `_audit_snapshot/*`), and water-fills remaining byte budget fairly across code files.
2. **AST & Multi-Language Outlines + Slices (`outline`, `read_slices`)**
   - Real Python `ast` parsing for `.py`, plus lightweight lexical outliners for TypeScript/JavaScript, Vue/Svelte/HTML, CSS/SCSS, Luau/Lua, Go, Rust, C/C++/C#/Java, GDScript, Shell/PowerShell, Markdown, JSON/YAML/TOML.
3. **Forgiving Atomic Multi-File Edits & Undo (`apply_edits`, `undo_edits`)**
   - Accepts natural LLM shapes: flat `{"path": "a.py", "old": "...", "new": "..."}`, multi-hunk `hunks`/`edits`/`changes`, `target`/`old`/`old_str`/`search`, `replacement`/`new`/`new_str`/`replace`, `(old, new)` tuples, or `{path: hunks}` dicts.
   - Atomic RAM pre-validation (0 files modified on error) or `best_effort=True`; preserves CRLF/LF + UTF-8 BOM + permissions; auto-recovers `<= 50`-line drifts and shifted indentation; prints inline `±1` line context on duplicate matches; reverts instantly via `undo_edits()`.
4. **Concurrent Checks & Project `.venv` Awareness (`run_checks`, `use_venv`, `venv_exec`)**
   - `run_checks(..., use_venv=True)` automatically discovers the nearest `.venv`/`venv`, prepends its `Scripts`/`bin` folder to `PATH` (including unwrapped direct binaries on Windows), strips ANSI, and kills full process trees (`taskkill /F /T` / `os.killpg`) on timeout.
   - `use_venv(path)` activates `PATH`/`VIRTUAL_ENV` and checks Python minor compatibility before adding `site-packages`; `venv_exec(code, venv=...)` executes directly inside the `.venv` Python binary (safe for C-extensions across Python versions).
5. **Persistent RAM, Live Hot-Reload & Zero-Spill Budget (`state`, `grep_out`, `read_json`, `tree`, `strip_ansi`)**
   - Variables, parsed JSON, and imports persist across calls; edited local `.py` modules **and `cm_helpers.py` itself** hot-reload automatically without wiping session RAM.
   - Shared `8,800 B` UTF-8 inline cap across `stdout + stderr + value` guarantees 0 disk spills while keeping full untruncated logs in `_last_out` / `_last_err` (filterable via `grep_out(...)`).

<details>
<summary><b>Example <code>py_exec</code> snippets</b></summary>

**1. Batched search + fair-quota diff in 1 call:**
```python
print(batch_search([
    {"type": "regex", "pattern": r"def\s+handle_", "file_type": "py", "output_mode": "files_with_matches"},
    {"type": "fuzzy", "pattern": "AuthService"},
    {"type": "git", "pattern": "status --short"},
]))
print(git_diff_summary("HEAD", stat_only=True))
```

**2. Atomic multi-file edit + inline verification in 1 call:**
```python
print(apply_edits([
    {"path": "src/a.py", "old": "TIMEOUT = 30", "new": "TIMEOUT = 60"},
    {"path": "src/b.py", "hunks": [("old_fn()", "new_fn()")], "start_line": 10, "end_line": 35},
], verify="pytest -q"))
```

**3. Run project `.venv` checks + isolated `.venv` snippet in 1 call:**
```python
print(venv_exec("import PIL, anyio; print(PIL.__version__)"))
print(run_checks(["pytest -q", "ruff check ."]))
```

</details>

---

## Swarm & Terminal Sandbox CLI

`CodeModeAgy v1.0.1` is built for parallel **Antigravity `/swarm`** sessions and strict **Terminal Sandbox** environments:

1. **16-Session Concurrent Pool with Safe LRU Eviction (`server.py`):** Up to 16 parallel worker sessions run concurrently on separate threads and isolated Python subprocesses. When full, the oldest idle session is evicted automatically instead of failing with `Too many active sessions`.
2. **Automatic Collision Isolation on `default`:** Even if two Swarm workers forget to pass `session="<worker-name>"` and invoke `py_exec` simultaneously from two different worktrees, `server.py` detects the live collision and auto-routes the second worker into a deterministic `wt_<worktree>` session — zero blocking, zero cross-worktree `cwd`/RAM corruption.
3. **Automatic Swarm Worktree Hints (`session_start.py`):** Detects git worktrees (`.git` pointer file) and injects `Swarm worktree: <name> (pass session='<name>' + cwd on py_exec for parallel isolation)` into `[code-mode startup snapshot]`.
4. **Self-Contained Plugin Sandbox CLI (`~/.gemini/config/plugins/code-mode/cm_helpers.py`):** `--write` bundles `cm_helpers.py` and `session_start.py` directly inside Antigravity's official plugin directory so Swarm subagents and sandboxed `run_command` shells can execute all core tools even if MCP is disabled or evicted:

```bash
# Symbol outlines
python ~/.gemini/config/plugins/code-mode/cm_helpers.py outline src/app.py src/service.ts

# Batched search (supports --cwd and --stdin to avoid shell quoting issues)
echo '[{"type":"text","pattern":"TODO"}]' | python ~/.gemini/config/plugins/code-mode/cm_helpers.py --cwd /repo search --stdin

# Targeted line slices (JSON or shorthand path:start-end)
python ~/.gemini/config/plugins/code-mode/cm_helpers.py --cwd /repo slices src/app.py:1-40,120-150

# Atomic multi-file edits from stdin
cat edits.json | python ~/.gemini/config/plugins/code-mode/cm_helpers.py --cwd /repo edits --stdin --best-effort --verify "pytest -q"

# Concurrent checks (auto-activates nearest .venv)
python ~/.gemini/config/plugins/code-mode/cm_helpers.py --cwd /repo checks "pytest -q" "ruff check ."

# Fair-quota git diff summary
python ~/.gemini/config/plugins/code-mode/cm_helpers.py --cwd /repo diff HEAD --stat-only
```

---

## Day-to-Day CLI Reference & Configuration

| Task | Command |
|---|---|
| **Install / update (default: `--split` + safe `--auto`)** | `python install_antigravity.py --write --auto` |
| **Hard Read-Only mode (expose ONLY static `cm_read`, hide `py_exec`)** | `python install_antigravity.py --write --readonly` |
| **Minimal 2-tool mode (expose only `py_exec` + `py_reset`)** | `python install_antigravity.py --write --minimal` |
| **Switch to Lazy mode (immune to eager eviction)** | `python install_antigravity.py --write --lazy` |
| **Switch to Eager mode (direct `mcp_code-mode_py_exec`)** | `python install_antigravity.py --write --eager` |
| **Full health check (schema size, sandbox CLI, conflicts, live RPC)** | `python install_antigravity.py --doctor` |
| **Dry run (preview JSON snippet without writing)** | `python install_antigravity.py` |
| **Clean uninstall (backs up config & plugin first)** | `python install_antigravity.py --uninstall` |

### Safe `--auto` Eager/Lazy Mode (`tool py_exec is not enabled` Prevention)

Antigravity enforces a shared token budget (`customization_budget`) across skills, subagents, and eager MCP schemas. When exceeded, Antigravity **evicts** eager tools (`tool py_exec is not enabled for server code-mode`) while keeping lazy tools active.

- **Install-time auto-selection (`--auto`, default):** Scans global + enabled plugin MCP configs. Chooses **`eager`** on light setups (`< 8` MCP servers, no `agy-fast`, `< 4` other eager tools) and **`lazy`** on heavy setups (`>= 8` MCP servers, `agy-fast` enabled, or `>= 4` other eager tools). Because `py_exec` has a **100% flat schema (`code: string`)**, Lazy mode via `call_mcp_tool` has **zero nested-JSON argument corruption** and consumes **0 B** of eager budget.
- **Session-start read-only monitor (`< 3 ms`):** Never silently edits `mcp_config.json`. If `py_exec` is still `eager` after you later install more MCP servers, `[code-mode startup snapshot]` emits a single `[code-mode eager-risk]` notice reminding you to run `python install_antigravity.py --write --auto`.

<details>
<summary><b>Environment variables</b></summary>

| Environment Variable | Values / Default | Purpose |
|---|---|---|
| `CODEMODE_MODE` | `split` (default) \| `readonly` \| `minimal` | Selects server toolset: 3-tool auto split-privilege (`cm_read` + `py_exec` + `py_reset`), hard read-only (`cm_read` only), or 2-tool minimal |
| `CODEMODE_TOOL_LOADING` | `auto` (default) \| `eager` \| `lazy` | Overrides tool loading mode during `install_antigravity.py --write` |
| `CODE_MODE_ALLOW_OUTSIDE_CWD` | `0` (default) \| `1` | Allows `apply_edits` to write outside `cwd` (blocked by default, including symlink escapes & `.git`) |
| `PYTHONUTF8` | `1` (set automatically in workers) | Ensures consistent UTF-8 I/O on Windows consoles & pipes |

</details>

---

## Policy Compliance & Safety

- **Official interfaces only:** Uses standard Antigravity extension surfaces (`mcp_config.json`, `plugin.json`, `hooks.json`, `rules/AGENTS.md`) and standard MCP stdio JSON-RPC `2025-06-18`. Zero client binary patching or safety-check bypassing.
- **Workspace write boundary & `.git` guard:** `apply_edits` enforces writes inside `cwd` by default (resolving symlinks and blocking `../`, outside absolute paths, and both `.git/` directories and `.git` worktree pointer files).
- **Hardened read-only `git`:** `git()` and `git_diff_summary()` allow only read-only subcommands with `GIT_OPTIONAL_LOCKS=0`, `-c core.fsmonitor=false`, `-c protocol.ext.allow=never`, and reject option injection.
- **100% local & zero dependencies:** Zero `pip` packages, zero telemetry, zero background network auto-updates, zero data sent to external servers, and zero per-step blocking hooks (`SessionStart` fails open cleanly).

---

## FAQ

<details>
<summary><b>Architectural Trade-offs: How does <code>cm_read + py_exec</code> compare to pure static multi-tool servers?</b></summary>

- **Read-only operations (`cm_read`)** use a static, zero-exec flat JSON schema (`readOnlyHint: true`) — so hosts can auto-allow read calls while prompting on `py_exec`, small models do not need to write Python for exploration, and `--readonly` locks the server to strict read-only at the MCP layer.
- **Write/compute operations (`py_exec`)** share one Python execution boundary rather than separating `apply_edits` and `run_checks` into separate host-governed tools. If your policy requires native per-hunk UI accept/reject cards or separate host approval between file edits and shell commands, run `CodeModeAgy` with `--readonly` so all edits stay on Antigravity's native `edit_file` and shell commands stay on `run_command`.

</details>

<details>
<summary><b>Why 3 tools (<code>cm_read</code> + <code>py_exec</code> + <code>py_reset</code>) instead of 5+ separate MCP tools?</b></summary>

Exposing 18 composable helpers inside a persistent Python session cuts per-turn MCP schema overhead by **~4×** (`1,317 B` vs `5,222 B`), keeps `py_exec` under Antigravity's `1,280 B` per-tool eager cap, avoids nested-JSON argument corruption in Lazy mode, and lets the agent combine search + AST parsing + data transformation + atomic edits + verification in a single round-trip while keeping intermediate results in RAM.

</details>

<details>
<summary><b>Why did Antigravity report <code>tool py_exec is not enabled for server code-mode</code>?</b></summary>

When many MCP servers and skills are active simultaneously (or when `agy-fast` is enabled alongside `code-mode`), Antigravity's `customization_budget` evicts eager MCP tools instead of demoting them to lazy. Fix it permanently in 1 command:

```bash
python install_antigravity.py --write --auto   # or --lazy
```
Then open a **New Chat**.

</details>

<details>
<summary><b>Should I run <code>CodeModeAgy</code> and <code>agy-fast</code> at the same time?</b></summary>

No — running both simultaneously doubles eager-budget pressure, triggers duplicate `SessionStart` hooks, and injects competing `AGENTS.md` routing rules. Pick one for daily work; if you ever need both installed, disable one plugin or switch `CodeModeAgy` to `--lazy`.

</details>

<details>
<summary><b>Does <code>CodeModeAgy</code> replace built-in <code>read_file</code> or <code>edit_file</code>?</b></summary>

No — it complements them. Built-in `read_file` hits Antigravity's local 0 ms allowlist, so `AGENTS.md` keeps `1–2` small file reads (`<= 800` lines) and image inspections on native `read_file`, while routing batched searches, large-file outlines, multi-file edits + `verify`, concurrent `.venv` checks, and stateful analysis to `py_exec`.

</details>

<details>
<summary><b>How do parallel <code>/swarm</code> workers stay isolated?</b></summary>

Each worker passes `session="<worker-name>"` (hinted automatically by `SessionStart` for git worktrees) and its own `cwd` — running concurrently in separate Python processes (up to 16 LRU-evicted sessions). Even if two workers accidentally share `default` across different worktrees at the same instant, `server.py` auto-isolates the colliding worktree into `wt_<name>`. Workers should use `reset=True` on `py_exec` (or `py_reset(session="<name>")`) rather than `session="*"`.

</details>

---

## Development & Verification

```bash
# Run full 32-group MCP JSON-RPC, Swarm, .venv, diff & sandbox CLI test suite
python -u test_client.py

# Verify local installation, schema budget, sandbox CLI & live handshake
python -u install_antigravity.py --doctor
```

GitHub Actions CI validates every push across a **6-job matrix** (`ubuntu-latest`, `macos-latest`, `windows-latest` × Python `3.10` & `3.12`), running both `test_client.py` and `install_antigravity.py --write && --doctor`.

## License

MIT License — see [LICENSE](LICENSE).
