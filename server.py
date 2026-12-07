#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""CodeModeAgy MCP server v3.1 — zero-dependency persistent Python REPL over MCP stdio.

Provides two tools for AI coding agents (Antigravity, Claude Code, Cursor, etc.):
  - py_exec  : execute Python in a named persistent session (thread-safe, multi-session,
               auto-reloads edited local .py modules, partial stdout + stack on timeout,
               ANSI-stripped shared-budget Smart Overflow <= 8800B -> _last_out/_last_err,
               preloaded helpers: find_files/grep/fuzzy_files/git/batch_search/outline/
               read_slices/apply_edits/undo_edits/run_checks/grep_out/read_json/tree/state)
  - py_reset : reset one session or all sessions ('*')

Protocol: MCP stdio, JSON-RPC 2.0 (one JSON message per line).
"""
import collections
import hashlib
import json
import os
import re
import subprocess
import sys
import threading
import time

BASE = os.path.dirname(os.path.abspath(__file__))
WORKER_PATH = os.path.join(BASE, "worker.py")
PYTHON = sys.executable
MAX_CHARS = 50000
DEFAULT_MAX_CHARS = 8800
MAX_SESSIONS = 16
SESSION_RE = re.compile(r"^[A-Za-z0-9_-]{1,32}$")
SERVER_NAME = "CodeModeAgy"
SERVER_VERSION = "3.3.0"
DEFAULT_PROTOCOL = "2025-06-18"

sys.stdout.reconfigure(encoding="utf-8", newline="\n")
sys.stdin.reconfigure(encoding="utf-8")


def truncate(text, limit=MAX_CHARS):
    if len(text) <= limit:
        return text
    half = limit // 2
    head = text[:half]
    tail = text[-half:]
    head_nl = head.rfind("\n")
    if head_nl > 0:
        head = head[:head_nl]
    tail_nl = tail.find("\n")
    if tail_nl != -1 and tail_nl + 1 < len(tail):
        tail = tail[tail_nl + 1 :]
    omitted = len(text) - len(head) - len(tail)
    return head + "\n... [truncated %d chars] ...\n" % omitted + tail


class Worker:
    """Thread-safe persistent Python subprocess keeping state across py_exec calls."""

    def __init__(self, name="default"):
        self.name = name
        self.proc = None
        self.last_cwd = None
        self.last_used = time.monotonic()
        self.lock = threading.Lock()
        self._stderr_lock = threading.Lock()
        self._stderr_thread = None
        self._stderr_tail = collections.deque(maxlen=30)
        self._worker_mtime = None
        self._notified_worker_mtime = None
        self._has_user_calls = False

    def _alive(self):
        return self.proc is not None and self.proc.poll() is None

    def _drain_stderr(self, pipe):
        try:
            for line in pipe:
                line = line.rstrip("\r\n")
                if line:
                    with self._stderr_lock:
                        self._stderr_tail.append(line)
        except (OSError, ValueError):
            pass

    def _format_stderr_tail(self):
        with self._stderr_lock:
            items = list(self._stderr_tail)
        if not items:
            return ""
        return "\n[worker stderr]\n" + "\n".join(items)

    def _start_locked(self):
        if self._alive():
            return
        if self.proc is not None:
            self._stop_locked()
        with self._stderr_lock:
            self._stderr_tail.clear()
        env = os.environ.copy()
        env["PYTHONUTF8"] = "1"
        popen_kw = {}
        if os.name != "nt":
            popen_kw["start_new_session"] = True
        self.proc = subprocess.Popen(
            [PYTHON, "-u", WORKER_PATH],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            cwd=self.last_cwd or os.getcwd(),
            env=env,
            **popen_kw,
        )
        t = threading.Thread(target=self._drain_stderr, args=(self.proc.stderr,), daemon=True)
        t.start()
        self._stderr_thread = t
        try:
            self._worker_mtime = os.stat(WORKER_PATH).st_mtime_ns
        except OSError:
            self._worker_mtime = None
        self._notified_worker_mtime = self._worker_mtime
        self._has_user_calls = False

    def _stop_locked(self):
        proc = self.proc
        self.proc = None
        err_thread = self._stderr_thread
        self._stderr_thread = None
        if proc is None:
            return
        if proc.poll() is None:
            try:
                if os.name == "nt":
                    subprocess.run(
                        ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                        capture_output=True,
                        timeout=3,
                    )
                else:
                    import signal
                    os.killpg(proc.pid, signal.SIGKILL)
            except Exception:
                try:
                    proc.kill()
                except OSError:
                    pass
            try:
                proc.wait(timeout=2)
            except (OSError, subprocess.TimeoutExpired):
                pass
        else:
            try:
                proc.wait(timeout=1)
            except (OSError, subprocess.TimeoutExpired):
                pass
        if err_thread is not None and err_thread.is_alive():
            err_thread.join(timeout=0.5)
        for pipe in (proc.stdin, proc.stdout, proc.stderr):
            if pipe is not None:
                try:
                    pipe.close()
                except OSError:
                    pass

    def stop(self):
        with self.lock:
            self._stop_locked()

    def call(self, code, timeout, cwd=None, max_chars=DEFAULT_MAX_CHARS):
        with self.lock:
            self.last_used = time.monotonic()
            if cwd:
                self.last_cwd = cwd
            worker_stale_note = None
            if self._alive() and self._worker_mtime is not None:
                try:
                    cur_w_mtime = os.stat(WORKER_PATH).st_mtime_ns
                except OSError:
                    cur_w_mtime = self._worker_mtime
                if cur_w_mtime != self._worker_mtime:
                    if not self._has_user_calls:
                        self._stop_locked()
                    elif self._notified_worker_mtime != cur_w_mtime:
                        self._notified_worker_mtime = cur_w_mtime
                        worker_stale_note = (
                            "[note] worker.py updated on disk (cm_helpers auto-reloads live; "
                            "call py_reset when ready to reload worker core)"
                        )
            self._start_locked()
            try:
                payload = {"code": code, "max_chars": max_chars, "timeout": timeout, "session": self.name}
                if cwd:
                    payload["cwd"] = cwd
                self.proc.stdin.write(json.dumps(payload, ensure_ascii=False) + "\n")
                self.proc.stdin.flush()
            except (BrokenPipeError, OSError):
                self._stop_locked()
                tail = self._format_stderr_tail()
                return {"ok": False, "error": "Failed to send code to Python worker '%s'.%s" % (self.name, tail)}

            box = {}

            def reader():
                try:
                    box["line"] = self.proc.stdout.readline()
                except (OSError, ValueError):
                    box["line"] = ""

            thread = threading.Thread(target=reader, daemon=True)
            thread.start()
            # Give worker watchdog a short grace window to emit partial stdout + stack before hard kill.
            thread.join(timeout + 0.75)

            if thread.is_alive():
                self._stop_locked()
                tail = self._format_stderr_tail()
                ts_disp = int(timeout) if float(timeout).is_integer() else timeout
                return {
                    "ok": False,
                    "stdout": "",
                    "stderr": "",
                    "error": "Timed out after %ss. Python worker '%s' was stopped; session state was lost.%s"
                    % (ts_disp, self.name, tail),
                }
            line = box.get("line") or ""
            if not line:
                self._stop_locked()
                tail = self._format_stderr_tail()
                return {"ok": False, "stdout": "", "stderr": "", "error": "Python worker '%s' exited unexpectedly.%s" % (self.name, tail)}
            try:
                parsed = json.loads(line)
            except ValueError:
                self._stop_locked()
                tail = self._format_stderr_tail()
                return {"ok": False, "stdout": "", "stderr": "", "error": "Invalid response from Python worker '%s'.%s" % (self.name, tail)}
            if parsed.get("timed_out"):
                self._stop_locked()
            else:
                self._has_user_calls = True
            if worker_stale_note:
                parsed["worker_note"] = worker_stale_note
            return parsed

    def reset(self):
        self.stop()


WORKERS = {}
WORKERS_LOCK = threading.Lock()
SEND_LOCK = threading.Lock()


def _detect_worktree_session_id(cwd):
    """Derive a deterministic, SESSION_RE-safe id for a concurrent Swarm worktree."""
    abs_cwd = os.path.abspath(cwd)
    cur = abs_cwd
    for _ in range(5):
        dot_git = os.path.join(cur, ".git")
        if os.path.isfile(dot_git):
            try:
                raw = open(dot_git, "r", encoding="utf-8", errors="replace").read(512).strip()
                m = re.search(r"worktrees[/\\]([^/\\\r\n]+)", raw)
                if m:
                    clean = re.sub(r"[^A-Za-z0-9_-]+", "_", m.group(1)).strip("_")
                    if clean:
                        return ("wt_" + clean)[:32]
            except OSError:
                pass
            break
        if os.path.isdir(dot_git):
            break
        parent = os.path.dirname(cur)
        if not parent or parent == cur:
            break
        cur = parent
    digest = hashlib.sha1(os.path.normcase(abs_cwd).encode("utf-8", "replace")).hexdigest()[:8]
    return "wt_" + digest


def _maybe_isolate_swarm_default(session, cwd):
    """If another Swarm worker is actively executing inside 'default' on a different cwd,
    auto-route this call into a deterministic worktree session to prevent blocking & state drift.
    """
    if session != "default" or not cwd:
        return session, None
    with WORKERS_LOCK:
        default_w = WORKERS.get("default")
    if default_w is None or not default_w.lock.locked() or not default_w.last_cwd:
        return session, None
    if os.path.normcase(os.path.abspath(cwd)) == os.path.normcase(os.path.abspath(default_w.last_cwd)):
        return session, None
    iso = _detect_worktree_session_id(cwd)
    note = "[swarm] auto-isolated concurrent worktree into session '%s' (pass session='%s' to persist RAM)." % (iso, iso)
    return iso, note


def get_worker(session):
    evicted = None
    with WORKERS_LOCK:
        worker = WORKERS.get(session)
        if worker is not None:
            worker.last_used = time.monotonic()
            return worker, None
        if len(WORKERS) >= MAX_SESSIONS:
            # Safe LRU eviction of the oldest idle (unlocked) session
            idle = [(w.last_used, name != "default", name, w) for name, w in WORKERS.items() if not w.lock.locked()]
            idle.sort(key=lambda item: (0 if item[1] else 1, item[0]))
            if not idle:
                return None, "Too many busy sessions (max %d concurrent). Wait or reset one with py_reset." % MAX_SESSIONS
            _, _, ev_name, evicted = idle[0]
            del WORKERS[ev_name]
        worker = Worker(name=session)
        WORKERS[session] = worker
    if evicted is not None:
        evicted.stop()
    return worker, None


def stop_all_workers():
    with WORKERS_LOCK:
        workers = list(WORKERS.values())
        WORKERS.clear()
    for w in workers:
        w.stop()


TOOLS = [
    {
        "name": "py_exec",
        "description": (
            "Run Python in a PERSISTENT session (auto-reloads local .py + cm_helpers). "
            "Helpers: find_files, grep, fuzzy_files, git, git_diff_summary, batch_search, outline, read_slices, "
            "apply_edits, undo_edits, run_checks (auto .venv), use_venv, venv_exec, grep_out, read_json, tree, state. "
            "Shared 8800B inline cap (full output in _last_out/_last_err)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "code": {"type": "string", "description": "Python code to execute."},
                "cwd": {
                    "type": "string",
                    "description": "Working directory (persisted in session).",
                },
                "session": {
                    "type": "string",
                    "description": "Session name (default 'default'; Swarm workers: pass your worker name).",
                    "default": "default",
                },
                "reset": {
                    "type": "boolean",
                    "description": "Clear session RAM before running code.",
                    "default": False,
                },
                "max_chars": {
                    "type": "integer",
                    "description": "Inline UTF-8 cap (500-50000, default 8800).",
                    "default": DEFAULT_MAX_CHARS,
                },
                "timeout": {
                    "type": "number",
                    "description": "Timeout in seconds (1-600, default 60).",
                    "default": 60,
                },
            },
            "required": ["code"],
        },
    },
    {
        "name": "py_reset",
        "description": (
            "Reset a Python session (keeps last cwd). Swarm workers: reset only your own session; "
            "coordinator may pass session='*' after all workers finish."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "session": {
                    "type": "string",
                    "description": "Session name to reset (default 'default', or '*' for all).",
                    "default": "default",
                },
            },
        },
    },
]


def text_result(text, is_error=False):
    return {"content": [{"type": "text", "text": truncate(text)}], "isError": bool(is_error)}


def _normalize_session(raw):
    if raw is None or raw == "":
        return "default", None
    if not isinstance(raw, str) or not SESSION_RE.match(raw):
        return None, "Invalid session name '%s' (use 1-32 chars: A-Z, a-z, 0-9, _, -)." % raw
    return raw, None


def do_py_exec(args):
    code = args.get("code") or ""
    if not isinstance(code, str) or not code.strip():
        return text_result("Missing required parameter 'code'.", True)
    cwd = args.get("cwd") or None
    if cwd is not None and (not isinstance(cwd, str) or not os.path.isdir(cwd)):
        return text_result("Directory does not exist: %s" % cwd, True)
    session, err = _normalize_session(args.get("session"))
    if err:
        return text_result(err, True)
    session_arg = args.get("session")
    swarm_note = None
    if not session_arg or session_arg == "default":
        session, swarm_note = _maybe_isolate_swarm_default(session, cwd)
    try:
        timeout = float(args.get("timeout") or 60)
    except (TypeError, ValueError):
        timeout = 60.0
    timeout = max(1.0, min(timeout, 600.0))
    try:
        max_chars = int(args.get("max_chars") or DEFAULT_MAX_CHARS)
    except (TypeError, ValueError):
        max_chars = DEFAULT_MAX_CHARS
    max_chars = max(500, min(max_chars, MAX_CHARS))

    worker, err = get_worker(session)
    if err:
        return text_result(err, True)
    if args.get("reset") is True:
        worker.reset()

    result = worker.call(code, timeout, cwd, max_chars=max_chars)
    parts = []
    if swarm_note:
        parts.append(swarm_note)
    if result.get("worker_note"):
        parts.append(result["worker_note"])
    if result.get("state_note"):
        parts.append(result["state_note"])
    if result.get("reloaded"):
        parts.append("[reloaded] " + ", ".join(result["reloaded"]))
    if result.get("stdout"):
        parts.append(result["stdout"].rstrip())
    if result.get("stderr"):
        parts.append("[stderr]\n" + result["stderr"].rstrip())
    if result.get("has_value"):
        parts.append("[value] " + str(result.get("value")))
    if not parts:
        parts.append(result.get("error") or "(no output)")
    elif result.get("error"):
        parts.append(result["error"])
    is_error = not result.get("ok")
    return text_result("\n".join(parts), is_error)


def do_py_reset(args):
    raw = args.get("session")
    if raw == "*":
        stop_all_workers()
        return text_result("All Python sessions reset.")
    session, err = _normalize_session(raw)
    if err:
        return text_result(err, True)
    with WORKERS_LOCK:
        worker = WORKERS.get(session)
    if worker is not None:
        worker.reset()
    return text_result("Python session '%s' reset." % session)


def handle_call(name, args):
    if name == "py_exec":
        return do_py_exec(args)
    if name == "py_reset":
        return do_py_reset(args)
    return text_result("Unknown tool '%s'." % name, True)


def send(message):
    data = json.dumps(message, ensure_ascii=False) + "\n"
    with SEND_LOCK:
        sys.stdout.write(data)
        sys.stdout.flush()


def handle_request(req):
    method = req.get("method")
    req_id = req.get("id")
    params = req.get("params") or {}

    if method == "initialize":
        requested = params.get("protocolVersion") or DEFAULT_PROTOCOL
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": requested,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
                "instructions": (
                    "CodeModeAgy v3.3.0: pack batched searches, multi-file outlines/slices, atomic multi-file edits + verify, "
                    "and concurrent checks into one py_exec call (keep 1-2 small <=800-line reads on built-in read_file). "
                    "Preloaded helpers: find_files, grep, fuzzy_files, git (read-only), batch_search, outline, read_slices, "
                    "apply_edits, undo_edits, run_checks, grep_out, read_json, tree, state. "
                    "Output strips ANSI and enforces a shared 8800B inline cap with full text in _last_out/_last_err."
                ),
            },
        }
    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        name = params.get("name") or ""
        args = params.get("arguments") or {}
        if not isinstance(args, dict):
            args = {}
        return {"jsonrpc": "2.0", "id": req_id, "result": handle_call(name, args)}
    if method in ("resources/list", "resources/templates/list"):
        return {"jsonrpc": "2.0", "id": req_id, "result": {"resources": []}}
    if method == "prompts/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"prompts": []}}
    if method == "logging/setLevel":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "completion/complete":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"completion": {"values": []}}}
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": "Method not found: %s" % method},
    }


def _dispatch(message):
    try:
        response = handle_request(message)
    except Exception as exc:  # pragma: no cover - defensive
        response = {
            "jsonrpc": "2.0",
            "id": message.get("id"),
            "error": {"code": -32603, "message": "Internal error: %s" % exc},
        }
    send(response)


def main():
    active_threads = []
    try:
        for raw in sys.stdin:
            line = raw.strip()
            if not line:
                continue
            try:
                message = json.loads(line)
            except ValueError:
                send({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}})
                continue
            if not isinstance(message, dict) or "method" not in message:
                continue
            if "id" not in message:  # notification
                continue
            # Run tools/call on a worker thread so distinct named sessions execute in parallel.
            if message.get("method") == "tools/call":
                t = threading.Thread(target=_dispatch, args=(message,), daemon=True)
                t.start()
                active_threads = [x for x in active_threads if x.is_alive()]
                active_threads.append(t)
            else:
                _dispatch(message)
        for t in active_threads:
            t.join(timeout=5)
    finally:
        stop_all_workers()


if __name__ == "__main__":
    main()
