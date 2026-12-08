<div align="center">

# ⚡ CodeModeAgy

**Zero-Dependency Persistent Python REPL, MemIR v1.1 RepoMap & Swarm Engine for Google Antigravity**

[![CI](https://github.com/chilamotskibidisahur/CodeModeAgy/actions/workflows/ci.yml/badge.svg)](https://github.com/chilamotskibidisahur/CodeModeAgy/actions/workflows/ci.yml)
[![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-3776AB?logo=python&logoColor=white)](#quick-start)
[![Version 1.1.2](https://img.shields.io/badge/version-1.1.2-2ea44f)](#the-3-mcp-tools--26-preloaded-helpers)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-zero-38BDF8)](#policy-compliance--safety)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

English · [Tiếng Việt](README.vi.md) · [Quick Start](#quick-start) · [How It Works](#how-it-works) · [Benchmarks](#benchmarks) · [Tools & Helpers](#the-3-mcp-tools--26-preloaded-helpers) · [MemIR v1.1](#memir-v11--dual-use-project-ir--repomap) · [Swarm & Sandbox CLI](#swarm--terminal-sandbox-cli) · [Safety](#policy-compliance--safety) · [FAQ](#faq)

</div>

---

**CodeModeAgy** is a zero-dependency, policy-compliant local [MCP](https://modelcontextprotocol.io/) server and Antigravity plugin for **Google Antigravity** (Desktop 2.0, IDE, and CLI `agy`) — and any standard MCP stdio host. `v1.1.2` combines an **Auto Split-Privilege Architecture** (**3 ultra-compact flat-schema tools, `2,779 B` total — ~1.9× smaller than 5-tool plugins**) with the built-in **MemIR v1.1 Dual-Use Project IR & RepoMap engine**: a **static zero-exec read-only tool `cm_read`** (`1,171 B`, `readOnlyHint: true`, safe for Plan Mode, auto-allow rules, and small models) for pure-ASCII call-trees, exact caller lookup, handoff packs, symbol slices, batched searches, and fair-quota diffs, paired with a persistent Python REPL (`py_exec` `1,140 B` + `py_reset` `468 B`) packing **26 preloaded helpers**, selective code translators, a 16-session `/swarm` isolation pool, a sub-200 ms `SessionStart` hook, and a self-contained plugin CLI for sandboxed terminals — without patching client binaries or bypassing Antigravity's built-in safety evaluations.

| Flagship 2-Project A/B Build | MemIR v1.1 Monorepo Map (306 Files) | Auto Split-Privilege Schema | Spills & Client Intrusion |
| :---: | :---: | :---: | :---: |
| **`-31.0%` turns · `-68.0%` work calls**<br>**`-37.1%` cache · `-13.2%` out · `-15.8%` time** | **`-42.1%` quota · `-77.8%` work calls**<br>**`1,283.7×`** compression (`10.77 MB → 8.59 KB`) | **`3` tools / `2,779 B`**<br>`cm_read` `1,171 B` (read-only) · `py_exec` `1,140 B` | **`0` disk spills**<br>`<= 8,800 B` shared UTF-8 cap · Zero patching |

---

## Quick Start

**Requirements:** Python `>= 3.8` (no `pip install` needed — 100% Python standard library).  
**Optional:** [ripgrep (`rg`)](https://github.com/BurntSushi/ripgrep) for faster code search (automatically falls back to `.gitignore`-aware pure Python when absent).

### One-Command Install (Recommended)

Clones/updates `CodeModeAgy`, registers the MCP server in `~/.gemini/config/mcp_config.json` using **safe `--auto` mode**, bundles the self-contained plugin (`AGENTS.md`, `hooks.json`, `cm_helpers.py`, `session_start.py`, and `memir/`) into `~/.gemini/config/plugins/code-mode`, and runs `--doctor` live verification:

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
Add `server.py` (full CodeModeAgy + MemIR) or `memir/server.py` (standalone 2-tool `ir_read` + `ir_write`, `1,951 B` total) directly to any standard MCP stdio configuration (zero host-specific dependencies):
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

| Bottleneck in Real Coding Sessions | How CodeModeAgy (`v1.1.2`) Eliminates It |
|---|---|
| **Serial cloud safety reviews & fragmented calls** | Consolidates `>= 2` searches, outlines, multi-file edits + `verify`, or up to 12 concurrent checks into **1 `cm_read` / `py_exec` call** (cutting `N` serial reviews down to `1`). |
| **Blind exploration & handoffs on large repos** | Built-in **MemIR v1.1** (`cm_read(op="map")`) renders a pure-ASCII call-graph & topology map (`<= 8.8 KB`, `141.5 ms` warm on 306 files), pinpoints exact `callers:<sym>` lines, and packs `handoff:<task>` bundles (`!RULE`/`!BUG` + inline short bodies) for subagents or post-`/compact` recovery. |
| **Cold-start repo exploration** | Non-blocking `SessionStart` hook (`<= 1.5 KB`, `~165–190 ms`) injects git status, manifest summary, 2-level tree, Swarm worktree hint, oversized-rule alerts, and read-only eager-risk warnings once per session. |
| **Token bloat, disk spills & truncated middle diffs** | Strips ANSI and enforces a **shared `<= 8,800 B` UTF-8 inline cap** across `stdout + stderr + value` (full text kept in RAM `_last_out` / `_last_err`). `git_diff_summary()` uses `--numstat -z` directory grouping so **100% of modified code files** stay visible even on 140+ file diffs. |
| **Broken `.venv` imports & brittle edit schemas** | `run_checks(..., use_venv=True)` auto-detects and prepends the nearest project `.venv`; `venv_exec()` runs directly in the `.venv` Python binary. `apply_edits` accepts `old`/`new` aliases, auto-recovers indent/line drifts, and prints `±1` line context on duplicate matches. |
| **Multi-agent `/swarm` collisions & Terminal Sandbox blocks** | 16-session LRU pool with automatic concurrent worktree isolation (`wt_<name>`), plus a self-contained CLI (`cm_helpers.py` + `memir/`) bundled inside `~/.gemini/config/plugins/code-mode/` that runs inside Terminal Sandbox even when MCP is off. |

### Hybrid Execution Architecture

CodeModeAgy never replaces Antigravity's locally allowlisted `read_file` (**0 ms cloud review**, up to 800 lines / 46 KB). It pairs native fast reads with static read-only MemIR/batch exploration, persistent Python execution, and a sandbox-safe CLI fallback:

```text
  1–2 known small files (<= 800 lines)          ──► Built-in read_file (parallel, 0 ms local allowlist)
  Medium/large repos (>= 15 files) / handoffs   ──► cm_read(op="map", ...) (static read-only MemIR ASCII call-tree)
  >= 2 searches / outlines / slices / diffs     ──► cm_read(op="search"|"outline"|"slices"|"diff") (zero exec)
  >= 2 edits + verify / .venv checks / RAM work ──► py_exec (26 helpers, persistent RAM, auto .venv)
  Swarm parallel workers (share / branch)       ──► py_exec(session="<worker>", cwd="<worktree>") or auto wt_*
  Subagents / Terminal Sandbox (no MCP)         ──► python ~/.gemini/config/plugins/code-mode/cm_helpers.py <cmd>
  Long interactive shells / visuals / live MCPs ──► Built-in run_command (background) / read_file (images) / live MCPs
```

### Runtime & Plugin Components

| Component | Path | Role |
|---|---|---|
| **MCP Stdio Server** | [server.py](server.py) | Thread-safe JSON-RPC 2.0 server (`cm_read` static read-only + `py_exec`/`py_reset`, plus `--readonly` / `--minimal` modes), 16-session LRU pool, concurrent Swarm isolation |
| **MemIR v1.1 Engine** | [memir/](memir/) · [memir/server.py](memir/server.py) | Zero-dep Tokenizer-Native ASCII Project IR, call-graph, `.memir/` hash cache & session memory, `pack_handoff`, selective translators (`data_api`, `scene_ci`), CLI & standalone `ir_read`/`ir_write` MCP |
| **Persistent Worker** | [worker.py](worker.py) | Isolated per-session Python REPL, shared `8,800 B` inline budget (`_last_out`/`_last_err`), live hot-reload for local `.py` + `cm_helpers.py`, timeout stack capture |
| **26 Helpers + Sandbox CLI** | [cm_helpers.py](cm_helpers.py) | All 26 preloaded helpers + self-contained CLI (`map`, `outline`, `search`, `slices`, `edits`, `checks`, `diff`), bundled into `~/.gemini/config/plugins/code-mode/` |
| **Startup Snapshot Hook** | [session_start.py](session_start.py) | Non-blocking `SessionStart` hook (`<= 1.5 KB`), Swarm worktree hint, `> 12 KB` rule warning, read-only eager-eviction check |
| **Routing Rules & Manifest** | [plugin/rules/AGENTS.md](plugin/rules/AGENTS.md) · [plugin/plugin.json](plugin/plugin.json) | Compact (`~5.7 KB`, `< 12 KB` cap) hybrid routing rules for Eager, Lazy, MemIR thresholds, Swarm workers, and Sandbox CLI |
| **Installer & Diagnostics** | [install_antigravity.py](install_antigravity.py) · [install.ps1](install.ps1) · [install.sh](install.sh) | Safe `--auto` / `--lazy` / `--eager` setup, plugin + `memir/` bundling, backups, and live `--doctor` check |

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
| **Tool schema per LLM turn** | 2 / `1,241 B` | 2 / `1,438 B` | **3 / `2,779 B`** (`cm_read` `1,171 B`, `py_exec` `1,140 B`, `py_reset` `468 B`; `--readonly` `1,171 B`) | 5 / `5,222 B` *(~1.9× larger)* |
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

### 5. Unified MemIR v1.1 + RepoMap Benchmarks (Real Repos, Gemini Tokenizer & Live Agents)

#### 5a. Multi-Repo Extraction Speed & Zero-Spill Compression (`benchmarks/bench_memir.py`)

Measured directly across 4 real multi-language repositories (100% Python stdlib, `.gitignore`-aware, `<= 8,800 B` UTF-8 cap):

| Repository | Scale (Files / Syms / Edges / Raw) | Cold Scan | Warm (RAM) | LOD 0 Output | Compression | Bytes vs Unicode |
|---|---|---:|---:|---:|---:|---:|
| **CodeModeAgy** *(Python)* | `23` files · `296` syms · `467` edges · `454.6 KB` | `485.7 ms` | `91.9 ms` | **`8,641 B`** *(0 spill)* | **`53.9×`** | `-6.2%` |
| **TaskFlow API** *(Python)* | `10` files · `89` syms · `213` edges · `74.5 KB` | `172.3 ms` | `81.8 ms` | **`8,623 B`** *(0 spill)* | **`8.8×`** | `-5.5%` |
| **LedgerLite** *(Node.js ESM)* | `11` files · `70` syms · `64` edges · `69.7 KB` | `96.4 ms` | `77.0 ms` | **`6,980 B`** *(0 spill)* | **`10.2×`** | `-10.4%` |
| **Production Monorepo** *(Luau)* | **`306` files · `5,619` syms · `13,072+` edges · `10.77 MB`** | **`973.8 ms`** *(2.23× vs v1.0)* | **`141.5 ms`** *(2.75× vs v1.0)* | **`8,588 B`** *(0 spill)* | **`1,283.7×`** | `-9.1%` |

#### 5b. 306-File (`10.77 MB`) Monorepo 4-Way Live Agent Benchmark (`gemini-4-hydrogen-tiered-high`)

Cold architecture impact & exact call-site audit on the 306-file monorepo across 4 isolated subagent arms (**100% verified accuracy on all 4 arms**, parsed directly from `transcript_full.jsonl`):

| Arm (306-File, `10.77 MB` Monorepo) | Turns | Work Calls | Fresh In | Cache Read | Output Tok | Total Tokens | Billable Eq (`1x+0.1x+4x`) | Tool Payload |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Arm 1 — Baseline** (`read_file` + `Select-String`) | `7` | `9` | `39,815` | `154,169` | `4,738` | `198,722` | `74,184` | `26,208 B` |
| **Arm 2 — Unicode Box-Tree** (`8.8 KB` flat truncation) | `9` | `14` | `78,876` | `162,854` | `3,999` | `245,729` | `111,157` | `40,587 B` |
| **Arm 3 — MemIR v1.0** *(early map without inline handoff)* | `9` | `13` | `41,858` | `193,350` | `4,020` | `239,228` | `77,273` | `41,317 B` |
| **Arm 4 — MemIR v1.1** (`handoff` inline + `callers:`) | **`4` (`-42.9%`)** | **`2` (`-77.8%`)** | **`27,207` (`-31.7%`)** | **`59,979` (`-61.1%`)** | **`2,436` (`-48.6%`)** | **`89,622` (`-54.9%`)** | **`42,949` (`-42.1%` vs Base / `-61.4%` vs Uni)** | **`14,762 B` (`-43.7%`)** |

<details>
<summary><b>Real Gemini tokenizer probe, small-repo unified benchmark & honest routing threshold</b></summary>

- **Real Gemini Host Tokenizer (Exact 183 Identical Semantic Lines, `transcript_full.jsonl`):**
  - Unicode Box-Tree (`├─`, `└─`, `│`, `←`, `→`): `24,055 B` → `8,564` real Gemini tokens.
  - **MemIR Pure ASCII** (`F`, `fn`, `<`, `>`): **`21,464 B` (`-10.8%` bytes)** → **`8,385` real Gemini tokens (`-179` tokens, `-2.1%`)**.
  - *Honest takeaway:* Gemini's 256k SentencePiece already encodes common box chars compactly, so the **largest token reduction (`-42.1%` to `-61.4%`) comes from LOD hot-node ranking, exact `callers:<sym>` lookup, and `pack_handoff` inline bodies** — while pure ASCII avoids Windows CP1252 mojibake and keeps the IR strictly 2-way parseable.
- **Small 8-File Repo Unified `MemIR v1.1 + py_exec` (`TaskFlow` Python API, `17/17 PASS`, `0` errors):**
  - Baseline (`6` turns, `15` work calls, `54,828` in, `177,614` cache, `7,245` out, `101,569` billable eq, `77,061 B` payload) → **Unified MemIR v1.1 + `py_exec`** (`6` turns, **`10` work calls `-33.3%`**, **`47,007` in `-14.3%`**, **`152,906` cache `-13.9%`**, **`6,118` out `-15.6%`**, **`86,770` billable eq `-14.6%`**, **`52,148 B` payload `-32.3%`**).
- **3-Stage Build + Cold Handoff (`PulseBoard`, 6-module SQLite+HTTP+CLI app, `flash`, `4/4 PASS`):**
  - Stage 1 greenfield beat Baseline across every metric (`-27.4%` wall time `135s → 98s`, `-28.6%` turns, `-63.6%` work calls `11 → 4`, `-31.0%` cache, `-24.2%` total tokens, `-10.9%` billable eq).
  - Stage 3 cold handoff on a tiny 6-file repo exposed an anti-pattern where `flash` tried to `print()` 5 whole small files through `8.8 KB`-capped `py_exec` — now explicitly guarded in `plugin/rules/AGENTS.md`: **use `cm_read(op="map")` on medium/large repos (`>= 15` files), and keep whole-file reads of tiny (`<= 8`-file) repos on parallel built-in `read_file`**.

</details>

### Limitations & Independent Reproducibility

- **Static Call-Graph & `callers:` Heuristic Caveat:** MemIR's call-graph (`<` / `>`) and `callers:` use fast static extraction and regex call-site scanning. They **cannot prove** dynamic dispatch (`getattr`, handler dispatch tables), callbacks passed by reference (`register(fn)`), aliased imports, reflection, or runtime code generation, and `callers:` may match same-named methods on unrelated classes. Treat `callers:` as a high-signal **navigation accelerator**, not a sound dependency proof — always verify critical refactors with your type-checker and test suite.
- **Author-Run Benchmarks & Third-Party Verification:** Benchmarks #1–#5 above were measured by the author on Windows 11 + Antigravity + Gemini models; exact quota deltas vary by model, prompt style, and repo structure. To verify independently on your own OS, model, or any public repository without author-private data, run the zero-dependency reproducibility kit ([benchmarks/repro_agent_bench.py](benchmarks/repro_agent_bench.py)):

```bash
# 1. Generate a deterministic polyglot fixture (with 6 direct callers + 1 dynamic-dispatch edge case + unittest)
python -u benchmarks/repro_agent_bench.py generate-fixture ./repro_fixture --modules 48

# 2. Benchmark MemIR cold/warm latency, LOD 0 compression, callers & handoff on the fixture or any OSS repo
python -u benchmarks/repro_agent_bench.py run-local ./repro_fixture --target compute_invoice_total

# 3. Independently score any two Baseline vs Candidate JSONL agent transcripts
python -u benchmarks/repro_agent_bench.py score-transcripts baseline.jsonl candidate.jsonl
```

<details>
<summary><b>Fixed prompt overhead breakdown</b></summary>

- Compact split MCP schemas: **`2,779 B` total** (`cm_read` `1,171 B`, `py_exec` `1,140 B`, `py_reset` `468 B` — every tool stays under Antigravity's `1,280 B` per-tool eager budget; in `lazy` mode, **0 B** eager budget is consumed; standalone `memir/server.py` is **`1,951 B` total**: `ir_read` `1,010 B` + `ir_write` `941 B`).
- `plugin/rules/AGENTS.md`: **`~5.7 KB`** (`5,791 B`, well under Antigravity's `12 KB` rule cap; standalone `memir/plugin/rules/AGENTS.md` is **`3.1 KB`**).
- `SessionStart` workspace snapshot: **`<= 1.5 KB`** (injected once per session).

</details>

---

## The 3 MCP Tools & 26 Preloaded Helpers

| Task | Preferred Tool | Why |
|---|---|---|
| **Read `1–2` small files (`<= 800` lines) or known line ranges** | Built-in `read_file` (parallel) | Locally allowlisted (**0 ms cloud review**, 46 KB inline) |
| **Project call-tree, exact `callers:<sym>`, `handoff:<task>`, or `stale`/`lint`/`memory`** | **`cm_read(op="map", ...)`** (`readOnlyHint: true`) | Pure-ASCII MemIR v1.1 map (`<= 8.8 KB`), `0` disk writes, `0` exec |
| **`>= 2` searches, outlines, symbol/line slices, or fair-quota `git diff`** | **`cm_read`** (`readOnlyHint: true`, zero exec) | Static flat JSON schema; Plan Mode, auto-allow & small-model safe |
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
5. **MemIR v1.1 Map, Callers, Handoff, Memory & Selective Translators (`repo_map`, `slice_symbol`, `find_symbol_callers`, `update_map_summaries`, `pack_handoff`, `lint_symbol_names`, `apply_memory_delta`, `compile_ir`)**
   - Full dual-use ASCII IR directly inside `cm_read(op="map"|"slices")` and preloaded in `py_exec` (details below).
6. **Persistent RAM, Live Hot-Reload & Zero-Spill Budget (`state`, `grep_out`, `read_json`, `tree`, `strip_ansi`)**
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

## MemIR v1.1 — Dual-Use Project IR & RepoMap

**MemIR** (`memir/`) is a zero-dependency **Dual-Use Tokenizer-Native Project IR** integrated natively into `CodeModeAgy` (`cm_read` + `py_exec` + `cm_helpers.py`) and also runnable standalone via `memir/server.py` (`ir_read` + `ir_write`) or `python -m memir`.

- **Pure-ASCII 1-Token Grammar (0 Unicode box chars):** Uses `F`, `fn`, `cls`, `route`, `T`, `UI`, `<` (callers), `>` (callees), `!RULE`, `!DONE`, `!BUG`, `!NEXT`, and delta markers `~ / + / -`, while **preserving real symbol/file/route names** so LLMs never reverse-translate before editing.
- **3 Dynamic Zero-Spill LOD Levels (`<= 8,800 B`):**
  - **LOD 0 (Project Overview):** Directory/file topology with line counts + hot nodes ranked by `in_degree * 2 + out_degree`.
  - **LOD 1 (Scoped / 1-Hop Query):** Exact symbols inside target paths or 1-hop caller/callee neighborhood around a keyword.
  - **LOD 2 (Delta):** Emits only `~ / + / -` changes since the previous `.memir/snapshot.json`.
- **Tier-1 Static Extractor (0 tokens) + Tier-2 `.memir/` Hash Cache & Session Memory:**
  - Real Python `ast` + `.gitignore`-aware lexical/call scanners for JS/TS/MJS, Go, Rust, SQL/Prisma, OpenAPI, Luau/Lua, and C-like languages with canonical IDs (`<mod>:<Class.func>`) directly sliceable via `cm_read(op="slices", ranges=["mod:Class.func"])`.
  - `.memir/cache.json` keys 1-line telegraphic summaries by per-file `body_sha1` (automatically tagging `[stale]` when code changes); `.memir/memory.ir` stores persistent `!RULE`/`!DECISION`/`!DONE`/`!BUG`/`!NEXT` state; `pack_handoff(task)` packs relevant LOD 0/1 + rules + inline short symbol bodies for subagents or post-`/compact` recovery.
- **Selective Plug-in Translators (`TranslatorAdapter`):** Compiles `T ...` and `route ...` declarations (`data_api` adapter: SQL, Python dataclass, TypeScript interfaces, router & test stubs; `scene_ci` custom-domain SDK sample) with `dry_run=True` default, atomic writes, workspace path-traversal guard, and **`// @memir:begin` .. `// @memir:end` markers that never overwrite hand-written business logic**.
- **`<verb>_<entity>` Naming Lint:** `pattern="lint"` (`lint_symbol_names()`) flags vague names (`handle`, `process`, `helper`, `utils`) so 1-shot symbol lookup hits on the first try.

```text
@proj myapp | stack:py,sqlite | profile:web
F src/auth.py (4 sym, 118L) | token verify & session guard
  fn auth:verify_token(tok, secret) L14-48 < api:handle_login > crypto:hmac_check | verify signed jwt
  route POST /v1/login L52-84 > auth:verify_token, db:load_user | issue session token
T users(id int pk, email text unique, role text)
!RULE never log raw bearer tokens
!NEXT add rate limit to POST /v1/login
```

<details>
<summary><b>Using MemIR via <code>cm_read</code>, <code>cm_helpers.py</code> CLI, or standalone <code>memir</code></b></summary>

```python
# Via CodeModeAgy cm_read (100% static read-only, zero exec)
cm_read(op="map", cwd="/repo")                               # LOD 0 project map
cm_read(op="map", cwd="/repo", pattern="callers:verify_token") # exact file:line caller sites
cm_read(op="map", cwd="/repo", pattern="handoff:fix jwt bug")  # subagent handoff pack
cm_read(op="map", cwd="/repo", pattern="stale")                # stale / lint / memory / delta
cm_read(op="slices", cwd="/repo", ranges=["auth:verify_token", "api:handle_login"])
```

```bash
# Via bundled CodeModeAgy Sandbox CLI
python ~/.gemini/config/plugins/code-mode/cm_helpers.py --cwd /repo map --callers verify_token
python ~/.gemini/config/plugins/code-mode/cm_helpers.py --cwd /repo map --handoff "fix jwt bug"

# Via standalone MemIR CLI / MCP server
python -m memir --cwd /repo map
python -m memir --cwd /repo compile --adapter data_api --target-dir gen --dry-run
python -u /path/to/CodeModeAgy/memir/server.py   # standalone ir_read (1,010B) + ir_write (941B)
```

</details>

---

## Swarm & Terminal Sandbox CLI

`CodeModeAgy v1.1.2` is built for parallel **Antigravity `/swarm`** sessions and strict **Terminal Sandbox** environments:

1. **16-Session Concurrent Pool with Safe LRU Eviction (`server.py`):** Up to 16 parallel worker sessions run concurrently on separate threads and isolated Python subprocesses. When full, the oldest idle session is evicted automatically instead of failing with `Too many active sessions`.
2. **Automatic Collision Isolation on `default`:** Even if two Swarm workers forget to pass `session="<worker-name>"` and invoke `py_exec` simultaneously from two different worktrees, `server.py` detects the live collision and auto-routes the second worker into a deterministic `wt_<worktree>` session — zero blocking, zero cross-worktree `cwd`/RAM corruption.
3. **Automatic Swarm Worktree Hints (`session_start.py`):** Detects git worktrees (`.git` pointer file) and injects `Swarm worktree: <name> (pass session='<name>' + cwd on py_exec for parallel isolation)` into `[code-mode startup snapshot]`.
4. **Self-Contained Plugin Sandbox CLI (`~/.gemini/config/plugins/code-mode/cm_helpers.py`):** `--write` bundles `cm_helpers.py`, `session_start.py`, and `memir/` directly inside Antigravity's official plugin directory so Swarm subagents and sandboxed `run_command` shells can execute all core tools even if MCP is disabled or evicted:

```bash
# MemIR ASCII call-tree, exact callers, and handoff packs
python ~/.gemini/config/plugins/code-mode/cm_helpers.py --cwd /repo map --callers verify_token
python ~/.gemini/config/plugins/code-mode/cm_helpers.py --cwd /repo map --handoff "refactor auth"

# Symbol outlines
python ~/.gemini/config/plugins/code-mode/cm_helpers.py outline src/app.py src/service.ts

# Batched search (supports --cwd and --stdin to avoid shell quoting issues)
echo '[{"type":"text","pattern":"TODO"}]' | python ~/.gemini/config/plugins/code-mode/cm_helpers.py --cwd /repo search --stdin

# Targeted line or canonical symbol slices (path:start-end or mod:Class.fn)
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
| `MEMIR_WORKSPACE_ROOT` | *(unset)* \| `<dir>` | Optional hard workspace-root lock for standalone `memir/server.py` (equivalent to `--workspace-root <dir>`) |
| `PYTHONUTF8` | `1` (set automatically in workers) | Ensures consistent UTF-8 I/O on Windows consoles & pipes |

</details>

---

## Policy Compliance & Safety

- **Official interfaces only:** Uses standard Antigravity extension surfaces (`mcp_config.json`, `plugin.json`, `hooks.json`, `rules/AGENTS.md`) and standard MCP stdio JSON-RPC `2025-06-18`. Zero client binary patching or safety-check bypassing.
- **Execution boundary honesty (`py_exec` vs `cm_read`):** `readOnlyHint: true` on `cm_read` and `ir_read` is MCP metadata for host policy/UX — not an OS security sandbox. Server-side code guarantees zero `exec()` and zero disk writes inside `cm_read`/`ir_read`, and `--readonly` physically removes `py_exec`/`ir_write` from `tools/list` and rejects calls to them. In default `--split` mode, **`py_exec` executes arbitrary Python at host user privilege** (same trust boundary as built-in `run_command`); for untrusted repositories or strict compliance environments, use `--readonly` or run inside an OS container/VM.
- **Workspace write/read boundary, symlink/junction & `.git` guard:** `apply_edits`, `read_slices`, `outline`, `cm_read`, and all `memir/` reads/writes (`ensure_within_root`, `atomic_write_text`, `read_slice_text`, `discover_files`, `ir_write`) resolve symlinks and Windows directory junctions (`realpath()` up to the nearest existing ancestor), normalize case, block `../`, outside absolute paths, NUL bytes, Windows ADS (`file:stream`), and **block reads/writes inside `.git/`** (including Windows `.git.` trailing dots). Standalone `memir/server.py` also supports `--workspace-root <dir>` (`MEMIR_WORKSPACE_ROOT`) and enforces a `256 KB` write payload cap.
- **Hardened translators & read-only `git`:** MemIR translators (`data_api`, `scene_ci`) default to `dry_run=True`, refuse overwriting files lacking `@memir:begin..end` markers, and strictly sanitize generated SQL/Python/TypeScript identifiers, JSON-escaped JS routes, and CI workflow YAML env/project names against template injection. `git()` and `git_diff_summary()` allow only read-only subcommands with `GIT_OPTIONAL_LOCKS=0`, `-c core.fsmonitor=false`, `-c protocol.ext.allow=never`.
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

Exposing 26 composable helpers (plus the full MemIR v1.1 RepoMap engine) inside 3 flat-schema tools cuts per-turn MCP schema overhead by **~1.9×** (`2,779 B` vs `5,222 B`, or `1,171 B` in `--readonly`), keeps every tool under Antigravity's `1,280 B` per-tool eager cap, avoids nested-JSON argument corruption in Lazy mode, and lets the agent combine call-graph mapping + search + AST parsing + atomic edits + verification in a single round-trip while keeping intermediate results in RAM.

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
# Run full 39-group MCP JSON-RPC, Swarm, .venv, diff, slices & sandbox CLI test suite
python -u test_client.py

# Run 10-group MemIR v1.1.2 call-graph, hash cache, handoff, translator, security & MCP test suite
python -u tests/test_memir.py

# Run reproducible local & transcript benchmark kit on any repo or deterministic fixture
python -u benchmarks/repro_agent_bench.py generate-fixture ./repro_fixture --modules 48
python -u benchmarks/repro_agent_bench.py run-local ./repro_fixture --target compute_invoice_total

# Verify local installation, schema budget, sandbox CLI & live handshake
python -u install_antigravity.py --doctor
```

GitHub Actions CI validates every push across a **5-job matrix** (`ubuntu-latest` & `windows-latest` × Python `3.10` & `3.12`, plus `macos-latest` × Python `3.12`), running `test_client.py`, `tests/test_memir.py`, and `install_antigravity.py --write && --doctor`.

## License

MIT License — see [LICENSE](LICENSE).
