<div align="center">

# ⚡ CodeModeAgy

**Phiên Python REPL sống & bộ tăng tốc gom lệnh MCP không dependency cho Google Antigravity — 2 tool, schema 1.5 KB, 0 spill.**

[![CI](https://github.com/chilamotskibidisahur/CodeModeAgy/actions/workflows/ci.yml/badge.svg)](https://github.com/chilamotskibidisahur/CodeModeAgy/actions/workflows/ci.yml)
[![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-3776AB?logo=python&logoColor=white)](#cài-đặt)
[![Version 3.1.2](https://img.shields.io/badge/version-3.1.2-2ea44f)](#tính-năng-nổi-bật-v312)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-zero-38BDF8)](#tính-năng-nổi-bật-v312)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

[English](README.md) · [Tiếng Việt](README.vi.md)

</div>

---

**CodeModeAgy `v3.1.2`** gói toàn bộ quy trình tìm kiếm tôn trọng `.gitignore`, trích xuất AST symbol outline, sửa nhiều file atomic linh hoạt (`old`/`new`) tự căn lề + hoàn tác `undo_edits()`, tự hot-reload helper không mất biến RAM, chạy build/test song song tự dọn cây tiến trình và phân tích dữ liệu giữ RAM vào **1 MCP server Python thuần duy nhất** (`py_exec` + `py_reset`, schema chỉ **1.5 KB**).

## ✨ Tính năng nổi bật (`v3.1.2`)

* **Ngân sách chung chống tràn spill tuyệt đối (`<= 8,800 B`)**: Tự động xóa mã ANSI và chia sẻ hạn mức `8,800` byte UTF-8 chung giữa `stdout + stderr + value` (tránh tràn file tạm ngay cả khi cả 2 luồng cùng lớn), lưu bản gốc vào `_last_out` / `_last_err` để lọc bằng `grep_out(...)`.
* **Sửa nhiều file Atomic + Tự căn Indent + Hoàn tác trên RAM (`apply_edits`, `undo_edits`)**:
  * Nhận linh hoạt mọi cú pháp tự nhiên của AI (`old`/`new`, `target`/`replacement`, viết phẳng `{"path": "a.py", "old": "...", "new": "..."}` không cần bọc `hunks`, truyền dict đơn hoặc tuple `(old, new)`); kiểm tra toàn bộ hunk & chồng lấn trước khi ghi (`0` file bị sửa khi lỗi, hoặc `best_effort=True`).
  * Tự động **hot-reload `cm_helpers.py`** ngay trong phiên đang mở mà không làm mất các biến dữ liệu đang lưu trên RAM.
  * Khóa ghi trong `cwd` & chặn `.git`, giữ nguyên `CRLF/LF` + `UTF-8 BOM`, tự cứu lệch dòng (`<=50` dòng) **và tự căn lại khi lệch thụt lề (indent)**, kèm lệnh `verify` ngay sau khi ghi.
  * Lưu lịch sử trước khi sửa trên RAM để gọi **`undo_edits()`** khôi phục tức thì trong vài mili-giây.
* **Tìm kiếm tôn trọng `.gitignore` (`batch_search`, `grep`, `fuzzy_files`, `git`, `find_files`)**: Tự dùng `git ls-files -co --exclude-standard` trong Git repo để bỏ qua ngay các thư mục rác/build, kèm `git()` khóa cứng chỉ-đọc.
* **Outline đa ngôn ngữ & Đọc lát cắt (`outline`, `read_slices`)**: Python dùng `ast` chuẩn 100%, hỗ trợ TS/JS, Vue/Svelte/HTML, CSS/SCSS, Go, Rust, C#/Java/C++, Lua/Luau, GDScript, Shell/PowerShell, Markdown, JSON/YAML/TOML.
* **Kiểm tra song song có Tree-Kill (`run_checks`)**: Chạy tối đa 12 lệnh song song, bỏ qua khởi động lạnh PowerShell trên Windows và tự diệt sạch cây tiến trình con (`taskkill /F /T` / `killpg`) khi timeout.
* **Hook `SessionStart` không khóa pipe (`session_start.py`) & Cổng CLI cho Swarm**: Bơm snapshot `<=1.5 KB` không sợ treo `stdin`, đồng thời hỗ trợ `python cm_helpers.py outline|search|slices|edits|checks` cho các subagent không có MCP.

## 📊 Benchmark 4 chiều (155 file nguồn + 600 file rác `.gitignore`, Windows 11)

Đo trực tiếp qua giao thức MCP stdio JSON-RPC (trung vị 3 lần chạy warm):

| Bài test | Bản `v2.1` cũ | Bản `v3.0.0` | **CodeModeAgy `v3.1.0`** | `agy-fast v0.3.4` (Node) |
|---|---:|---:|---:|---:|
| **Tool schema nạp mỗi lượt LLM** | 2 / `1,296 B` | 2 / `1,493 B` | **2 / `1,533 B`** | 5 / `5,564 B` |
| **MCP Cold Start** | `159.1 ms` | `125.2 ms` | **`125.7 ms`** | `220.4 ms` |
| **Tìm kiếm 4 truy vấn (repo có 600 file `.gitignore`)** | `189.9 ms` *(lọt nhiễu)* | `203.9 ms` | **`133.0 ms`** *(sạch)* | `145.0 ms` *(sạch)* |
| **Sửa Atomic 5 file (10 hunks) + `verify`** | `101.6 ms` *(ko an toàn)* | `158.3 ms` | **`150.1 ms`** | `185.8 ms` |
| **Tự cứu lệch thụt lề (indent) + `undo_edits()`** | ❌ Không | ❌ Không | **✅ Có (`8.4 ms`)** | ❌ Không |
| **Chạy 4 lệnh check song song (3 pass + 1 fail ANSI)** | `1,329.7 ms` | `441.5 ms` | **`424.7 ms`** | `500.6 ms` |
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

### Chế độ Eager / Lazy (Khắc phục `tool py_exec is not enabled`)

Antigravity áp ngân sách chung (`customization_budget`) cho tổng skills + subagents + eager MCP schemas. Khi bạn bật nhiều MCP server cùng lúc (hoặc cài chồng thêm plugin như `agy-fast`), Antigravity có thể tự loại bỏ các tool `eager: true` (`tool py_exec is not enabled for server code-mode`) trong khi vẫn giữ tool `Lazy`. Do schema của `py_exec` phẳng 100% (`code: string`), chuyển sang chế độ `Lazy` giúp **miễn nhiễm hoàn toàn với lỗi evict** mà không bao giờ bị hỏng tham số JSON:

```bash
# Chuyển sang chế độ Lazy (tự lưu lại qua các lần cập nhật --write sau)
python install_antigravity.py --write --lazy

# Chuyển lại chế độ Eager bất cứ lúc nào
python install_antigravity.py --write --eager
```

Hoặc đặt biến môi trường `CODEMODE_TOOL_LOADING=lazy` trước khi chạy lệnh cài nhanh, sau đó mở **New Chat**.

## 📄 Giấy phép

MIT License — xem [LICENSE](LICENSE).
