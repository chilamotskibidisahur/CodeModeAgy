<div align="center">

# ⚡ CodeModeAgy

**Phiên Python REPL sống & bộ tăng tốc gom lệnh MCP không dependency cho Google Antigravity — 2 tool, schema 1.5 KB, 0 spill.**

[![CI](https://github.com/chilamotskibidisahur/CodeModeAgy/actions/workflows/ci.yml/badge.svg)](https://github.com/chilamotskibidisahur/CodeModeAgy/actions/workflows/ci.yml)
[![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-3776AB?logo=python&logoColor=white)](#cài-đặt)
[![Version 3.3.0](https://img.shields.io/badge/version-3.3.0-2ea44f)](#tính-năng-nổi-bật-v330)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-zero-38BDF8)](#tính-năng-nổi-bật-v330)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

[English](README.md) · [Tiếng Việt](README.vi.md)

</div>

---

**CodeModeAgy `v3.3.0`** gói toàn bộ quy trình tìm kiếm tôn trọng `.gitignore`, trích xuất AST symbol outline, sửa nhiều file atomic linh hoạt (`old`/`new`) tự căn lề + hoàn tác `undo_edits()`, tự hot-reload helper không mất biến RAM, chạy build/test song song tự dọn cây tiến trình và phân tích dữ liệu giữ RAM vào **1 MCP server Python thuần duy nhất** (`py_exec` + `py_reset`, schema chỉ **1.5 KB**).

## ✨ Tính năng nổi bật (`v3.3.0`)

* **Hỗ trợ `/swarm` đa agent & Terminal Sandbox toàn diện**:
  * **Pool 16 phiên song song có LRU tự dọn & Tự cô lập Worktree**: Các worker Swarm (`session="<tên-worker>"`) chạy song song hoàn toàn độc lập; ngay cả khi 2 worker quên truyền `session` và cùng gọi `default` từ 2 worktree khác nhau cùng lúc, `server.py` tự tách sang phiên `wt_<tên>` riêng mà không chặn nhau hay ghi đè RAM/`cwd`.
  * **Tự nhận diện Swarm Worktree**: Hook `SessionStart` phát hiện git worktree (file `.git`) và gắn sẵn gợi ý `Swarm worktree: <tên>` + `session="<tên>"` ngay đầu phiên.
  * **CLI khép kín ngay trong thư mục Plugin (chạy xuyên Terminal Sandbox)**: `--write` đóng gói sẵn `cm_helpers.py` và `session_start.py` vào `~/.gemini/config/plugins/code-mode/`, giúp subagent/Swarm không có MCP hoặc chạy trong Terminal Sandbox vẫn dùng trọn bộ `search|outline|slices|edits|checks|diff` (`--cwd`, `--stdin`, `--best-effort`, `--stat-only`).

* **Tự nhận `.venv` của dự án (`use_venv`, `venv_exec`, `run_checks(..., use_venv=True)`)**: Tự tìm `.venv`/`venv` gần nhất theo `cwd` để `run_checks` chạy thẳng `pytest`/`ruff`/`python` của dự án, hoặc chạy mã tách biệt ngay trong `.venv` bằng `venv_exec(...)`.
* **Lọc `git diff` siêu nhanh + chia quota công bằng (`git_diff_summary`)**: Quét `--numstat -z` gom nhóm theo thư mục (hiện đủ **100% file** kể cả mega-diff 140+ file), bỏ qua hẳn việc diff lockfile, hỗ trợ `stat_only=True` và chỉ tải hunk chọn lọc theo ngân sách.
* **Xóa RAM 1 lượt & cảnh báo trôi trạng thái (`py_exec(..., reset=True)`)**: Vừa reset RAM sạch vừa chạy code mới trong 1 tool call, kèm nhắc nhẹ khi đổi repo hoặc phiên mở quá dài.
* **Báo lỗi `apply_edits` kèm ngữ cảnh sửa 1 phát ăn ngay**: Khi hunk trùng nhiều vị trí, tự in kèm `±1` dòng ngữ cảnh cho từng chỗ trùng + nhắc `best_effort=True` để sửa ngay mà không cần đọc lại file.

* **Ngân sách chung chống tràn spill tuyệt đối (`<= 8,800 B`)**: Tự động xóa mã ANSI và chia sẻ hạn mức `8,800` byte UTF-8 chung giữa `stdout + stderr + value` (tránh tràn file tạm ngay cả khi cả 2 luồng cùng lớn), lưu bản gốc vào `_last_out` / `_last_err` để lọc bằng `grep_out(...)`.
* **Sửa nhiều file Atomic + Tự căn Indent + Hoàn tác trên RAM (`apply_edits`, `undo_edits`)**:
  * Nhận linh hoạt mọi cú pháp tự nhiên của AI (`old`/`new`, `target`/`replacement`, viết phẳng `{"path": "a.py", "old": "...", "new": "..."}` không cần bọc `hunks`, truyền dict đơn hoặc tuple `(old, new)`); kiểm tra toàn bộ hunk & chồng lấn trước khi ghi (`0` file bị sửa khi lỗi, hoặc `best_effort=True`).
  * Tự động **hot-reload `cm_helpers.py`** ngay trong phiên đang mở mà không làm mất các biến dữ liệu đang lưu trên RAM.
  * Khóa ghi trong `cwd` & chặn `.git`, giữ nguyên `CRLF/LF` + `UTF-8 BOM`, tự cứu lệch dòng (`<=50` dòng) **và tự căn lại khi lệch thụt lề (indent)**, kèm lệnh `verify` ngay sau khi ghi.
  * Lưu lịch sử trước khi sửa trên RAM để gọi **`undo_edits()`** khôi phục tức thì trong vài mili-giây.
* **Tìm kiếm tôn trọng `.gitignore` (`batch_search`, `grep`, `fuzzy_files`, `git`, `find_files`)**: Tự dùng `git ls-files -co --exclude-standard` trong Git repo để bỏ qua ngay các thư mục rác/build, kèm `git()` khóa cứng chỉ-đọc.
* **Outline đa ngôn ngữ & Đọc lát cắt (`outline`, `read_slices`)**: Python dùng `ast` chuẩn 100%, hỗ trợ TS/JS, Vue/Svelte/HTML, CSS/SCSS, Go, Rust, C#/Java/C++, Lua/Luau, GDScript, Shell/PowerShell, Markdown, JSON/YAML/TOML.
* **Kiểm tra song song có Tree-Kill (`run_checks`)**: Chạy tối đa 12 lệnh song song, bỏ qua khởi động lạnh PowerShell trên Windows và tự diệt sạch cây tiến trình con (`taskkill /F /T` / `killpg`) khi timeout.
* **Hook `SessionStart` không khóa pipe (`session_start.py`) & Cổng CLI cho Swarm**: Bơm snapshot `<=1.5 KB` (kèm gợi ý Swarm worktree và cảnh báo `eager-risk` chỉ đọc) không sợ treo `stdin`, đóng gói cùng CLI khép kín tại `~/.gemini/config/plugins/code-mode/`.

## 📊 Benchmark 4 chiều (Repo tổng hợp + Monorepo thực tế, Windows 11)

Đo trực tiếp qua giao thức MCP stdio JSON-RPC (trung vị 3 lần chạy warm):

| Bài test | Bản `v2.1` cũ | Bản `v3.0.0` | **CodeModeAgy `v3.2–3.3`** | `agy-fast v0.3.4` (Node) |
|---|---:|---:|---:|---:|
| **Tool schema nạp mỗi lượt LLM** | 2 / `1,241 B` | 2 / `1,438 B` | **2 / `1,317 B`** (`py_exec` `~1 KB`) | 5 / `5,222 B` |
| **MCP Cold Start** | `113.5 ms` | `115.6 ms` | **`83.7 ms`** | `78.4 ms` |
| **Tìm 4 truy vấn thật (monorepo 455 file Luau/Py)** | `5,523.9 ms` | `806.1 ms` | **`117.4 ms`** (`4,571 B`) | `164.9 ms` (`8,423 B`) |
| **Outline 10 file `.luau` lớn nhất (`1.90 MB`)** | ❌ Không | `71.9 ms` | **`75.7 ms`** (nhanh **1.8×**) | `136.3 ms` |
| **Sửa Atomic 5 file (10 hunks) + `verify`** | ❌ Không an toàn | `103.9 ms` | **`97.8 ms`** | `149.1 ms` |
| **Tự cứu lệch thụt lề (indent) + `undo_edits()`** | ❌ Không | ❌ Không | **✅ Có (`8.5 ms`)** | ❌ Không |
| **Chạy 4 lệnh check song song (3 pass + 1 fail ANSI)** | `1,289.1 ms` | `392.3 ms` | **`394.4 ms`** | `412.1 ms` |
| **Mega `git diff` thật 147 file (`+50K/-15K` dòng)** | ❌ Tràn | `175.9 ms` (`43/144`) | **`473.0 ms` (`144/144` = 100%) / `355.8 ms` (`stat_only`)** | `411.1 ms` (`5/144`) |
| **Gọi gói riêng trong `.venv` (`run_checks`/`venv_exec`)** | ❌ Fail | ❌ Fail | **✅ Auto `.venv` (`272 ms`)** | ❌ Fail |
| **Tổng byte khi in đồng thời 8KB stdout + 8KB stderr** | `16,023 B` *(bị spill)* | `16,023 B` *(bị spill)* | **`8,637 B` (0 spill)** | N/A |

## 🚀 Cài đặt

### Cài nhanh 1 lệnh

**Windows (PowerShell):**
```powershell
irm https://raw.githubusercontent.com/chilamotskibidisahur/CodeModeAgy/main/install.ps1 | iex
```

**macOS / Linux:**
```bash
curl -fsSL https://raw.githubusercontent.com/chilamotskibidisahur/CodeModeAgy/main/install.sh | sh
```

### Cài thủ công

```bash
git clone https://github.com/chilamotskibidisahur/CodeModeAgy.git
cd CodeModeAgy
python install_antigravity.py --write
python install_antigravity.py --doctor
```

Sau đó **khởi động lại Antigravity** (hoặc reload MCP server) và mở phiên chat mới.

### Chế độ Auto an toàn (Phòng ngừa `tool py_exec is not enabled`)

Antigravity áp ngân sách chung (`customization_budget`) cho tổng skills + subagents + eager MCP schemas. Mặc định (`--auto`), `install_antigravity.py --write` tự đo tải MCP trên máy để chọn **`eager`** khi máy gọn (`< 8` MCP server, không bật trùng `agy-fast`) hoặc tự chuyển **`lazy`** khi máy nhiều MCP (`>= 8` MCP server, có `agy-fast` hoặc `>= 4` eager tool khác). Ngoài ra, hook `SessionStart` chỉ đọc (`< 3 ms`, không tự sửa config ngầm) và nhắc 1 dòng nếu về sau bạn cài thêm MCP vượt ngưỡng:

```bash
# Tự động đánh giá và chọn eager/lazy phù hợp (mặc định)
python install_antigravity.py --write --auto

# Hoặc tự khóa cứng sang Lazy / Eager
python install_antigravity.py --write --lazy
python install_antigravity.py --write --eager
```

Hoặc đặt biến môi trường `CODEMODE_TOOL_LOADING=auto|lazy|eager` trước khi chạy lệnh cài nhanh, sau đó mở **New Chat**.

## 📄 Giấy phép

MIT License — xem [LICENSE](LICENSE).
