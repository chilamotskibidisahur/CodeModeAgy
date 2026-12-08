<div align="center">

# ⚡ CodeModeAgy

**Phiên Python REPL Sống, MemIR v1.1 RepoMap & Động Cơ `/swarm` Không Dependency cho Google Antigravity**

[![CI](https://github.com/chilamotskibidisahur/CodeModeAgy/actions/workflows/ci.yml/badge.svg)](https://github.com/chilamotskibidisahur/CodeModeAgy/actions/workflows/ci.yml)
[![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-3776AB?logo=python&logoColor=white)](#cài-đặt-nhanh)
[![Version 1.1.2](https://img.shields.io/badge/version-1.1.2-2ea44f)](#3-mcp-tool--26-helper-nạp-sẵn)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-zero-38BDF8)](#tuân-thủ-chính-sách--an-toàn)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

[English](README.md) · Tiếng Việt · [Cài đặt nhanh](#cài-đặt-nhanh) · [Cơ chế hoạt động](#cơ-chế-hoạt-động) · [Benchmark](#benchmark) · [Tool & Helper](#3-mcp-tool--26-helper-nạp-sẵn) · [MemIR v1.1](#memir-v11--chuẩn-ir-dự-án-2-chiều--repomap) · [Swarm & Sandbox CLI](#hỗ-trợ-swarm--terminal-sandbox-cli) · [An toàn](#tuân-thủ-chính-sách--an-toàn) · [FAQ](#câu-hỏi-thường-gặp-faq)

</div>

---

**CodeModeAgy** là [MCP](https://modelcontextprotocol.io/) server và plugin cục bộ **0 dependency**, tuân thủ hoàn toàn chuẩn mở rộng của **Google Antigravity** (Desktop 2.0, IDE và CLI `agy`) — đồng thời tương thích mọi MCP stdio host chuẩn. Bản `v1.1.2` kết hợp **Kiến trúc Tự Động Tách Quyền (Auto Split-Privilege)** (**3 tool schema phẳng siêu gọn `2,779 B` — nhẹ hơn ~1.9× so với plugin 5 tool**) cùng lõi **MemIR v1.1 (Dual-Use Project IR & RepoMap)** tích hợp sẵn: tool đọc tĩnh không `exec()` **`cm_read`** (`1,171 B`, `readOnlyHint: true`, an toàn cho Plan Mode, auto-allow và model nhỏ) dựng bản đồ call-graph thuần ASCII, truy vết `callers:`, đóng gói `handoff:`, cắt lát theo mã hàm, tìm kiếm gom lô & diff chia quota — đi cùng phiên Python REPL sống (`py_exec` `1,140 B` + `py_reset` `468 B`) chứa **26 helper nạp sẵn**, bộ dịch sinh code có chọn lọc, pool 16 phiên `/swarm`, hook `SessionStart` `< 200 ms` và CLI khép kín chạy xuyên Terminal Sandbox — **không patch binary client hay lách kiểm duyệt an toàn của Antigravity**.

| Benchmark Dựng 2 Dự Án Thật (Flagship) | MemIR v1.1 Monorepo (306 File) | Schema Tự Động Tách Quyền | Tràn Spill & Can thiệp Client |
| :---: | :---: | :---: | :---: |
| **`-31.0%` lượt LLM · `-68.0%` work calls**<br>**`-37.1%` cache · `-13.2%` out · `-15.8%` time** | **`-42.1%` quota · `-77.8%` work calls**<br>**nén `1,283.7×`** (`10.77 MB → 8.59 KB`) | **`3` tool / `2,779 B`**<br>`cm_read` `1,171 B` (chỉ đọc) · `py_exec` `1,140 B` | **`0` spill ra đĩa**<br>Ngân sách chung `<= 8,800 B` · 0 patch client |

---

## Cài đặt nhanh

**Yêu cầu:** Python `>= 3.8` (không cần `pip install` — 100% thư viện chuẩn Python).  
**Tùy chọn:** [ripgrep (`rg`)](https://github.com/BurntSushi/ripgrep) để tìm code nhanh hơn nữa (tự fallback sang Python thuần tôn trọng `.gitignore` khi máy không cài `rg`).

### Cài nhanh 1 lệnh (Khuyên dùng)

Tự động clone/cập nhật `CodeModeAgy`, đăng ký MCP server vào `~/.gemini/config/mcp_config.json` ở **chế độ `--auto` an toàn**, đóng gói plugin khép kín (`AGENTS.md`, `hooks.json`, `cm_helpers.py`, `session_start.py` và thư mục `memir/`) vào `~/.gemini/config/plugins/code-mode` và chạy `--doctor` kiểm tra sống:

**Windows (PowerShell):**
```powershell
irm https://raw.githubusercontent.com/chilamotskibidisahur/CodeModeAgy/main/install.ps1 | iex
```

**macOS / Linux:**
```bash
curl -fsSL https://raw.githubusercontent.com/chilamotskibidisahur/CodeModeAgy/main/install.sh | sh
```

> [!TIP]
> **Kích hoạt trên Antigravity Desktop / IDE / CLI:** Khởi động lại Antigravity (hoặc reload MCP servers) rồi mở **New Chat** để nạp hook `SessionStart`, bộ luật `AGENTS.md` và tool `code-mode` mới.
>
> **Chế độ `--auto` an toàn (mặc định):** Trên máy gọn (`< 8` MCP server, không bật trùng `agy-fast`, `< 4` eager tool khác), bộ cài tự chọn **`eager`**. Trên máy nhiều MCP (`>= 8` server hoặc bật trùng plugin), bộ cài tự chuyển **`lazy`** (`call_mcp_tool`) để Antigravity không bao giờ evict mất `py_exec` khi chạm trần `customization_budget`.

<details>
<summary><b>Các cách cài đặt khác (Clone thủ công, MCP thuần cho Claude Code / Cursor / Codex, Khóa Lazy/Eager, Nhờ Antigravity tự cài)</b></summary>

#### Cài thủ công từ Git (Mọi hệ điều hành)
```bash
git clone https://github.com/chilamotskibidisahur/CodeModeAgy.git
cd CodeModeAgy
python install_antigravity.py --write --auto
python install_antigravity.py --doctor
```

#### Khóa cứng Lazy hoặc Eager (Tự ghi nhớ qua các lần update sau)
```bash
# Chuyển sang Lazy (miễn nhiễm lỗi eager eviction; schema phẳng 100% = 0 lỗi tham số JSON)
python install_antigravity.py --write --lazy

# Chuyển sang Eager (gọi thẳng mcp_code-mode_py_exec)
python install_antigravity.py --write --eager

# Hoặc truyền biến môi trường cùng lệnh cài nhanh
CODEMODE_TOOL_LOADING=lazy curl -fsSL https://raw.githubusercontent.com/chilamotskibidisahur/CodeModeAgy/main/install.sh | sh
```

#### Chạy như MCP Server thuần (Claude Code, Cursor, Codex, MCP host khác)
Gắn thẳng `server.py` (đầy đủ CodeModeAgy + MemIR) hoặc `memir/server.py` (chỉ MemIR độc lập 2 tool `ir_read` + `ir_write`, tổng `1,951 B`) vào cấu hình MCP stdio của bất kỳ host chuẩn nào:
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

#### Nhờ Antigravity tự cài trực tiếp
Dán câu lệnh này vào chat Antigravity:
```text
Clone https://github.com/chilamotskibidisahur/CodeModeAgy.git vào ~/.gemini/tools/CodeModeAgy, chạy `python -u ~/.gemini/tools/CodeModeAgy/install_antigravity.py --write --auto`, và kiểm tra bằng `--doctor`.
```

</details>

---

## Cơ chế hoạt động

Độ trễ thực tế của AI coding agent hiếm khi đến từ tốc độ sinh chữ, mà chủ yếu do **vòng lặp gọi tool rời rạc qua kiểm duyệt cloud, tràn dữ liệu đầu ra, lệch môi trường `.venv` và xung đột giữa nhiều agent**. CodeModeAgy xử lý trực tiếp từng nút thắt đó:

| Nút thắt thực tế khi code | Cách CodeModeAgy (`v1.1.2`) giải quyết |
|---|---|
| **Kiểm duyệt cloud tuần tự trên lệnh rời rạc** | Gom `>= 2` tìm kiếm, outline nhiều file, sửa nhiều file + `verify`, hoặc tối đa 12 lệnh check song song vào **1 lượt `cm_read` / `py_exec`** (giảm `N` lượt review xuống `1`). |
| **Mò mẫm repo hàng trăm file & bàn giao subagent** | Lõi **MemIR v1.1** (`cm_read(op="map")`) dựng bản đồ call-graph thuần ASCII (`<= 8.8 KB`, `141.5 ms` warm trên 306 file), tìm chính xác dòng gọi `callers:<sym>` và đóng gói `handoff:<task>` (`!RULE`/`!BUG` + thân hàm ngắn) cho subagent hoặc khôi phục sau `/compact`. |
| **Tốn nhiều lượt khám phá dự án đầu phiên** | Hook `SessionStart` không khóa pipe (`<= 1.5 KB`, `~165–190 ms`) bơm 1 lần duy nhất trạng thái git, stack, cây 2 cấp, gợi ý Swarm worktree, cảnh báo rule `> 12 KB` và cảnh báo `eager-risk` chỉ đọc. |
| **Phình context, tràn spill & cắt rụng file giữa khi `git diff`** | Xóa ANSI và áp **ngân sách chung `<= 8,800 B` UTF-8** cho `stdout + stderr + value` (bản gốc giữ trong RAM `_last_out` / `_last_err`). `git_diff_summary()` gom nhóm thư mục bằng `--numstat -z` giúp hiện đủ **100% file code** ngay cả với mega-diff 140+ file. |
| **Lệch `.venv` dự án & abort cả lô edit vì sai 1 hunk** | `run_checks(..., use_venv=True)` tự tìm và kích hoạt `.venv` gần nhất; `venv_exec()` chạy thẳng trong binary `.venv`. `apply_edits` nhận alias `old`/`new`, tự cứu lệch indent/dòng và in kèm `±1` dòng ngữ cảnh khi trùng nhiều vị trí. |
| **Xung đột `/swarm` & bị chặn bởi Terminal Sandbox** | Pool 16 phiên LRU có tự cô lập worktree (`wt_<tên>`), kèm CLI khép kín (`cm_helpers.py` + `memir/`) nằm ngay trong `~/.gemini/config/plugins/code-mode/` chạy được xuyên Terminal Sandbox kể cả khi MCP bị tắt. |

### Kiến trúc phối hợp Hybrid

CodeModeAgy không bao giờ thay thế `read_file` gốc (được allowlist cục bộ **0 ms**, đọc 800 dòng / 46 KB). Nó kết hợp đọc gốc siêu nhanh với khám phá MemIR chỉ đọc tĩnh, gom lệnh Python sống và fallback CLI trong sandbox:

```text
  1–2 file nhỏ đã biết đường dẫn (<= 800 dòng) ──► Built-in read_file (song song, 0 ms local allowlist)
  Repo vừa/lớn (>= 15 file) / callers / handoff──► cm_read(op="map", ...) (chỉ đọc tĩnh, MemIR ASCII call-tree)
  >= 2 tìm kiếm / outline / cắt lát / diff     ──► cm_read(op="search"|"outline"|"slices"|"diff") (không exec)
  >= 2 sửa + verify / check .venv / xử lý RAM  ──► py_exec (26 helper, RAM sống, auto .venv)
  Swarm worker song song (share / branch)      ──► py_exec(session="<worker>", cwd="<worktree>") hoặc tự tách wt_*
  Subagent / Terminal Sandbox (không có MCP)   ──► python ~/.gemini/config/plugins/code-mode/cm_helpers.py <cmd>
  Lệnh nền dài / duyệt ảnh / MCP có trạng thái ──► Built-in run_command (nền) / read_file (ảnh) / MCP riêng
```

### Các thành phần trong Plugin

| Thành phần | Đường dẫn | Vai trò |
|---|---|---|
| **MCP Stdio Server** | [server.py](server.py) | Server JSON-RPC 2.0 đa luồng (`cm_read` chỉ đọc tĩnh + `py_exec`/`py_reset`, kèm chế độ `--readonly` / `--minimal`), pool 16 phiên LRU, tự cô lập Swarm |
| **Lõi MemIR v1.1** | [memir/](memir/) · [memir/server.py](memir/server.py) | Chuẩn IR ASCII 0 dependency, call-graph, hash cache & bộ nhớ phiên `.memir/`, `pack_handoff`, bộ dịch sinh code có chọn lọc (`data_api`, `scene_ci`), CLI & MCP độc lập `ir_read`/`ir_write` |
| **Worker REPL Sống** | [worker.py](worker.py) | Tiến trình Python riêng từng phiên, ngân sách chung `8,800 B` (`_last_out`/`_last_err`), tự hot-reload `.py` cục bộ + `cm_helpers.py`, bắt stack khi timeout |
| **26 Helper + Sandbox CLI** | [cm_helpers.py](cm_helpers.py) | Toàn bộ 26 helper nạp sẵn + CLI khép kín (`map`, `outline`, `search`, `slices`, `edits`, `checks`, `diff`), tự đóng gói vào `~/.gemini/config/plugins/code-mode/` |
| **Hook `SessionStart`** | [session_start.py](session_start.py) | Snapshot `<= 1.5 KB` không treo pipe, gợi ý Swarm worktree, cảnh báo rule `> 12 KB` và kiểm tra `eager-risk` chỉ đọc |
| **Luật & Manifest Plugin** | [plugin/rules/AGENTS.md](plugin/rules/AGENTS.md) · [plugin/plugin.json](plugin/plugin.json) | Bộ luật điều hướng gọn (`~5.7 KB`, dưới trần `12 KB`) hỗ trợ Eager, Lazy, ngưỡng MemIR, Swarm worker và Sandbox CLI |
| **Bộ cài & Chẩn đoán** | [install_antigravity.py](install_antigravity.py) · [install.ps1](install.ps1) · [install.sh](install.sh) | Cài đặt `--auto` / `--lazy` / `--eager`, đóng gói plugin + `memir/`, sao lưu tự động và `--doctor` kiểm tra sống |

---

## Benchmark

Mọi số liệu bên dưới đều được đo trực tiếp qua **MCP stdio JSON-RPC** trên Windows 11 (trung vị 3 lần chạy warm, không ước lượng).

### 1. Benchmark trên Monorepo thực tế (100% Read-Only)

Đo trực tiếp trên dự án thật đa ngôn ngữ (`455` file tracked, top 10 file `.luau` nặng **`1,900.6 KB`**, **`147` file đang modified** / `+50,091 -14,944` dòng, `.venv` thật của dự án có `PIL` + `anyio`):

| Kịch bản thực chiến | Bản cũ | Bản thử nghiệm | **CodeModeAgy `v1.0.1`** | `agy-fast v0.3.4` (Node) |
|---|---:|---:|---:|---:|
| **Tìm 4 truy vấn thật** (regex + count + fuzzy + `git status`) | `5,523.9 ms` *(chậm 47×)* | `806.1 ms` (`6,030 B`) | **`117.4 ms` (`4,571 B`)** *(nhanh hơn 29%, gọn hơn 46%)* | `164.9 ms` (`8,423 B`) |
| **Outline top 10 file `.luau` lớn nhất (`1.90 MB`)** | ❌ Không | `71.9 ms` (`181` sym) | **`75.7 ms` (`7,477 B`)** *(**nhanh gấp 1.8×**)* | `136.3 ms` (`8,409 B`) |
| **Đọc 4 đoạn `read_slices` trên 4 file `.luau` khổng lồ** | ❌ Không | — | `19.1 ms` (`6,324 B`) | **`8.6 ms`** (`8,450 B`) |
| **Mega `git diff HEAD` 147 file (`+50K/-15K` dòng)** | ❌ Tràn | `175.9 ms` (`43/144` file) | **`473.0 ms` (`144/144` = 100%)**<br>**`355.8 ms` (`stat_only`, 100%)** | `411.1 ms` (**`5/144`** file) |
| **Import `PIL, anyio` trong `.venv` dự án** | ❌ Fail | ❌ Fail | **✅ PASS (`272.4 ms` auto-`.venv` / `321.2 ms` `venv_exec`)** | ❌ Fail |
| **Hook `SessionStart` (`195` mục dirty + check `eager-risk`)** | ❌ Không | `163.2 ms` (`1,500 B`) | `165.4 ms` (`1,500 B`) | **`150.1 ms`** (`1,490 B`) |
| **Dry-run sửa `417 KB` Luau + chẩn đoán trùng lặp** | ❌ Không | Không ngữ cảnh | **`56.6 ms`** dry-run / **`51.4 ms`** ngữ cảnh `±1` + gợi ý `best_effort` | Không ngữ cảnh |

### 2. Benchmark tổng hợp 4 chiều (Tái lập được)

Đo trên repo chuẩn (`155` file nguồn + `600` file rác trong `.gitignore` + diff `package-lock.json` 28 KB + `.venv` cô lập):

| Bài test | Bản cũ | Bản thử nghiệm | **CodeModeAgy `v1.0.1`** | `agy-fast v0.3.4` (Node) |
|---|---:|---:|---:|---:|
| **Tool schema nạp mỗi lượt LLM** | 2 / `1,241 B` | 2 / `1,438 B` | **3 / `2,779 B`** (`cm_read` `1,171 B`, `py_exec` `1,140 B`, `py_reset` `468 B`; `--readonly` `1,171 B`) | 5 / `5,222 B` *(nặng ~1.9×)* |
| **MCP Cold Start (`initialize` + `tools/list`)** | `113.5 ms` | `115.6 ms` | **`83.7 ms`** | `78.4 ms` |
| **Tìm 4 truy vấn (repo có 600 file `.gitignore`)** | `133.0 ms` *(❌ lọt rác)* | `92.0 ms` *(✅ sạch)* | **`81.4 ms`** *(✅ sạch)* | `73.7 ms` *(✅ sạch)* |
| **Sửa Atomic 5 file (10 hunks) + `verify`** | ❌ Không an toàn | `103.9 ms` | **`97.8 ms`** *(nhanh hơn 34%)* | `149.1 ms` |
| **Tự cứu lệch thụt lề (indent) + `undo_edits()`** | ❌ Không | ❌ Không | **✅ Có (`8.5 ms`)** | ❌ Không |
| **Chạy 4 lệnh check song song (3 pass + 1 fail ANSI)** | `1,289.1 ms` *(tuần tự)* | `392.3 ms` | **`394.4 ms`** *(nhanh 3.27×)* | `412.1 ms` |
| **In đồng thời 8 KB `stdout` + 8 KB `stderr`** | `16,023 B` *(❌ spill)* | `16,023 B` *(❌ spill)* | **`8,637 B`** *(✅ 0 spill)* | N/A |
| **Reset RAM + chạy code mới** | 2 MCP calls | 2 MCP calls | **1 MCP call (`reset=True`)** | N/A |

### 3. Benchmark A/B trực tiếp từ Transcript Agent (`flash-lite` vs `flash` — 12 phiên)

Bóc tách trực tiếp từ `transcript_full.jsonl` của Antigravity qua 3 bài test thực tế (đa tìm kiếm trên file 3,247 dòng, mega-diff 147 file + chữ ký hàm, sửa 3 file + verify `.venv`):

| Phân tầng Model | Đối chứng | Độ chính xác | Tool Calls | Lỗi Tool | Thời gian | Tool Payload | Chế độ khuyên dùng |
|---|---|---:|---:|---:|---:|---:|---|
| **`gemini-3.5-flash-lite`** | Baseline vs **CodeMode** | 100% vs 77.1% *(dễ đi tắt trên `py_exec`)* | 24 → **7 (-71%)** | 9 → **0** | 86s → **35s (2.46×)** | 28 KB → **13.7 KB (-52%)** | **`--readonly` (`cm_read`)** |
| **`gemini-4-hydrogen` (`flash`)** | Baseline vs **CodeMode** | **100.0%** vs **100.0%** | 21 → **16 (-24%)** | **0** → **0** | 83s → **82s** (*T1 -33%*) | 128 KB → **70 KB (-45%)** | **`--split` (`cm_read` + `py_exec`)** |

### 4. Benchmark A/B Dựng Trọn 2 Dự Án Thực Tế trên Model Flagship (`gemini-4-neon-xhigh`)

Thử nghiệm đối chứng A/B khép kín khi dựng **2 dự án đa module hoàn chỉnh không dependency**: **Dự án 1 — `TaskFlow` (Python 3.12, 8 module)** gồm Kanban workflow engine, WIP limit, DFS chống vòng phụ thuộc, rule engine, HTTP API, CLI + nâng cấp **Stage 2** (schema migration `v1 → v2`, weighted subtasks, done guard, epic rollup, `WebhookSink` giới hạn tần suất); và **Dự án 2 — `LedgerLite` (Node.js 24 ESM, 10 file)** gồm sổ kép double-entry, `Money` banker's rounding & split không mất xu, `FxTable`, ngân sách rollover, hóa đơn + thuế/chiết khấu, journal NDJSON kiểm SHA-256 & phục hồi corrupt tail, REST API, CLI + nâng cấp **Stage 2** (CSV importer idempotent, recurring schedule neo cuối tháng, FX revaluation, compaction). Mỗi dự án chạy **2 giai đoạn nối tiếp** trên subagent cô lập (`Baseline`: chỉ dùng tool gốc Antigravity và được gọi song song tự do; `CodeModeAgy v1.0.1`: `read_file` gốc + MCP `code-mode`). Toàn bộ số liệu bóc trực tiếp từ `transcript_full.jsonl` và kiểm định độc lập với bộ test khóa SHA-256 (**100% PASS, 26/26 test suites, 0 lỗi tool ở cả hai nhánh**).

| Tổng hợp 2 Dự án (`P1 + P2`, ~3,500–3,700 dòng code) | Baseline (Built-in) | **CodeModeAgy `v1.0.1`** | Chênh lệch |
|---|---:|---:|---:|
| **Độ chính xác / Lỗi Tool** | `100%` (26/26) · `0` lỗi | **`100%` (26/26) · `0` lỗi** | Ngang nhau |
| **Thời gian thực thi (Active Wall-Clock)** | `1,052.0 s` *(17m 32s)* | **`886.0 s`** *(14m 46s)* | **`-166.0 s` (`-15.8%`, `1.19×`)** |
| **Số lượt gọi LLM (Turns)** | `29` | **`20`** | **`-9` (`-31.0%`)** |
| **Work Tool Calls** *(không tính tin nhắn báo cáo)* | `50` *(54 tổng)* | **`16`** *(20 tổng)* | **`-34` (`-68.0%`)** |
| **Fresh Input Tokens (`input_tokens`)** | `195,125` | **`177,710`** | **`-17,415` (`-8.9%`)** |
| **Cached Prompt Tokens (`cache_read_tokens`)** | `1,570,942` | **`988,296`** | **`-582,646` (`-37.1%`)** |
| **Output Tokens (`output_tokens`, thinking + code)** | `108,192` | **`93,951`** | **`-14,241` (`-13.2%`)** |
| **Tổng Token xử lý (`in + cache + out`)** | `1,874,259` | **`1,259,957`** | **`-614,302` (`-32.8%`)** |
| **Effective Input (`fresh + 0.1×cache`)** | `352,219` | **`276,540`** | **`-75,679` (`-21.5%`)** |
| **Quy đổi Quota hỗn hợp (`1×in + 0.1×cache + 4×out`)** | `784,987` | **`652,344`** | **`-132,643` (`-16.9%`)** |
| **Chi phí API tham khảo** *($1.25 / $0.125 / $10 per 1M)* | `$1.522` | **`$1.285`** | **`-$0.237` (`-15.6%`)** |

<details>
<summary><b>Chi tiết từng dự án & từng giai đoạn (Stage 1 dựng mới vs Stage 2 nâng cấp đa file)</b></summary>

| Phiên chạy | Giai đoạn | Wall (s) | Turns | Work Calls | Fresh In | Cache Read | Output Tok | Billable Eq |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **P1 Python (`TaskFlow`)** — Baseline | Stage 1 (Dựng mới) | `295.0` | `8` | `14` | `65,475` | `315,228` | `33,951` | `232,802` |
| **P1 Python (`TaskFlow`)** — Baseline | Stage 2 (Nâng cấp v2) | `169.0` | `6` | `11` | `31,295` | `432,441` | `20,078` | `154,851` |
| **P1 Python (`TaskFlow`)** — **CodeMode** | Stage 1 (Dựng mới) | **`217.0`** | **`5`** | **`4`** | **`58,146`** | **`152,135`** | **`28,335`** | **`186,700`** |
| **P1 Python (`TaskFlow`)** — **CodeMode** | Stage 2 (Nâng cấp v2) | **`142.0`** | **`5`** | **`4`** | **`30,120`** | **`330,031`** | **`18,839`** | **`138,479`** |
| **P2 Node.js (`LedgerLite`)** — Baseline | Stage 1 (Dựng mới) | `369.0` | `9` | `15` | `69,508` | `371,256` | `39,046` | `262,818` |
| **P2 Node.js (`LedgerLite`)** — Baseline | Stage 2 (Nâng cấp v2) | `219.0` | `6` | `10` | `28,847` | `452,017` | `15,117` | `134,517` |
| **P2 Node.js (`LedgerLite`)** — **CodeMode** | Stage 1 (Dựng mới) | **`289.0`** | **`5`** | **`4`** | **`62,652`** | **`160,624`** | **`31,762`** | **`205,762`** |
| **P2 Node.js (`LedgerLite`)** — **CodeMode** | Stage 2 (Nâng cấp v2) | `238.0`\* | **`5`** | **`4`** | **`26,792`** | **`345,506`** | **`15,015`** | **`121,403`** |

- **Tại sao `output_tokens` cũng giảm `-13.2%`:** Gom toàn bộ `8–9` file tạo mới (và `6–8` file sửa với `12–20` hunks) kèm `verify` vào 1 lệnh `py_exec` duy nhất giúp cắt bỏ 9 lượt điều phối trung gian cùng phần reasoning đi kèm.
- **Tại sao `cache_read_tokens` giảm `-37.1%` (`-582,646` token):** Mỗi lượt thừa ở vùng `55k–85k` context đều phải phát lại toàn bộ lịch sử; giảm 9 lượt tiết kiệm ngay gần 600k token cache replay, và hiệu ứng này càng rõ trên phiên `> 150k` context.
- **\*Ghi chú trung thực về P2 Stage 2 (`238s` vs `219s`):** CodeMode vẫn ít lượt hơn (`5` vs `6`), ít work calls hơn (`4` vs `10`) và tiết kiệm `-9.7%` quota (`121k` vs `134k`), nhưng gặp độ trễ hàng đợi cloud LLM cao hơn `+35s` ở các bước không dùng MCP giống hệt nhau (`read_file`: `49s` vs `34s`; `send_message`: `26s` vs `15s`). Ngoài ra Stage 2 chạy nối tiếp trong cùng phiên ấm của Stage 1 (Baseline vẫn còn sẵn code trong context); trên repo lạ hàng trăm file (Benchmark #3 phía trên), dung lượng tool payload giảm tới **`-45%` đến `-52%`**.

</details>

### 5. Benchmark MemIR v1.1 + RepoMap Hợp Nhất (Repo thật, Tokenizer Gemini & Agent sống)

#### 5a. Tốc độ trích xuất & Tỷ lệ nén Zero-Spill đa dự án (`benchmarks/bench_memir.py`)

Đo trực tiếp trên 4 dự án đa ngôn ngữ thật (100% Python stdlib, tôn trọng `.gitignore`, trần cứng `<= 8,800 B` UTF-8):

| Dự án | Quy mô (File / Symbol / Cạnh / Raw) | Quét lạnh (Cold) | Quét ấm (RAM) | Đầu ra LOD 0 | Tỷ lệ nén | Byte vs Unicode |
|---|---|---:|---:|---:|---:|---:|
| **CodeModeAgy** *(Python)* | `23` file · `296` sym · `467` cạnh · `454.6 KB` | `485.7 ms` | `91.9 ms` | **`8,641 B`** *(0 spill)* | **`53.9×`** | `-6.2%` |
| **TaskFlow API** *(Python)* | `10` file · `89` sym · `213` cạnh · `74.5 KB` | `172.3 ms` | `81.8 ms` | **`8,623 B`** *(0 spill)* | **`8.8×`** | `-5.5%` |
| **LedgerLite** *(Node.js ESM)* | `11` file · `70` sym · `64` cạnh · `69.7 KB` | `96.4 ms` | `77.0 ms` | **`6,980 B`** *(0 spill)* | **`10.2×`** | `-10.4%` |
| **Monorepo sản xuất** *(Luau)* | **`306` file · `5,619` sym · `13,072+` cạnh · `10.77 MB`** | **`973.8 ms`** *(nhanh 2.23× v1.0)* | **`141.5 ms`** *(nhanh 2.75× v1.0)* | **`8,588 B`** *(0 spill)* | **`1,283.7×`** | `-9.1%` |

#### 5b. Benchmark Agent 4 nhánh trên Monorepo 306 File / `10.77 MB` (`gemini-4-hydrogen-tiered-high`)

Tác vụ kiểm toán kiến trúc lạnh & truy tìm chính xác mọi điểm gọi hàm (call-sites) trên monorepo 306 file qua 4 nhánh subagent cô lập (**độ chính xác 100% cả 4 nhánh**, bóc trực tiếp từ `transcript_full.jsonl`):

| Nhánh đối chứng (Monorepo 306 file, `10.77 MB`) | Lượt LLM | Work Calls | Fresh In | Cache Read | Output Tok | Tổng Token | Billable Eq (`1x+0.1x+4x`) | Tool Payload |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Nhánh 1 — Baseline** (`read_file` + `Select-String`) | `7` | `9` | `39,815` | `154,169` | `4,738` | `198,722` | `74,184` | `26,208 B` |
| **Nhánh 2 — Cây Unicode** (cắt phẳng `8.8 KB`) | `9` | `14` | `78,876` | `162,854` | `3,999` | `245,729` | `111,157` | `40,587 B` |
| **Nhánh 3 — MemIR v1.0** *(chưa có inline handoff)* | `9` | `13` | `41,858` | `193,350` | `4,020` | `239,228` | `77,273` | `41,317 B` |
| **Nhánh 4 — MemIR v1.1** (`handoff` inline + `callers:`) | **`4` (`-42.9%`)** | **`2` (`-77.8%`)** | **`27,207` (`-31.7%`)** | **`59,979` (`-61.1%`)** | **`2,436` (`-48.6%`)** | **`89,622` (`-54.9%`)** | **`42,949` (`-42.1%` vs Base / `-61.4%` vs Uni)** | **`14,762 B` (`-43.7%`)** |

<details>
<summary><b>Đo tokenizer Gemini thật, benchmark repo nhỏ hợp nhất & ngưỡng điều hướng trung thực</b></summary>

- **Đo trực tiếp trên Tokenizer thật của Gemini (183 dòng ngữ nghĩa giống hệt nhau, `transcript_full.jsonl`):**
  - Cây hộp Unicode (`├─`, `└─`, `│`, `←`, `→`): `24,055 B` → `8,564` token Gemini thật.
  - **MemIR thuần ASCII** (`F`, `fn`, `<`, `>`): **`21,464 B` (`-10.8%` byte)** → **`8,385` token Gemini thật (`-179` token, `-2.1%`)**.
  - *Kết luận trung thực:* Bộ từ vựng SentencePiece 256k của Gemini đã mã hóa ký tự hộp khá gọn, nên **mức tiết kiệm lớn nhất (`-42.1%` tới `-61.4%`) đến từ thuật toán xếp hạng nút nóng LOD, tra thẳng `callers:<sym>` và đóng gói thân hàm ngắn trong `pack_handoff`** — trong khi chuẩn ASCII tránh lỗi mã hóa CP1252 trên Windows và đảm bảo parse ngược 2 chiều chuẩn xác.
- **Repo nhỏ 8 file (`TaskFlow` Python API, `17/17 PASS`, `0` lỗi) — Hợp nhất `MemIR v1.1 + py_exec`:**
  - Baseline (`6` lượt, `15` work calls, `54,828` in, `177,614` cache, `7,245` out, `101,569` billable eq, `77,061 B` payload) → **Hợp nhất MemIR v1.1 + `py_exec`** (`6` lượt, **`10` work calls `-33.3%`**, **`47,007` in `-14.3%`**, **`152,906` cache `-13.9%`**, **`6,118` out `-15.6%`**, **`86,770` billable eq `-14.6%`**, **`52,148 B` payload `-32.3%`**).
- **Dựng 3 giai đoạn + Bàn giao lạnh (`PulseBoard`, app 6 module SQLite+HTTP+CLI, `flash`, `4/4 PASS`):**
  - Giai đoạn 1 dựng mới thắng Baseline ở mọi chỉ số (`-27.4%` thời gian `135s → 98s`, `-28.6%` lượt, `-63.6%` work calls `11 → 4`, `-31.0%` cache, `-24.2%` tổng token, `-10.9%` billable eq).
  - Giai đoạn 3 bàn giao lạnh trên repo siêu nhỏ 6 file giúp phát hiện một lỗi thói quen khi `flash` in cả 5 file đầy đủ qua `py_exec` bị trần `8.8 KB` — hiện đã chặn rõ trong `plugin/rules/AGENTS.md`: **dùng `cm_read(op="map")` cho repo vừa/lớn (`>= 15` file), còn đọc nguyên file trên repo nhỏ (`<= 8` file) thì giữ trên `read_file` gốc song song**.

</details>

### Giới hạn kỹ thuật & Bộ tái lập benchmark độc lập

- **Giới hạn của Call-Graph tĩnh & `callers:`:** Call-graph (`<` / `>`) và `callers:` của MemIR dựa trên phân tích tĩnh và quét regex điểm gọi. Chúng **không thể chứng minh đầy đủ** dynamic dispatch (`getattr`, bảng ánh xạ `handlers[key]()`), callback truyền dạng tham chiếu (`register(fn)`), import đổi tên, reflection hay code sinh lúc chạy; đồng thời `callers:` có thể khớp nhầm phương thức trùng tên ở class khác. Hãy xem `callers:` là **công cụ tăng tốc điều hướng**, không phải bằng chứng phụ thuộc tuyệt đối — luôn xác nhận lại các refactor quan trọng bằng type-checker và bộ test.
- **Benchmark do tác giả đo & Bộ kiểm chứng độc lập:** Các Benchmark #1–#5 phía trên được tác giả đo trên Windows 11 + Antigravity + các model Gemini; tỷ lệ tiết kiệm quota thực tế phụ thuộc vào model, phong cách prompt và cấu trúc repo. Để bất kỳ ai cũng tự kiểm chứng độc lập trên máy/model/repo công khai của mình mà không lệ thuộc dữ liệu riêng tư, repo cung cấp sẵn bộ harness 0 dependency ([benchmarks/repro_agent_bench.py](benchmarks/repro_agent_bench.py)):

```bash
# 1. Sinh fixture đa ngôn ngữ cố định (gồm 6 caller trực tiếp + 1 ca dynamic dispatch + unittest)
python -u benchmarks/repro_agent_bench.py generate-fixture ./repro_fixture --modules 48

# 2. Tự đo tốc độ quét lạnh/ấm, tỷ lệ nén LOD 0, callers & handoff trên fixture hoặc repo OSS bất kỳ
python -u benchmarks/repro_agent_bench.py run-local ./repro_fixture --target compute_invoice_total

# 3. Chấm điểm độc lập 2 file transcript JSONL (Baseline vs Candidate)
python -u benchmarks/repro_agent_bench.py score-transcripts baseline.jsonl candidate.jsonl
```

<details>
<summary><b>Chi phí prompt cố định (Fixed Prompt Overhead)</b></summary>

- Bộ schema tách quyền gọn: **`2,779 B` tổng** (`cm_read` `1,171 B`, `py_exec` `1,140 B`, `py_reset` `468 B` — cả 3 đều dưới ngưỡng `1,280 B` Eager của Antigravity; khi ở chế độ `lazy` tốn **0 B** ngân sách Eager; bản MCP độc lập `memir/server.py` tổng **`1,951 B`**: `ir_read` `1,010 B` + `ir_write` `941 B`).
- `plugin/rules/AGENTS.md`: **`~5.7 KB`** (`5,791 B`, dưới xa giới hạn cắt `12 KB` của Antigravity; file `memir/plugin/rules/AGENTS.md` độc lập chỉ **`3.1 KB`**).
- Snapshot `SessionStart`: **`<= 1.5 KB`** (bơm 1 lần đầu phiên).

</details>

---

## 3 MCP Tool & 26 Helper nạp sẵn

| Tác vụ | Tool nên dùng | Lý do |
|---|---|---|
| **Đọc `1–2` file nhỏ (`<= 800` dòng) hoặc khoảng dòng đã biết** | Built-in `read_file` (song song) | Allowlist cục bộ (**0 ms cloud review**, 46 KB inline) |
| **Bản đồ call-tree, tìm `callers:<sym>`, `handoff:<task>`, `stale`/`lint`/`memory`** | **`cm_read(op="map", ...)`** (`readOnlyHint: true`) | Bản đồ MemIR v1.1 thuần ASCII (`<= 8.8 KB`), `0` ghi đĩa, `0` exec |
| **`>= 2` tìm kiếm, outline, cắt lát hàm/dòng, hoặc `git diff` chia quota** | **`cm_read`** (`readOnlyHint: true`, không `exec`) | Schema phẳng chỉ đọc 100%; an toàn cho Plan Mode, auto-allow & model nhỏ |
| **`>= 2` hunk/file trong 1 lượt, hoặc sửa + `verify`** | `py_exec`: `apply_edits`, `undo_edits` | Cú pháp `old`/`new` linh hoạt, atomic hoặc `best_effort=True`, tự căn indent |
| **`>= 2` lệnh build/lint/test hoặc chạy gói trong `.venv`** | `py_exec`: `run_checks`, `use_venv`, `venv_exec` | Chạy song song, tự nhận `.venv` gần nhất, diệt sạch cây tiến trình khi timeout |
| **Xóa RAM cũ + chạy code mới trong 1 lượt** | `py_exec(..., reset=True)` (hoặc `py_reset`) | Dọn biến cũ mà không mất thêm 1 vòng gọi tool |

### Chi tiết các nhóm Helper nạp sẵn

1. **Tìm kiếm & Git chia quota (`batch_search`, `grep`, `find_files`, `fuzzy_files`, `git`, `git_diff_summary`)**
   - Dùng `rg --hidden` + `git ls-files -co --exclude-standard -z` (fallback Python thuần đồng nhất trên mọi OS).
   - `git()` chỉ cho phép các lệnh đọc an toàn với cờ hardened (`-c core.fsmonitor=false`, `GIT_OPTIONAL_LOCKS=0`).
   - `git_diff_summary(rev="HEAD", paths=None, max_bytes=7800, stat_only=False)` quét `--numstat -z`, gom nhóm thư mục khi `> 25` file, bỏ qua diff lockfile (`package-lock.json`, `*.lock`, `*.min.js`, `_audit_snapshot/*`) và chia đều dung lượng hunk cho các file code.
2. **AST & Outline đa ngôn ngữ + Cắt đoạn (`outline`, `read_slices`)**
   - Parse `ast` thật cho Python `.py`, kết hợp bộ trích xuất nhẹ cho TypeScript/JavaScript, Vue/Svelte/HTML, CSS/SCSS, Luau/Lua, Go, Rust, C/C++/C#/Java, GDScript, Shell/PowerShell, Markdown, JSON/YAML/TOML.
3. **Sửa nhiều file Atomic linh hoạt & Hoàn tác (`apply_edits`, `undo_edits`)**
   - Hỗ trợ mọi dạng truyền tự nhiên: phẳng `{"path": "a.py", "old": "...", "new": "..."}`, nhiều hunk `hunks`/`edits`/`changes`, alias `target`/`old`/`old_str`/`search` & `replacement`/`new`/`new_str`/`replace`, tuple `(old, new)` hoặc dict `{path: hunks}`.
   - Kiểm tra toàn bộ trên RAM trước khi ghi (hoặc `best_effort=True`), giữ nguyên `CRLF/LF` + `UTF-8 BOM`, tự cứu lệch dòng (`<= 50` dòng) & lệch thụt lề, in sẵn ngữ cảnh `±1` dòng khi trùng nhiều vị trí, và hoàn tác tức thì bằng `undo_edits()`.
4. **Kiểm tra song song & Tự nhận `.venv` (`run_checks`, `use_venv`, `venv_exec`)**
   - `run_checks(..., use_venv=True)` tự dò `.venv`/`venv` gần nhất, đưa `Scripts`/`bin` lên đầu `PATH` (kể cả khi unwrap binary trực tiếp trên Windows), xóa ANSI và diệt cả cây tiến trình con (`taskkill /F /T` / `os.killpg`) khi timeout.
   - `use_venv(path)` bật `PATH`/`VIRTUAL_ENV` và kiểm tra khớp Python minor trước khi nạp `site-packages`; `venv_exec(code, venv=...)` chạy thẳng bằng binary Python trong `.venv` (an toàn tuyệt đối với gói C-extension).
5. **Bản đồ MemIR v1.1, Callers, Handoff, Bộ nhớ phiên & Bộ dịch chọn lọc (`repo_map`, `slice_symbol`, `find_symbol_callers`, `update_map_summaries`, `pack_handoff`, `lint_symbol_names`, `apply_memory_delta`, `compile_ir`)**
   - Tích hợp trọn vẹn chuẩn IR 2 chiều ngay trong `cm_read(op="map"|"slices")` và nạp sẵn trong `py_exec` (chi tiết ngay bên dưới).
6. **RAM sống, Hot-Reload & Chống tràn Spill (`state`, `grep_out`, `read_json`, `tree`, `strip_ansi`)**
   - Biến và module giữ nguyên qua nhiều lượt; mọi file `.py` cục bộ **và chính `cm_helpers.py`** tự hot-reload khi sửa mà không mất biến RAM.
   - Ngân sách chung `8,800 B` UTF-8 cho `stdout + stderr + value` đảm bảo 0 spill, bản gốc lưu nguyên trong `_last_out` / `_last_err` (lọc lại bằng `grep_out(...)`).

<details>
<summary><b>Ví dụ gọi <code>py_exec</code> thực tế</b></summary>

**1. Gom tìm kiếm + kiểm kê diff trong 1 lượt:**
```python
print(batch_search([
    {"type": "regex", "pattern": r"def\s+handle_", "file_type": "py", "output_mode": "files_with_matches"},
    {"type": "fuzzy", "pattern": "AuthService"},
    {"type": "git", "pattern": "status --short"},
]))
print(git_diff_summary("HEAD", stat_only=True))
```

**2. Sửa nhiều file atomic + chạy kiểm tra ngay trong 1 lượt:**
```python
print(apply_edits([
    {"path": "src/a.py", "old": "TIMEOUT = 30", "new": "TIMEOUT = 60"},
    {"path": "src/b.py", "hunks": [("old_fn()", "new_fn()")], "start_line": 10, "end_line": 35},
], verify="pytest -q"))
```

**3. Chạy code trong `.venv` dự án + chạy bộ check song song:**
```python
print(venv_exec("import PIL, anyio; print(PIL.__version__)"))
print(run_checks(["pytest -q", "ruff check ."]))
```

</details>

---

## MemIR v1.1 — Chuẩn IR Dự Án 2 Chiều & RepoMap

**MemIR** (`memir/`) là chuẩn lõi nén ngữ cảnh **Dual-Use Tokenizer-Native Project IR** 0 dependency, tích hợp sẵn trong `CodeModeAgy` (`cm_read` + `py_exec` + `cm_helpers.py`) và chạy được độc lập qua `memir/server.py` (`ir_read` + `ir_write`) hoặc `python -m memir`.

- **Ngữ pháp thuần ASCII 1-token (0 ký tự hộp Unicode):** Dùng `F`, `fn`, `cls`, `route`, `T`, `UI`, `<` (người gọi), `>` (hàm được gọi), `!RULE`, `!DONE`, `!BUG`, `!NEXT` và delta `~ / + / -`, đồng thời **giữ nguyên tên hàm/file/route thật** để LLM không phải dịch ngược khi sửa code.
- **Nén động 3 mức Zero-Spill (`<= 8,800 B`):**
  - **LOD 0 (Toàn dự án):** Cây nhóm/file kèm số dòng + các hàm trung tâm xếp hạng theo `in_degree * 2 + out_degree`.
  - **LOD 1 (Vùng/Truy vấn):** Chi tiết symbol trong thư mục chỉ định hoặc lân cận 1-hop (`< callers` / `> callees`) quanh từ khóa.
  - **LOD 2 (Delta):** Chỉ xuất dòng thay đổi `~ / + / -` kể từ `.memir/snapshot.json` trước đó.
- **Tier-1 Static Extractor (0 token) + Tier-2 Hash Cache & Bộ nhớ phiên (`.memir/`):**
  - Python dùng `ast` thật; JS/TS/MJS, Go, Rust, SQL/Prisma, OpenAPI, Luau/Lua, C-like dùng scanner tôn trọng `.gitignore`, sinh mã chuẩn `<mod>:<Class.func>` cắt lát trực tiếp qua `cm_read(op="slices", ranges=["mod:Class.func"])`.
  - `.memir/cache.json` lưu tóm tắt điện tín theo `body_sha1` từng hàm (tự gắn `[stale]` khi code đổi); `.memir/memory.ir` lưu `!RULE`/`!DECISION`/`!DONE`/`!BUG`/`!NEXT`; `pack_handoff(task)` đóng gói LOD 0/1 + quy tắc + thân hàm ngắn cho subagent hoặc khôi phục sau `/compact`.
- **Bộ dịch sinh code có chọn lọc (`TranslatorAdapter`):** Dịch `T ...` và `route ...` (`data_api`: SQL, Python dataclass, TypeScript interface, khung router & test; `scene_ci`: mẫu SDK domain riêng) với mặc định `dry_run=True`, ghi nguyên tử, khóa path traversal và **giữ nguyên 100% logic người dùng viết tay ngoài vùng `// @memir:begin` .. `// @memir:end`**.
- **Chuẩn đặt tên `<verb>_<entity>`:** `pattern="lint"` (`lint_symbol_names()`) cảnh báo các tên hàm mơ hồ (`handle`, `process`, `helper`, `utils`) để truy vấn 1 phát trúng ngay.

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
<summary><b>Cách gọi MemIR qua <code>cm_read</code>, <code>cm_helpers.py</code> CLI hoặc <code>memir</code> độc lập</b></summary>

```python
# Qua CodeModeAgy cm_read (chỉ đọc tĩnh 100%, không exec)
cm_read(op="map", cwd="/repo")                                 # Bản đồ LOD 0 toàn dự án
cm_read(op="map", cwd="/repo", pattern="callers:verify_token") # Tìm chính xác file:line gọi hàm
cm_read(op="map", cwd="/repo", pattern="handoff:fix jwt bug")  # Đóng gói ngữ cảnh bàn giao subagent
cm_read(op="map", cwd="/repo", pattern="stale")                # stale / lint / memory / delta
cm_read(op="slices", cwd="/repo", ranges=["auth:verify_token", "api:handle_login"])
```

```bash
# Qua Sandbox CLI đi kèm plugin CodeModeAgy
python ~/.gemini/config/plugins/code-mode/cm_helpers.py --cwd /repo map --callers verify_token
python ~/.gemini/config/plugins/code-mode/cm_helpers.py --cwd /repo map --handoff "fix jwt bug"

# Qua CLI / MCP server MemIR độc lập
python -m memir --cwd /repo map
python -m memir --cwd /repo compile --adapter data_api --target-dir gen --dry-run
python -u /path/to/CodeModeAgy/memir/server.py   # MCP độc lập ir_read (1,010B) + ir_write (941B)
```

</details>

---

## Hỗ trợ `/swarm` & Terminal Sandbox CLI

`CodeModeAgy v1.1.2` được thiết kế chuẩn cho phiên **Antigravity `/swarm`** đa agent và môi trường bật **Terminal Sandbox**:

1. **Pool 16 phiên song song có LRU tự dọn (`server.py`):** Tối đa 16 worker chạy đồng thời trên tiến trình Python độc lập; khi đầy sẽ tự dọn phiên rảnh cũ nhất thay vì báo lỗi `Too many active sessions`.
2. **Tự cô lập khi đụng độ trên `default`:** Ngay cả khi 2 worker Swarm quên truyền `session="<tên>"` và gọi `py_exec` cùng lúc từ 2 worktree khác nhau, `server.py` tự tách worker thứ 2 sang phiên `wt_<worktree>` — không khóa lẫn nhau và không bao giờ ghi đè `cwd`/RAM.
3. **Tự nhận diện Swarm Worktree (`session_start.py`):** Phát hiện git worktree (file `.git`) và gắn sẵn dòng `Swarm worktree: <name> (pass session='<name>' + cwd on py_exec for parallel isolation)` ngay đầu phiên.
4. **CLI khép kín ngay trong thư mục Plugin (`~/.gemini/config/plugins/code-mode/cm_helpers.py`):** `--write` copy luôn `cm_helpers.py`, `session_start.py` và `memir/` vào thư mục plugin chính thức, giúp subagent Swarm hoặc terminal bật Sandbox vẫn dùng trọn bộ công cụ ngay cả khi MCP tắt:

```bash
# Bản đồ MemIR ASCII, truy vết callers và đóng gói handoff
python ~/.gemini/config/plugins/code-mode/cm_helpers.py --cwd /repo map --callers verify_token
python ~/.gemini/config/plugins/code-mode/cm_helpers.py --cwd /repo map --handoff "refactor auth"

# Trích xuất outline ký hiệu
python ~/.gemini/config/plugins/code-mode/cm_helpers.py outline src/app.py src/service.ts

# Tìm kiếm gom lô (hỗ trợ --cwd và --stdin tránh lỗi escape ngoặc shell)
echo '[{"type":"text","pattern":"TODO"}]' | python ~/.gemini/config/plugins/code-mode/cm_helpers.py --cwd /repo search --stdin

# Đọc đoạn dòng hoặc mã hàm chuẩn (path:start-end hoặc mod:Class.fn)
python ~/.gemini/config/plugins/code-mode/cm_helpers.py --cwd /repo slices src/app.py:1-40,120-150

# Sửa nhiều file atomic từ stdin
cat edits.json | python ~/.gemini/config/plugins/code-mode/cm_helpers.py --cwd /repo edits --stdin --best-effort --verify "pytest -q"

# Chạy kiểm tra song song (tự kích hoạt .venv gần nhất)
python ~/.gemini/config/plugins/code-mode/cm_helpers.py --cwd /repo checks "pytest -q" "ruff check ."

# Tóm tắt git diff chia quota công bằng
python ~/.gemini/config/plugins/code-mode/cm_helpers.py --cwd /repo diff HEAD --stat-only
```

---

## Lệnh quản trị hàng ngày & Cấu hình

| Tác vụ | Lệnh |
|---|---|
| **Cài đặt / cập nhật (mặc định: `--split` + `--auto` an toàn)** | `python install_antigravity.py --write --auto` |
| **Khóa cứng Read-Only (chỉ mở `cm_read` tĩnh, ẩn hẳn `py_exec`)** | `python install_antigravity.py --write --readonly` |
| **Chế độ tối giản 2 tool (chỉ mở `py_exec` + `py_reset`)** | `python install_antigravity.py --write --minimal` |
| **Khóa chế độ Lazy (miễn nhiễm eager eviction)** | `python install_antigravity.py --write --lazy` |
| **Khóa chế độ Eager (gọi thẳng `mcp_code-mode_py_exec`)** | `python install_antigravity.py --write --eager` |
| **Kiểm tra sức khỏe toàn diện (schema, sandbox CLI, xung đột, RPC)** | `python install_antigravity.py --doctor` |
| **Chạy thử (chỉ in cấu hình JSON, không ghi đĩa)** | `python install_antigravity.py` |
| **Gỡ cài đặt sạch (tự sao lưu config & plugin)** | `python install_antigravity.py --uninstall` |

### Chế độ `--auto` an toàn (Phòng ngừa `tool py_exec is not enabled`)

Antigravity áp hạn mức token chung (`customization_budget`) cho tổng skills + subagents + eager MCP schemas. Khi vượt trần, Antigravity **loại bỏ (evict)** tool `eager` (`tool py_exec is not enabled for server code-mode`) trong khi vẫn giữ tool `lazy`.

- **Tự chọn lúc cài (`--auto`, mặc định):** Quét toàn bộ MCP server global + plugin đang bật. Chọn **`eager`** khi máy gọn (`< 8` MCP, không có `agy-fast`, `< 4` eager tool khác) và tự chuyển **`lazy`** khi máy nhiều MCP (`>= 8` MCP, có `agy-fast`, hoặc `>= 4` eager tool khác). Vì schema `py_exec` phẳng 100% (`code: string`), chế độ `lazy` qua `call_mcp_tool` **không bao giờ lỗi tham số JSON** và tốn **0 B** ngân sách Eager.
- **Theo dõi chỉ đọc ở `SessionStart` (`< 3 ms`):** Không bao giờ tự ý sửa ngầm `mcp_config.json`. Nếu `py_exec` đang ở `eager` mà sau này bạn cài thêm MCP vượt ngưỡng, snapshot đầu phiên sẽ nhắc 1 dòng `[code-mode eager-risk]` để bạn chạy `python install_antigravity.py --write --auto`.

<details>
<summary><b>Biến môi trường hỗ trợ</b></summary>

| Biến môi trường | Giá trị / Mặc định | Công dụng |
|---|---|---|
| `CODEMODE_MODE` | `split` (mặc định) \| `readonly` \| `minimal` | Chọn bộ tool: tách quyền 3 tool (`cm_read` + `py_exec` + `py_reset`), chỉ đọc cứng (`cm_read`), hoặc tối giản 2 tool |
| `CODEMODE_TOOL_LOADING` | `auto` (mặc định) \| `eager` \| `lazy` | Ghi đè chế độ nạp tool khi chạy `install_antigravity.py --write` |
| `CODE_MODE_ALLOW_OUTSIDE_CWD` | `0` (mặc định) \| `1` | Cho phép `apply_edits` ghi ra ngoài `cwd` (mặc định chặn, gồm cả symlink escape và `.git`) |
| `MEMIR_WORKSPACE_ROOT` | *(trống)* \| `<dir>` | Tùy chọn khóa cứng thư mục gốc cho `memir/server.py` độc lập (tương đương `--workspace-root <dir>`) |
| `PYTHONUTF8` | `1` (tự bật trong worker) | Đảm bảo xuất nhập UTF-8 sạch trên console/pipe Windows |

</details>

---

## Tuân thủ chính sách & An toàn

- **Chỉ dùng giao diện chính thức:** Xây dựng hoàn toàn trên API mở rộng chuẩn của Antigravity (`mcp_config.json`, `plugin.json`, `hooks.json`, `rules/AGENTS.md`) và MCP stdio JSON-RPC `2025-06-18`. Không patch binary client, không lách kiểm duyệt an toàn.
- **Minh bạch biên thực thi (`py_exec` vs `cm_read`):** `readOnlyHint: true` trên `cm_read` và `ir_read` là metadata giúp host xử lý chính sách/UX — **không phải sandbox bảo mật cấp OS**. Ở tầng server, `cm_read`/`ir_read` cam kết 0 `exec()` và 0 ghi đĩa, còn cờ `--readonly` gỡ hẳn `py_exec`/`ir_write` khỏi `tools/list` và từ chối mọi yêu cầu gọi. Ở chế độ mặc định `--split`, **`py_exec` thực thi Python ngang quyền user hệ điều hành** (cùng mức tin cậy với `run_command`); với repo không tin cậy hoặc môi trường tuân thủ nghiêm ngặt, hãy bật `--readonly` hoặc chạy trong container/VM của OS.
- **Khóa phạm vi workspace, chống symlink/junction & bảo vệ `.git`:** `apply_edits`, `read_slices`, `outline`, `cm_read` cùng toàn bộ đọc/ghi của `memir/` (`ensure_within_root`, `atomic_write_text`, `read_slice_text`, `discover_files`, `ir_write`) đều giải quyết symlink & Windows directory junction (`realpath()` tới thư mục cha gần nhất), chuẩn hóa chữ hoa/thường, chặn `../`, đường dẫn tuyệt đối ngoài workspace, byte NUL, Windows ADS (`file:stream`) và **chặn đọc/ghi vào `.git/`** (gồm cả `.git.` đuôi chấm trên Windows). Bản `memir/server.py` độc lập hỗ trợ thêm `--workspace-root <dir>` (`MEMIR_WORKSPACE_ROOT`) và giới hạn trần `256 KB` payload ghi.
- **Bộ dịch chống injection & lệnh `git` chỉ đọc cứng hóa:** Các bộ dịch MemIR (`data_api`, `scene_ci`) mặc định `dry_run=True`, từ chối ghi đè file thiếu marker `@memir:begin..end`, đồng thời lọc nghiêm ngặt định danh SQL/Python/TypeScript, escape JSON cho route JS và lọc tên biến môi trường/dự án trong YAML CI chống chèn mã. `git()` và `git_diff_summary()` chỉ cho phép lệnh đọc với `GIT_OPTIONAL_LOCKS=0`, `-c core.fsmonitor=false`, `-c protocol.ext.allow=never`.
- **100% cục bộ & 0 dependency:** Không cài gói `pip`, không gửi telemetry, không tự tải/ghi đè code ngầm qua mạng, không có hook chặn từng bước (`SessionStart` luôn fail-open).

---

## Câu hỏi thường gặp (FAQ)

<details>
<summary><b>Đánh đổi kiến trúc (Trade-offs): <code>cm_read + py_exec</code> khác gì so với server thuần multi-tool tĩnh?</b></summary>

- **Thao tác chỉ đọc (`cm_read`)** dùng JSON Schema tĩnh phẳng không `exec()` (`readOnlyHint: true`) → host có thể tự động cho phép `cm_read` trong khi hỏi duyệt `py_exec`, model nhỏ không cần sinh Python khi khám phá code, và cờ `--readonly` khóa chỉ đọc cứng 100% ở tầng MCP.
- **Thao tác ghi & tính toán (`py_exec`)** dùng chung 1 cửa thực thi Python thay vì tách riêng từng quyền giữa sửa file và chạy shell. Nếu môi trường của bạn bắt buộc duyệt từng hunk trên giao diện `edit_file` gốc hoặc tách quyền ghi/shell độc lập ở tầng host, hãy bật `--readonly` để mọi thao tác đọc chạy qua `cm_read` còn mọi thao tác ghi giữ nguyên trên `edit_file` / `run_command` gốc.

</details>

<details>
<summary><b>Tại sao dùng 3 tool (<code>cm_read</code> + <code>py_exec</code> + <code>py_reset</code>) thay vì tách 5+ MCP tool rời?</b></summary>

Đóng gói 26 helper (cùng trọn bộ lõi MemIR v1.1 RepoMap) trong 3 tool schema phẳng giúp giảm dung lượng schema mỗi lượt LLM **~1.9 lần** (`2,779 B` so với `5,222 B`, hoặc `1,171 B` ở `--readonly`), giữ mọi tool dưới ngưỡng `1,280 B` Eager của Antigravity, tránh hoàn toàn lỗi hỏng mảng JSON lồng nhau khi chạy Lazy, và cho phép gộp bản đồ call-graph + tìm kiếm + phân tích + sửa nhiều file + verify vào 1 lượt gọi duy nhất trong khi giữ dữ liệu trung gian trên RAM.

</details>

<details>
<summary><b>Vì sao Antigravity báo <code>tool py_exec is not enabled for server code-mode</code>?</b></summary>

Khi bật nhiều MCP server và skills cùng lúc (hoặc cài chồng `agy-fast` cùng `code-mode`), `customization_budget` của Antigravity sẽ evict các tool `eager` thay vì tự hạ xuống `lazy`. Chỉ cần chạy 1 lệnh:

```bash
python install_antigravity.py --write --auto   # hoặc --lazy
```
Sau đó mở **New Chat** là hoạt động ổn định vĩnh viễn.

</details>

<details>
<summary><b>Có nên bật song song <code>CodeModeAgy</code> và <code>agy-fast</code> cùng lúc không?</b></summary>

Không nên — bật đồng thời cả hai làm tốn gấp đôi hạn mức Eager, chạy trùng 2 hook `SessionStart` và nạp 2 file `AGENTS.md` điều hướng chồng chéo nhau. Nên chọn 1 cái để dùng chính; nếu cần giữ cả hai cài trên máy thì tắt bớt 1 plugin hoặc để `CodeModeAgy` ở chế độ `--lazy`.

</details>

<details>
<summary><b><code>CodeModeAgy</code> có thay thế <code>read_file</code> hay <code>edit_file</code> gốc không?</b></summary>

Không — nó bổ trợ theo mô hình hybrid. `read_file` gốc nằm trong allowlist cục bộ 0 ms của Antigravity nên `AGENTS.md` giữ nguyên việc đọc `1–2` file nhỏ (`<= 800` dòng) và xem ảnh trên `read_file`, còn tìm kiếm lô, outline file lớn, sửa nhiều file + `verify`, check `.venv` song song và phân tích giữ RAM đi qua `py_exec`.

</details>

<details>
<summary><b>Các worker <code>/swarm</code> chạy song song tránh đè RAM và worktree của nhau thế nào?</b></summary>

Mỗi worker truyền `session="<tên-worker>"` (được `SessionStart` gợi ý tự động với git worktree) và `cwd` riêng để chạy trên tiến trình Python tách biệt (tối đa 16 phiên tự dọn LRU). Kể cả khi 2 worker quên truyền `session` và đụng nhau trên `default` từ 2 worktree khác nhau, `server.py` sẽ tự tách sang phiên `wt_<tên>`. Worker nên dùng `reset=True` trên `py_exec` (hoặc `py_reset(session="<tên>")`), không gọi `session="*"`.

</details>

---

## Phát triển & Kiểm thử

```bash
# Chạy trọn bộ 39 nhóm test MCP JSON-RPC, Swarm, .venv, diff, slices và sandbox CLI
python -u test_client.py

# Chạy bộ 10 nhóm test MemIR v1.1.2 (call-graph, hash cache, handoff, bộ dịch, bảo mật & MCP)
python -u tests/test_memir.py

# Chạy bộ tái lập benchmark độc lập trên fixture chuẩn hoặc repo OSS bất kỳ
python -u benchmarks/repro_agent_bench.py generate-fixture ./repro_fixture --modules 48
python -u benchmarks/repro_agent_bench.py run-local ./repro_fixture --target compute_invoice_total

# Kiểm tra cài đặt cục bộ, ngân sách schema, sandbox CLI và handshake sống
python -u install_antigravity.py --doctor
```

GitHub Actions CI tự động kiểm thử mọi lần push trên **ma trận 5 môi trường** (`ubuntu-latest` & `windows-latest` × Python `3.10` & `3.12`, cùng `macos-latest` × Python `3.12`), chạy đủ `test_client.py`, `tests/test_memir.py` và `install_antigravity.py --write && --doctor`.

## Giấy phép

Giấy phép MIT — xem [LICENSE](LICENSE).
