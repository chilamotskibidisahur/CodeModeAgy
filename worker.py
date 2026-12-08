#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Persistent Python worker for CodeModeAgy v1.1.1.

Features:
  - Preserves variables, imports, and functions across calls
  - Auto-reloads modified local .py modules between calls
  - Hides redundant [value] None outputs
  - Shared-budget Smart Overflow: strips ANSI, guarantees combined stdout+stderr+value stays
    within 8800B UTF-8 (anti-spill), saves full stdout/stderr into `_last_out`/`_last_err`
  - Watchdog timeout: captures partial stdout/stderr and hung call stack before exit
  - Built-in zero-dependency helpers (via cm_helpers.py): find_files, grep, fuzzy_files, git,
    batch_search, outline, read_slices, apply_edits, undo_edits, run_checks, grep_out, read_json, tree, state
  - Bounded linecache so long sessions do not leak memory
"""
import ast
import importlib
import io
import json
import linecache
import os
import site
import sys
import threading
import traceback
import types

_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if _BASE_DIR not in sys.path:
    sys.path.insert(0, _BASE_DIR)

import cm_helpers

sys.stdout.reconfigure(encoding="utf-8", newline="\n")
sys.stdin.reconfigure(encoding="utf-8")
REAL_STDOUT = sys.stdout

DEFAULT_MAX_CHARS = 8800
HARD_MAX_CHARS = 50000
MAX_LINECACHE_ENTRIES = 50

_HELPERS = cm_helpers.get_helpers()
_BUILTIN_NAMES = set(_HELPERS.keys())

STATE = {"__name__": "__main__"}
STATE.update(_HELPERS)
cm_helpers.bind_state(STATE, _BUILTIN_NAMES)

_EXEC_SEQ = 0
_CACHE_KEYS = []
_LAST_REPO_ROOT = None
_DRIFT_LAST_NOTIFIED = 0
_WORKER_FILE = os.path.normcase(os.path.abspath(__file__))
_HELPERS_PATH = os.path.abspath(cm_helpers.__file__)
_HELPERS_FILE = os.path.normcase(_HELPERS_PATH)
_INTERNAL_FILES = {_WORKER_FILE, _HELPERS_FILE}
_SKIP_MOD_DIRS = {"site-packages", "dist-packages", ".venv", "venv"}
try:
    _HELPERS_MTIME = os.stat(_HELPERS_PATH).st_mtime_ns
except OSError:
    _HELPERS_MTIME = None


def _hot_reload_helpers_if_updated(reloaded):
    """Hot-reload `cm_helpers.py` in-place when updated on disk without losing user RAM state."""
    global cm_helpers, _HELPERS_MTIME
    if not os.path.isfile(_HELPERS_PATH):
        return
    try:
        cur_mtime = os.stat(_HELPERS_PATH).st_mtime_ns
    except OSError:
        return
    if _HELPERS_MTIME is not None and cur_mtime == _HELPERS_MTIME:
        return
    cm_helpers = importlib.reload(cm_helpers)
    _HELPERS_MTIME = cur_mtime
    new_helpers = cm_helpers.get_helpers()
    old_builtins = set(_BUILTIN_NAMES)
    _HELPERS.clear()
    _HELPERS.update(new_helpers)
    _BUILTIN_NAMES.clear()
    _BUILTIN_NAMES.update(new_helpers.keys())
    for obsolete in old_builtins - _BUILTIN_NAMES:
        STATE.pop(obsolete, None)
    for k, fn in new_helpers.items():
        STATE[k] = fn
    cm_helpers.bind_state(STATE, _BUILTIN_NAMES)
    reloaded.append("cm_helpers")


def _build_stdlib_prefixes():
    roots = {os.path.normcase(os.path.dirname(os.path.abspath(os.__file__)))}
    for fn in (getattr(site, "getsitepackages", None), getattr(site, "getusersitepackages", None)):
        if fn is None:
            continue
        try:
            res = fn()
            items = [res] if isinstance(res, str) else list(res)
            for p in items:
                if p:
                    roots.add(os.path.normcase(os.path.abspath(p)))
        except Exception:
            pass
    return tuple(sorted(roots))


_STDLIB_PREFIXES = _build_stdlib_prefixes()
_MOD_MTIMES = {}


def _local_py_file(mod):
    f = getattr(mod, "__file__", None)
    if not f or not isinstance(f, str):
        return None
    full = os.path.abspath(f)
    norm = os.path.normcase(full)
    if not norm.endswith(".py") or norm in _INTERNAL_FILES:
        return None
    for pref in _STDLIB_PREFIXES:
        if norm == pref or norm.startswith(pref + os.sep):
            return None
    if set(norm.split(os.sep)) & _SKIP_MOD_DIRS:
        return None
    return full


def _reload_changed_modules(reloaded):
    for name, info in list(_MOD_MTIMES.items()):
        mod = sys.modules.get(name)
        if mod is None:
            _MOD_MTIMES.pop(name, None)
            continue
        full, old_mtime = info
        if not os.path.isfile(full):
            _MOD_MTIMES.pop(name, None)
            continue
        try:
            cur_mtime = os.stat(full).st_mtime_ns
        except OSError:
            continue
        if cur_mtime == old_mtime:
            continue
        try:
            mod = importlib.reload(mod)
        except BaseException:
            _MOD_MTIMES[name] = (full, None)
            raise
        _MOD_MTIMES[name] = (full, cur_mtime)
        reloaded.append(name)
        for k, v in list(STATE.items()):
            if k.startswith("__") or k in _BUILTIN_NAMES:
                continue
            if isinstance(v, (types.FunctionType, type)) and getattr(v, "__module__", None) == name:
                orig = getattr(v, "__name__", k)
                if hasattr(mod, orig):
                    STATE[k] = getattr(mod, orig)


def _snapshot_local_modules():
    for name, mod in list(sys.modules.items()):
        if name == "__main__" or name in _MOD_MTIMES:
            continue
        if getattr(mod, "__name__", None) != name:
            continue
        full = _local_py_file(mod)
        if not full:
            continue
        try:
            _MOD_MTIMES[name] = (full, os.stat(full).st_mtime_ns)
        except OSError:
            pass


def _format_hung_stack(main_ident):
    frame = sys._current_frames().get(main_ident)
    if frame is None:
        return ""
    entries = traceback.extract_stack(frame)
    user_entries = [
        e
        for e in entries
        if e.filename.startswith("<py_exec_") or os.path.normcase(os.path.abspath(e.filename)) not in _INTERNAL_FILES
    ]
    chosen = (user_entries or entries)[-8:]
    return "".join(traceback.format_list(chosen)).rstrip()


def _head_tail_preview(text, limit, make_note):
    total_lines = text.count("\n") + (1 if text and not text.endswith("\n") else 0)
    note = make_note(len(text), total_lines)
    note_bytes = len(note.encode("utf-8", errors="replace"))
    avail_bytes = max(200, limit - note_bytes)
    half_bytes = max(100, avail_bytes // 2)

    head = cm_helpers.slice_utf8_bytes(text, half_bytes)
    head_nl = head.rfind("\n")
    if head_nl > int(len(head) * 0.35):
        head = head[:head_nl]

    rev_tail = cm_helpers.slice_utf8_bytes(text[::-1], half_bytes)[::-1]
    tail_nl = rev_tail.find("\n")
    if tail_nl != -1 and tail_nl + 1 < len(rev_tail):
        rev_tail = rev_tail[tail_nl + 1 :]

    return head + note + rev_tail


def _exceeds_limit(text, limit):
    return len(text) > limit or len(text.encode("utf-8", errors="replace")) > limit


def _smart_overflow(text, limit, var_name="_last_out", label="overflow"):
    """Strip ANSI, save overflowing output into `STATE[var_name]`, and return UTF-8-safe head+tail."""
    cleaned = cm_helpers.strip_ansi(text)
    if not _exceeds_limit(cleaned, limit):
        return cleaned
    STATE[var_name] = cleaned
    return _head_tail_preview(
        cleaned,
        limit,
        lambda n_chars, n_lines: (
            "\n... [%s: %d chars / %d lines saved in %s; "
            "showing head+tail — filter %s in next py_exec] ...\n"
        )
        % (label, n_chars, n_lines, var_name, var_name),
    )


def _timeout_preview(text, limit, label="output"):
    """Pure head+tail preview for timeout exit without mutating `STATE` or claiming `_last_out`."""
    cleaned = cm_helpers.strip_ansi(text)
    if not _exceeds_limit(cleaned, limit):
        return cleaned
    return _head_tail_preview(
        cleaned,
        limit,
        lambda n_chars, n_lines: "\n... [%s truncated on timeout: %d chars / %d lines; showing head+tail] ...\n"
        % (label, n_chars, n_lines),
    )


def _detect_repo_root(path):
    cur = os.path.abspath(path)
    for _ in range(8):
        if os.path.exists(os.path.join(cur, ".git")):
            return os.path.normcase(cur)
        parent = os.path.dirname(cur)
        if not parent or parent == cur:
            break
        cur = parent
    return None


def execute_and_send(code, cwd=None, max_chars=DEFAULT_MAX_CHARS, timeout=60, session_name="default"):
    global _EXEC_SEQ, _LAST_REPO_ROOT, _DRIFT_LAST_NOTIFIED
    try:
        limit = int(max_chars)
    except (TypeError, ValueError):
        limit = DEFAULT_MAX_CHARS
    limit = max(500, min(limit, HARD_MAX_CHARS))
    try:
        timeout_val = float(timeout)
    except (TypeError, ValueError):
        timeout_val = 60.0
    timeout_val = max(1.0, min(timeout_val, 600.0))

    out_buf = io.BytesIO()
    err_buf = io.BytesIO()
    out = io.TextIOWrapper(out_buf, encoding="utf-8", errors="replace", newline="\n", write_through=True)
    err = io.TextIOWrapper(err_buf, encoding="utf-8", errors="replace", newline="\n", write_through=True)
    old_out, old_err = sys.stdout, sys.stderr
    main_ident = threading.get_ident()
    resp_lock = threading.Lock()
    sent = [False]

    def _on_timeout():
        with resp_lock:
            if sent[0]:
                return
            sent[0] = True
            try:
                raw_out = out_buf.getvalue().decode("utf-8", "replace") if not out_buf.closed else ""
                raw_err = err_buf.getvalue().decode("utf-8", "replace") if not err_buf.closed else ""
                stack_txt = _format_hung_stack(main_ident)
                ts_disp = int(timeout_val) if timeout_val.is_integer() else timeout_val
                err_msg = "Timed out after %ss. Python worker '%s' was stopped; session state was lost." % (
                    ts_disp,
                    session_name,
                )
                if stack_txt:
                    err_msg += "\n[hung at]\n" + stack_txt
                payload = {
                    "ok": False,
                    "timed_out": True,
                    "stdout": _timeout_preview(raw_out, limit, "stdout"),
                    "stderr": _timeout_preview(raw_err, limit, "stderr"),
                    "value": None,
                    "has_value": False,
                    "error": err_msg,
                }
                REAL_STDOUT.write(json.dumps(payload, ensure_ascii=False) + "\n")
                REAL_STDOUT.flush()
            except BaseException:
                pass
            finally:
                os._exit(124)

    watchdog = threading.Timer(timeout_val, _on_timeout)
    watchdog.daemon = True
    watchdog.start()

    sys.stdout, sys.stderr = out, err
    val_repr = None
    has_value = False
    ok = True
    reloaded = []
    state_note = None
    try:
        if cwd:
            os.chdir(cwd)
        cur_repo = _detect_repo_root(os.getcwd())
        user_var_count = sum(1 for k in STATE if not k.startswith("_") and k not in _BUILTIN_NAMES)
        if cur_repo and _LAST_REPO_ROOT and cur_repo != _LAST_REPO_ROOT and user_var_count > 0:
            state_note = "[state note] cwd switched repo while %d user var(s) remain in RAM — pass reset=True for a clean task." % user_var_count
        if cur_repo:
            _LAST_REPO_ROOT = cur_repo
        _hot_reload_helpers_if_updated(reloaded)
        _reload_changed_modules(reloaded)
        _EXEC_SEQ += 1
        filename = "<py_exec_%d>" % _EXEC_SEQ
        linecache.cache[filename] = (len(code), None, code.splitlines(keepends=True), filename)
        _CACHE_KEYS.append(filename)
        while len(_CACHE_KEYS) > MAX_LINECACHE_ENTRIES:
            old_key = _CACHE_KEYS.pop(0)
            linecache.cache.pop(old_key, None)

        tree_ast = ast.parse(code, filename, "exec")
        last_expr = None
        if tree_ast.body and isinstance(tree_ast.body[-1], ast.Expr):
            last_expr = tree_ast.body.pop()
        if tree_ast.body:
            exec(compile(tree_ast, filename, "exec"), STATE)
        if last_expr is not None:
            value = eval(compile(ast.Expression(last_expr.value), filename, "eval"), STATE)
            if value is not None:
                val_repr = cm_helpers.strip_ansi(repr(value))
                has_value = True
    except BaseException:
        ok = False
        traceback.print_exc()
    finally:
        watchdog.cancel()
        try:
            _snapshot_local_modules()
        except Exception:
            pass
        for stream in (out, err):
            if not stream.closed:
                try:
                    stream.flush()
                except Exception:
                    pass
        sys.stdout, sys.stderr = old_out, old_err

    with resp_lock:
        if sent[0]:
            return
        sent[0] = True
        raw_out = cm_helpers.strip_ansi(out_buf.getvalue().decode("utf-8", "replace"))
        raw_err = cm_helpers.strip_ansi(err_buf.getvalue().decode("utf-8", "replace"))
        out_b = len(raw_out.encode("utf-8", "replace"))
        err_b = len(raw_err.encode("utf-8", "replace"))
        val_b = len((val_repr or "").encode("utf-8", "replace")) if has_value else 0

        # Allocate shared UTF-8 byte budget across active streams so combined response never spills
        total_b = out_b + err_b + val_b
        if total_b <= limit:
            stdout_text = raw_out
            stderr_text = raw_err
        else:
            # Reserve budget proportionally with sensible minimums per active stream
            active = (1 if out_b else 0) + (1 if err_b else 0) + (1 if val_b else 0)
            usable = max(400, limit - 60 * active)
            if has_value and val_b:
                val_cap = min(val_b, max(200, usable // 4 if (out_b or err_b) else usable))
                val_repr = cm_helpers.slice_utf8_bytes(val_repr, val_cap)
                usable = max(300, usable - len(val_repr.encode("utf-8", "replace")))
            if out_b and err_b:
                out_share = max(250, min(usable - 250, int(usable * (out_b / float(out_b + err_b)))))
                err_share = max(250, usable - out_share)
            elif out_b:
                out_share, err_share = usable, usable
            else:
                out_share, err_share = usable, usable
            stdout_text = _smart_overflow(raw_out, out_share, "_last_out", "overflow") if out_b else ""
            stderr_text = _smart_overflow(raw_err, err_share, "_last_err", "stderr overflow") if err_b else ""
            if has_value and val_repr and val_b > len(val_repr.encode("utf-8", "replace")):
                pass
        result = {
            "ok": ok,
            "stdout": stdout_text,
            "stderr": stderr_text,
            "value": val_repr,
            "has_value": has_value,
        }
        if not state_note:
            uv = sum(1 for k in STATE if not k.startswith("_") and k not in _BUILTIN_NAMES)
            if _EXEC_SEQ >= 25 and uv >= 12 and (_EXEC_SEQ - _DRIFT_LAST_NOTIFIED) >= 25:
                _DRIFT_LAST_NOTIFIED = _EXEC_SEQ
                state_note = "[state note] session has %d user vars across %d calls — pass reset=True to clear stale RAM." % (uv, _EXEC_SEQ)
        if state_note:
            result["state_note"] = state_note
        if reloaded:
            result["reloaded"] = reloaded
        REAL_STDOUT.write(json.dumps(result, ensure_ascii=False) + "\n")
        REAL_STDOUT.flush()


def main():
    for raw in sys.stdin:
        raw = raw.strip()
        if not raw:
            continue
        try:
            request = json.loads(raw)
        except ValueError:
            REAL_STDOUT.write(json.dumps({"ok": False, "error": "Invalid JSON"}, ensure_ascii=False) + "\n")
            REAL_STDOUT.flush()
            continue
        execute_and_send(
            request.get("code") or "",
            request.get("cwd") or None,
            request.get("max_chars", DEFAULT_MAX_CHARS),
            request.get("timeout", 60),
            request.get("session") or "default",
        )


if __name__ == "__main__":
    main()
