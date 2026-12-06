<div align="center">

# ⚡ CodeModeAgy

**Phiên Python REPL sống & bộ tăng tốc gom lệnh MCP không dependency cho Google Antigravity — 2 tool, schema 1.5 KB, 0 spill.**

[![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-3776AB?logo=python&logoColor=white)](#cài-đặt)
[![Version 3.0.0](https://img.shields.io/badge/version-3.0.0-2ea44f)](#tính-năng-nổi-bật)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-zero-38BDF8)](#tính-năng-nổi-bật)
[![MCP Stdio](https://img.shields.io/badge/MCP-stdio%20JSON--RPC%202.0-6e5494)](#cài-đặt)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

[English](README.md) · [Tiếng Việt](README.vi.md)

</div>

---

AI coding agent tốn rất nhiều token và độ trễ review tuần tự khi tìm kiếm, đọc outline, sửa nhiều file và chạy kiểm tra từng lệnh rời rạc.

**CodeModeAgy** giải quyết việc này bằng một máy chủ MCP viết bằng Python thuần (**0 thư viện ngoài**, chỉ đúng 2 tool `py_exec` + `py_reset` với schema **1.5 KB**) kèm hook `SessionStart` chụp nhanh workspace. Agent chỉ cần gom tìm kiếm, outline nhiều file, sửa nhiều file atomic + verify, chạy build/test song song và phân tích dữ liệu trên RAM vào **1 lượt gọi duy nhất**.

## ✨ Tính năng nổi bật

* **Python REPL sống (`py_exec` / `py_reset`)**: Giữ nguyên biến, import và hàm qua nhiều lượt; tự động reload module `.py` cục bộ khi sửa; hỗ trợ chạy song song nhiều phiên (`session="<tên>"`); bắt được stdout từng phần và call stack khi bị timeout.
* **Chống tràn spill (`<= 8.8 KB`)**: Tự động xóa mã màu ANSI và giới hạn output inline ở **`8,800` byte UTF-8** (không cắt tràn ra file tạm), đồng thời lưu toàn bộ nội dung gốc vào `_last_out` / `_last_err` để lọc lại bằng `grep_out(...)`.
* **Sửa nhiều file Atomic (`apply_edits`)**: Kiểm tra toàn bộ hunk và chồng lấn trên RAM trước khi ghi (`0` file bị sửa nếu có lỗi, hoặc bật `best_effort=True`), khóa ghi trong `cwd` và chặn `.git`, giữ nguyên `CRLF/LF` + `UTF-8 BOM`, tự cứu lệch dòng (`<=50` dòng), trả diff gọn `±2` dòng và chạy lệnh `verify` ngay trong 1 lượt.
* **Bản đồ Symbol & Đọc lát cắt (`outline`, `read_slices`)**: Trích xuất `[startLine, endLine]` tối đa 40 file — Python dùng `ast` chuẩn 100%, hỗ trợ TS/JS (kèm route & test), HTML/Vue/Svelte, CSS/SCSS, Go, Rust, C#/Java/C++, Lua/Luau, GDScript, Shell/PowerShell, Markdown, JSON/YAML/TOML.
* **Tìm kiếm gom song song (`batch_search`, `grep`, `fuzzy_files`, `git`, `find_files`)**: Chạy song song tối đa 20 truy vấn hỗn hợp (`text`, `regex`, `glob`, `fuzzy`, `git` chỉ-đọc) trong 1 lượt; tự dùng `ripgrep` (`rg`) nếu máy có cài và tự fallback Python thuần.
* **Chạy kiểm tra song song (`run_checks`)**: Chạy tối đa 12 lệnh build/lint/test cùng lúc, bỏ qua khởi động lạnh PowerShell với binary trực tiếp trên Windows, rút gọn lệnh PASS thành 1 dòng và nén Head-Tail lệnh FAIL.
* **Hook `SessionStart` (`session_start.py`)**: Bơm 1 snapshot `<=1.5 KB` ngay khi mở phiên (workspace, git branch/dirty an toàn, stack/manifest, cây thư mục nông, cảnh báo rule file >12 KB); tự trả `{}` im lặng nếu không mở workspace.

## 📊 Benchmark thực tế (Repo 155 file + Git, Windows 11)

Đo trực tiếp qua MCP stdio JSON-RPC (trung vị 3 lần chạy warm):

| Bài test | Bản `v2.1` cũ | **CodeModeAgy `v3.0`** | MCP 5 tool Node.js (`agy-fast`) |
|---|---:|---:|---:|
| **Tool schema nạp mỗi lượt LLM** | 2 tools / `1,296 B` | **2 tools / `1,493 B`** | 5 tools / `5,564 B` |
| **Sửa Atomic 5 file (10 hunks) + verify** | `101.6 ms` *(thủ công, ko atomic)* | **`117.7 ms`** *(atomic + CRLF + diff)* | `141.6 ms` |
| **Chạy 4 lệnh check song song (3 pass + 1 fail ANSI)** | `1,131.7 ms` *(tuần tự)* | **`361.3 ms`** *(nhanh hơn 3.13×)* | `382.3 ms` |
| **Tìm kiếm 4 truy vấn hỗn hợp** | `133.7 ms` | **`109.2 ms`** | `71.0 ms` |
| **Phân tích JSON giữ state RAM** | Có (`12 KB` cap) | **`4.9 ms` → `1.5 ms`** | Không có REPL |

## 🚀 Cài đặt

### Yêu cầu
* **Python 3.8+** (không cần cài thêm gói ngoài)
* Tùy chọn: cài [`ripgrep` (`rg`)](https://github.com/BurntSushi/ripgrep) (`winget install BurntSushi.ripgrep.MSVC`) để tăng tốc tìm kiếm trên repo rất lớn.

### Cài nhanh cho Antigravity

```bash
git clone https://github.com/chilamotskibidisahur/CodeModeAgy.git
cd CodeModeAgy
python install_antigravity.py --write
python install_antigravity.py --doctor
```

Sau đó **khởi động lại Antigravity** (hoặc reload MCP server) và mở phiên chat mới.

### Các lệnh hữu ích
* **Xem trước cấu hình:** `python install_antigravity.py`
* **Cài đặt / đồng bộ MCP + rule + hook `SessionStart`:** `python install_antigravity.py --write`
* **Kiểm tra sức khỏe hệ thống:** `python install_antigravity.py --doctor`
* **Chạy bộ test đầy đủ:** `python test_client.py`
* **Gỡ cài đặt (có backup tự động):** `python install_antigravity.py --uninstall`

## 📄 Giấy phép

MIT License — xem [LICENSE](LICENSE).
