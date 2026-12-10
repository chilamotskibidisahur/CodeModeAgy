<div align="center">

# ⚡ CodeModeAgy

**Giảm 68% số lượt gọi tool và tới 42% token quota cho AI coding agent — hoàn toàn 0 dependency.**

[![CI](https://github.com/memir-dev/CodeModeAgy/actions/workflows/ci.yml/badge.svg)](https://github.com/memir-dev/CodeModeAgy/actions/workflows/ci.yml)
[![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-3776AB?logo=python&logoColor=white)](#cài-đặt-nhanh)
[![Version 1.1.2](https://img.shields.io/badge/version-1.1.2-2ea44f)](#3-mcp-tool--26-helper-nạp-sẵn)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-zero-38BDF8)](#bảo-mật--biên-thực-thi)
[![Privacy Policy](https://img.shields.io/badge/privacy-100%25%20local%20%C2%B7%200%20telemetry-2ea44f)](PRIVACY.md)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

[English](README.md) · Tiếng Việt · [Cài đặt nhanh](#cài-đặt-nhanh) · [Benchmark](BENCHMARKS.md) · [Tool & MemIR](#3-mcp-tool--26-helper-nạp-sẵn) · [Swarm & CLI](#hỗ-trợ-swarm--terminal-sandbox-cli) · [Quyền riêng tư](PRIVACY.md) · [Bảo mật](SECURITY.md) · [FAQ](#câu-hỏi-thường-gặp-faq)

</div>

<p align="center">
  <img src="docs/demo.svg" width="960" alt="Cách CodeModeAgy & MemIR tỉa repo 306 file thành call-tree 1-hop và vá + test trong 1 lượt gọi" />
</p>

Một [MCP](https://modelcontextprotocol.io/) server cục bộ kết hợp **bản đồ RepoMap thuần ASCII chỉ đọc (`cm_read`)** với **phiên Python REPL sống (`py_exec`)** chỉ trong **3 tool schema phẳng (`2.7 KB` tổng)**. Thiết kế tối ưu cho **Google Antigravity**, và chạy mượt ngay lập tức với **Claude Code, Cursor, Codex cùng mọi MCP stdio host chuẩn**.

- **Chấm dứt đốt lượt gọi tuần tự:** Gom tìm kiếm lô, sửa nhiều file atomic và chạy bộ test `.venv` song song vào **1 lượt gọi duy nhất** (`-68%` work calls, `-31%` lượt LLM trong benchmark dựng dự án thực tế).
- **Nắm trọn monorepo 300+ file không tràn context:** Lõi **MemIR** tích hợp sẵn nén monorepo `10.77 MB` xuống `8.6 KB` call-graph thuần ASCII (`141 ms` warm, giảm `-42.1%` token quota).
- **Tách quyền an toàn mặc định:** `cm_read` chỉ đọc tĩnh và không `exec()` (`readOnlyHint: true`, an toàn cho Plan Mode & auto-allow). Cần khóa chỉ đọc tuyệt đối? Truyền `--readonly` để gỡ hẳn `py_exec`.
- **Không cần `pip install`, 0 telemetry:** 100% thư viện chuẩn Python `>= 3.8`.

---

## Tóm tắt Benchmark

Toàn bộ số liệu bên dưới được bóc trực tiếp từ log `transcript_full.jsonl` của agent thật (độ chính xác 100% ở cả 2 nhánh). Xem đầy đủ cả 5 bảng chi tiết, tách từng giai đoạn và kết quả đo tokenizer Gemini thật tại **[BENCHMARKS.md](BENCHMARKS.md)**.

| Kịch bản Benchmark | Baseline (Tool gốc) | **CodeModeAgy** | Chênh lệch |
|---|---:|---:|---:|
| **Dựng trọn 2 dự án thật** *(~3.6k LOC, Python + Node.js, 26/26 tests)* | `50` work calls · `29` lượt · `1.87M` tok | **`16` work calls · `20` lượt · `1.26M` tok** | **`-68.0%` calls · `-31.0%` lượt · `-37.1%` cache · `-15.8%` time** |
| **Kiểm toán lạnh Monorepo 306 file (`10.77 MB`)** *(100% chính xác)* | `9` calls · `7` lượt · `74.2k` billable eq | **`2` calls · `4` lượt · `42.9k` billable eq** | **`-77.8%` calls · `-42.1%` quota · nén `1,283.7×`** |
| **Tìm kiếm & Mega-diff 147 file trên Monorepo thật** | `5.52 s` tìm kiếm · diff bị cắt cụt | **`117.4 ms` tìm kiếm · `144/144` (100%) diff** | **nhanh gấp `47×` · `0` spill ra đĩa (trần `<= 8.8 KB`)** |

> **Giới hạn trung thực (chỗ nó KHÔNG tốt hơn):**
> - **Repo siêu nhỏ (`<= 8` file):** Đọc thẳng bằng `read_file` song song nhanh hơn dựng RepoMap (`AGENTS.md` chỉ ưu tiên `cm_read(op="map")` từ `>= 15` file trở lên).
> - **Model nhỏ (`flash-lite`):** Dễ đi tắt trên `py_exec` (`77%` vs `100%` độ chính xác); nên chạy chế độ `--readonly` (chỉ mở `cm_read`).
> - **`callers:` tĩnh là công cụ điều hướng, không phải type-checker:** Không thể chứng minh dynamic dispatch (`getattr`, bảng dispatch), callback truyền tham chiếu hay import đổi tên — luôn kiểm chứng refactor quan trọng bằng type-checker và bộ test.
> - **Benchmark do tác giả đo:** Bạn có thể tự kiểm chứng độc lập trên OS, model và repo công khai bất kỳ bằng bộ harness 0 dependency đi kèm:
>   ```bash
>   python -u benchmarks/repro_agent_bench.py generate-fixture ./repro_fixture --modules 48
>   python -u benchmarks/repro_agent_bench.py run-local ./repro_fixture --target compute_invoice_total
>   python -u benchmarks/repro_agent_bench.py score-transcripts baseline.jsonl candidate.jsonl
>   ```

---

## Cài đặt nhanh

**Yêu cầu:** Python `>= 3.8` (không cần `pip install`). Tùy chọn: [ripgrep (`rg`)](https://github.com/BurntSushi/ripgrep) để tìm nhanh hơn nữa (tự fallback Python thuần tôn trọng `.gitignore`).

### Claude Code, Cursor, Codex & Mọi MCP Stdio Host

Clone repo và gắn `server.py` (đầy đủ 3 tool tách quyền) hoặc `memir/server.py` (chỉ MemIR độc lập 2 tool `ir_read` + `ir_write`, `1,951 B`) vào cấu hình MCP:

```bash
git clone https://github.com/memir-dev/CodeModeAgy.git
```

```json
{
  "mcpServers": {
    "code-mode": {
      "command": "python",
      "args": ["-u", "/path/to/CodeModeAgy/server.py", "--workspace-root", "/path/to/your/project"]
    }
  }
}
```

*(Thêm `"--readonly"` vào `args` để gỡ hẳn `py_exec` và chỉ mở `cm_read` tĩnh; bỏ `"--workspace-root"` nếu bạn làm việc trên nhiều repo cùng lúc. Xem [PRIVACY.md](PRIVACY.md) và [SECURITY.md](SECURITY.md) cho cấu hình siết chặt với Claude Desktop / Claude Code.)*

### Google Antigravity (Đầy đủ Plugin + Hook `SessionStart` + Sandbox CLI)

**Clone & cài thủ công (khuyên dùng nếu muốn đọc code trước khi chạy):**
```bash
git clone https://github.com/memir-dev/CodeModeAgy.git
cd CodeModeAgy
python install_antigravity.py --write --auto
python install_antigravity.py --doctor
```

<details>
<summary><b>Lệnh cài nhanh 1 dòng (PowerShell / Bash) & Khóa chế độ Eager/Lazy</b></summary>

**Windows (PowerShell):**
```powershell
irm https://raw.githubusercontent.com/memir-dev/CodeModeAgy/main/install.ps1 | iex
```

**macOS / Linux:**
```bash
curl -fsSL https://raw.githubusercontent.com/memir-dev/CodeModeAgy/main/install.sh | sh
```

**Các cờ cấu hình (tự lưu qua các lần cập nhật):**
```bash
python install_antigravity.py --write --readonly  # Khóa chỉ đọc cứng: chỉ mở cm_read tĩnh
python install_antigravity.py --write --lazy      # Khóa Lazy (0 B ngân sách Eager; miễn nhiễm eviction)
python install_antigravity.py --write --eager     # Khóa Eager (gọi thẳng mcp_code-mode_py_exec)
python install_antigravity.py --uninstall         # Gỡ sạch (tự sao lưu config & plugin)
```

> **Chế độ `--auto` an toàn:** Tự chọn `eager` trên máy gọn (`< 8` MCP server) và `lazy` (`call_mcp_tool`) trên máy nhiều MCP (`>= 8` server) để không bao giờ bị evict khi chạm trần `customization_budget`. Khởi động lại Antigravity hoặc mở **New Chat** sau khi cài.

</details>

---

## Cơ chế hoạt động

```text
  1–2 file nhỏ đã biết đường dẫn (<= 800 dòng) ──► Built-in read_file (song song, 0 ms local allowlist)
  Repo vừa/lớn (>= 15 file) / callers / handoff──► cm_read(op="map") (chỉ đọc tĩnh, MemIR ASCII call-tree)
  >= 2 tìm kiếm / outline / cắt lát / diff     ──► cm_read(op="search"|"outline"|"slices"|"diff") (0 exec)
  >= 2 sửa + verify / check .venv / xử lý RAM  ──► py_exec (26 helper, RAM sống, auto .venv)
  Swarm worker song song (share / branch)      ──► py_exec(session="<worker>", cwd="<worktree>") hoặc tự wt_*
  Subagent / Terminal Sandbox (không có MCP)   ──► python ~/.gemini/config/plugins/code-mode/cm_helpers.py <cmd>
```

| Thành phần | Đường dẫn | Vai trò |
|---|---|---|
| **MCP Stdio Server** | [server.py](server.py) | JSON-RPC 2.0 đa luồng (`cm_read` + `py_exec`/`py_reset`; `--split` / `--readonly` / `--minimal`), pool 16 phiên LRU |
| **Lõi MemIR v1.1** | [memir/](memir/) · [memir/server.py](memir/server.py) | RepoMap thuần ASCII, call-graph, hash cache & bộ nhớ phiên `.memir/`, `pack_handoff`, bộ dịch chọn lọc (`data_api`, `scene_ci`), MCP & CLI độc lập |
| **Worker REPL Sống** | [worker.py](worker.py) | Python REPL riêng từng phiên, ngân sách chung `8,800 B` (`_last_out`/`_last_err`), tự hot-reload `.py` cục bộ + `cm_helpers.py`, bắt stack khi timeout |
| **26 Helper + CLI** | [cm_helpers.py](cm_helpers.py) | Toàn bộ 26 helper nạp sẵn + CLI khép kín (`map`, `outline`, `search`, `slices`, `edits`, `checks`, `diff`) |
| **Hook & Luật định tuyến** | [session_start.py](session_start.py) · [plugin/rules/AGENTS.md](plugin/rules/AGENTS.md) | Snapshot `SessionStart` `<= 1.5 KB` không khóa pipe + bộ luật điều hướng hybrid gọn (`~5.9 KB`) |

---

## 3 MCP Tool & 26 Helper nạp sẵn

| Tác vụ | Tool nên dùng | Điểm nổi bật |
|---|---|---|
| **Bản đồ call-tree, `callers:<sym>`, `handoff:<task>`, `stale`/`lint`/`memory`** | **`cm_read(op="map")`** (`1,171 B`, chỉ đọc) | Bản đồ MemIR thuần ASCII (`<= 8.8 KB`), `0` ghi đĩa, `0` exec, `callers:` sạch docstring/comment |
| **`>= 2` tìm kiếm, outline, cắt lát `file:fn`/dòng, hoặc `git diff` chia quota** | **`cm_read`** (`readOnlyHint: true`) | Đường dẫn tương đối gọn + dòng tổng `# [N files]`, cắt nhanh `file.ext:fn` không quét cả repo, hiện đủ 100% file trên mega-diff 140+ file |
| **`>= 2` hunk/file trong 1 lượt, hoặc sửa + `verify`** | **`py_exec`**: `apply_edits`, `undo_edits` (`1,140 B`) | Cú pháp `old`/`new` linh hoạt, atomic trên RAM hoặc `best_effort=True`, giữ CRLF/BOM, tự căn indent |
| **`>= 2` lệnh build/lint/test hoặc chạy gói trong `.venv`** | **`py_exec`**: `run_checks`, `use_venv`, `venv_exec` | Chạy song song, tự kích hoạt `.venv` gần nhất, diệt sạch cây tiến trình khi timeout |
| **Xóa RAM cũ + chạy code mới trong 1 lượt** | **`py_exec(..., reset=True)`** / `py_reset` (`468 B`) | Dọn biến cũ không tốn thêm lượt gọi |

### Lõi MemIR v1.1 tích hợp sẵn (Chuẩn IR Dự Án 2 Chiều & Bộ dịch chọn lọc)

```text
@proj myapp | stack:py,sqlite | profile:web
F src/auth.py (4 sym, 118L) | token verify & session guard
  fn auth:verify_token(tok, secret) L14-48 < api:handle_login > crypto:hmac_check | verify signed jwt
  route POST /v1/login L52-84 > auth:verify_token, db:load_user | issue session token
T users(id int pk, email text unique, role text)
!RULE never log raw bearer tokens
!NEXT add rate limit to POST /v1/login
```

- **Nén động 3 mức Zero-Spill (`<= 8,800 B`):** LOD 0 (toàn cảnh + nút nóng `in_degree*2 + out_degree`), LOD 1 (lân cận 1-hop theo truy vấn), LOD 2 (delta `~ / + / -` so với `.memir/snapshot.json`).
- **Hash Cache & Bộ nhớ phiên `.memir/`:** `.memir/cache.json` gắn mô tả theo `body_sha1` (tự báo `[stale]` khi code đổi); `.memir/memory.ir` lưu `!RULE`/`!DECISION`/`!DONE`/`!BUG`/`!NEXT`; `pack_handoff(task)` đóng gói ngữ cảnh + thân hàm ngắn cho subagent hoặc khôi phục sau `/compact`.
- **Bộ dịch chọn lọc (`TranslatorAdapter`):** Dịch `T` / `route` (`data_api`: SQL, Python dataclass, TypeScript interface, router & test khung; `scene_ci`: mẫu CI workflow / 3D manifest) với mặc định `dry_run=True` và **khối `@memir:begin .. @memir:end` không bao giờ ghi đè code viết tay**.

<details>
<summary><b>Ví dụ gọi <code>cm_read</code>, <code>py_exec</code> & <code>memir</code> độc lập</b></summary>

```python
# MemIR chỉ đọc tĩnh qua cm_read
cm_read(op="map", cwd="/repo")                                 # Bản đồ LOD 0 toàn dự án
cm_read(op="map", cwd="/repo", pattern="callers:verify_token") # Truy vết điểm gọi tĩnh
cm_read(op="map", cwd="/repo", pattern="handoff:fix jwt bug")  # Gói bàn giao subagent
cm_read(op="slices", cwd="/repo", ranges=["src/auth.py:verify_token", "api:handle_login"])

# Sửa nhiều file atomic + verify .venv trong 1 lượt py_exec
print(apply_edits([
    {"path": "src/a.py", "old": "TIMEOUT = 30", "new": "TIMEOUT = 60"},
    {"path": "src/b.py", "hunks": [("old_fn()", "new_fn()")], "start_line": 10, "end_line": 35},
], verify="pytest -q"))
```

```bash
# CLI hoặc MCP server MemIR độc lập (ir_read 1,010B + ir_write 941B)
python -m memir --cwd /repo map
python -m memir --cwd /repo compile --adapter data_api --target gen --dry-run
python -u /path/to/CodeModeAgy/memir/server.py --workspace-root /repo
```

</details>

---

## Hỗ trợ `/swarm` & Terminal Sandbox CLI

1. **Pool 16 phiên song song + tự cô lập (`server.py`):** Tối đa 16 worker `/swarm` chạy trên tiến trình Python độc lập có LRU tự dọn; các lượt đụng độ trên `default` từ 2 git worktree khác nhau tự tách sang `wt_<tên>`.
2. **CLI khép kín trong thư mục Plugin (`~/.gemini/config/plugins/code-mode/cm_helpers.py`):** `--write` đóng gói sẵn `cm_helpers.py`, `session_start.py` và `memir/` để subagent và Terminal Sandbox dùng trọn bộ công cụ ngay cả khi MCP tắt:

```bash
python ~/.gemini/config/plugins/code-mode/cm_helpers.py --cwd /repo map --callers verify_token
python ~/.gemini/config/plugins/code-mode/cm_helpers.py --cwd /repo search "files:TODO" "glob:*.py"
python ~/.gemini/config/plugins/code-mode/cm_helpers.py --cwd /repo slices src/app.py:1-40,120-150
python ~/.gemini/config/plugins/code-mode/cm_helpers.py --cwd /repo checks "pytest -q" "ruff check ."
python ~/.gemini/config/plugins/code-mode/cm_helpers.py --cwd /repo diff HEAD --stat-only
```

---

## Bảo mật & Biên thực thi

> **Tài liệu Quyền riêng tư & Bảo mật:** Xem đầy đủ **[Chính sách Quyền riêng tư (PRIVACY.md)](PRIVACY.md)** (0 thu thập dữ liệu, 0 telemetry, đối chiếu chính xác MCP tool annotations, lưu trữ/xóa cục bộ) và **[Chính sách Bảo mật (SECURITY.md)](SECURITY.md)** (cấu hình siết chặt cho Claude Desktop/Claude Code, báo cáo lỗ hổng).

- **Chặn mặc định file bí mật & credential:** `cm_read`, `ir_read`, `ir_write`, `apply_edits`, `find_files`, `fuzzy_files`, `grep`, `outline`, `read_slices`, `git_diff_summary` và `git()` tự động chặn các file nhạy cảm theo mặc định — `.env` / `.env.*` *(vẫn giữ các file mẫu như `.env.example`, `.env.sample`, `.env.template`)*, `*.pem`, `*.key`, `*.p12`, `*.pfx`, `*.jks`, `*.kdbx`, `id_rsa`, `id_ed25519`, `.npmrc`, `.pypirc`, `.netrc`, `.git-credentials`, `credentials.json`, `service-account*.json`, `client_secret*.json`, `secrets.{json,yaml,yml,toml,ini}`, và thư mục `.ssh`/`.aws`/`.gnupg`/`.kube` (đã xử lý xuyên symlink & Windows junction). Chỉ bật `CODEMODE_ALLOW_SECRETS=1` nếu bạn chủ động muốn đọc cục bộ.
- **Minh bạch biên thực thi (`py_exec` vs `cm_read`):** `readOnlyHint: true` trên `cm_read` và `ir_read` là metadata giúp host xử lý chính sách/UX — **không phải sandbox cấp OS**. Tầng server cam kết 0 `exec()` và 0 ghi đĩa trong `cm_read`/`ir_read`, còn cờ `--readonly` gỡ hẳn `py_exec`/`py_reset`/`ir_write` khỏi `tools/list` và từ chối mọi yêu cầu gọi. Ở chế độ mặc định `--split`, **`py_exec` chạy Python ngang quyền user hệ điều hành** (cùng mức tin cậy với shell); với repo không tin cậy hoặc môi trường tuân thủ chặt, hãy dùng `--readonly --workspace-root <dir>` hoặc chạy trong container/VM của OS.
- **Khóa phạm vi workspace, chống symlink/junction & `.git`:** Cả `server.py` và `memir/server.py` đều hỗ trợ `--workspace-root <dir>` (`CODEMODE_WORKSPACE_ROOT` / `MEMIR_WORKSPACE_ROOT`) để ghim chặt mọi thao tác trong 1 dự án. `apply_edits`, `read_slices`, `outline`, `cm_read` cùng toàn bộ đọc/ghi của `memir/` đều giải quyết symlink & Windows directory junction (gồm cả dangling junction qua `lexists()` + `realpath()`), so khớp `.git` không phân biệt hoa thường (chặn `.GIT` trên macOS và `.git.` đuôi chấm trên Windows), và chặn `../`, đường dẫn ngoài workspace, byte NUL, Windows ADS (`file:stream`). Bản `memir/server.py` độc lập áp thêm trần `256 KB` payload ghi.
- **Bộ dịch chống injection & `git` chỉ đọc cứng hóa:** Bộ dịch mặc định `dry_run=True`, chặn chèn marker `@memir:begin/end`, từ chối ghi đè file thiếu marker, lọc nghiêm định danh SQL/Python/TS, escape JSON cho route JS (dùng `hasOwnProperty`) và lọc tên env/dự án trong YAML CI. `git()` chỉ cho phép lệnh đọc, chặn đường dẫn file bí mật (như `HEAD:.env`), bật `GIT_OPTIONAL_LOCKS=0` và `-c core.fsmonitor=false`.
- **100% cục bộ & 0 dependency:** Không cài gói `pip`, không telemetry, không server từ xa, không gọi mạng ngầm, không patch binary client. Kết quả tool chỉ đi qua stdio JSON-RPC cục bộ tới MCP client bạn cấu hình.

<details>
<summary><b>Biến môi trường hỗ trợ</b></summary>

| Biến môi trường | Giá trị / Mặc định | Công dụng |
|---|---|---|
| `CODEMODE_MODE` | `split` (mặc định) \| `readonly` \| `minimal` | Chọn bộ tool: tách quyền 3 tool, chỉ đọc cứng (`cm_read`), hoặc tối giản 2 tool |
| `CODEMODE_WORKSPACE_ROOT` | *(trống)* \| `<dir>` | Khóa cứng thư mục gốc cho `server.py` (`--workspace-root`); tắt suy đoán `cwd` toàn cục & chặn ghi ngoài gốc |
| `CODEMODE_ALLOW_SECRETS` | `0` (mặc định) \| `1` | Ghi đè cho phép đọc/tìm/sửa file `.env` và khóa/credential bí mật (mặc định bị chặn) |
| `CODEMODE_TOOL_LOADING` | `auto` (mặc định) \| `eager` \| `lazy` | Ghi đè chế độ nạp tool Antigravity khi chạy `install_antigravity.py --write` |
| `CODE_MODE_ALLOW_OUTSIDE_CWD` | `0` (mặc định) \| `1` | Cho phép `apply_edits` ghi ra ngoài `cwd` (mặc định chặn; bị vô hiệu khi bật `CODEMODE_WORKSPACE_ROOT`) |
| `MEMIR_WORKSPACE_ROOT` | *(trống)* \| `<dir>` | Khóa cứng thư mục gốc cho `memir/server.py` độc lập (`--workspace-root`) |
| `PYTHONUTF8` | `1` (tự bật trong worker) | Đảm bảo xuất nhập UTF-8 sạch trên console/pipe Windows |

</details>

---

## Câu hỏi thường gặp (FAQ)

<details>
<summary><b><code>cm_read + py_exec</code> khác gì so với MCP server thuần multi-tool tĩnh?</b></summary>

- **Chỉ đọc (`cm_read`)** dùng JSON Schema tĩnh phẳng không `exec()` (`readOnlyHint: true`) giúp host auto-allow khám phá code trong khi hỏi duyệt `py_exec`, còn `--readonly` gỡ hẳn thực thi Python ở tầng MCP.
- **Ghi & tính toán (`py_exec`)** gom 26 helper trong tổng `2,779 B` (~1.9× nhỏ hơn server 5 tool), tránh lỗi hỏng JSON lồng nhau ở chế độ Lazy và gộp tìm kiếm + sửa + verify `.venv` vào 1 lượt gọi. Nếu chính sách yêu cầu duyệt từng hunk trên `edit_file` gốc, hãy bật `--readonly`.

</details>

<details>
<summary><b><code>CodeModeAgy</code> có thay thế <code>read_file</code> hay <code>edit_file</code> gốc không?</b></summary>

Không — nó bổ trợ theo mô hình hybrid. `AGENTS.md` giữ nguyên đọc `1–2` file nhỏ (`<= 800` dòng) và xem ảnh trên `read_file` gốc (allowlist 0 ms), còn RepoMap (`>= 15` file), tìm kiếm lô, sửa nhiều file + `verify` và check `.venv` song song đi qua `cm_read` / `py_exec`.

</details>

<details>
<summary><b>Vì sao Antigravity báo <code>tool py_exec is not enabled for server code-mode</code>?</b></summary>

Khi tổng MCP/skills vượt `customization_budget`, Antigravity evict tool `eager` thay vì hạ xuống `lazy`. Chỉ cần chạy `python install_antigravity.py --write --auto` (hoặc `--lazy`) rồi mở **New Chat**.

</details>

---

## Phát triển & CI

```bash
python -u test_client.py            # 39 nhóm test MCP JSON-RPC, Swarm, .venv, diff, slices & CLI
python -u tests/test_memir.py       # 10 nhóm test MemIR call-graph, cache, handoff, bộ dịch & bảo mật
python -u install_antigravity.py --doctor
```

GitHub Actions CI kiểm thử mọi lần push trên **ma trận 5 môi trường** (`ubuntu-latest` & `windows-latest` × Python `3.10` & `3.12`, cùng `macos-latest` × Python `3.12`).

## Giấy phép

Giấy phép MIT — xem [LICENSE](LICENSE).
