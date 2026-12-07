#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Installer & diagnostics for CodeModeAgy MCP server and plugin rules.

Usage:
  python install_antigravity.py                       # Dry run: print JSON snippet & detected paths
  python install_antigravity.py --write               # Install MCP entry + plugin rules (preserves saved eager/lazy mode)
  python install_antigravity.py --write --lazy        # Install in Lazy mode (call_mcp_tool; immune to eager-budget eviction)
  python install_antigravity.py --write --eager       # Install in Eager mode (direct mcp_code-mode_py_exec)
  python install_antigravity.py --tool-loading lazy   # Alias for --lazy (or eager)
  python install_antigravity.py --doctor              # Verify installation, schema size, conflicts & live JSON-RPC check
  python install_antigravity.py --uninstall           # Remove MCP entry + plugin rules (with backups)
"""
import json
import os
import shutil
import subprocess
import sys
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

BASE = os.path.dirname(os.path.abspath(__file__))
PYTHON = sys.executable
SERVER = os.path.join(BASE, "server.py")
WORKER = os.path.join(BASE, "worker.py")
HELPERS = os.path.join(BASE, "cm_helpers.py")
SESSION_START = os.path.join(BASE, "session_start.py")
PLUGIN_SRC = os.path.join(BASE, "plugin")
HOME = os.path.expanduser("~")

MCP_CANDIDATES = [
    os.path.join(HOME, ".gemini", "config", "mcp_config.json"),
    os.path.join(HOME, ".gemini", "antigravity", "mcp_config.json"),
    os.path.join(HOME, ".antigravity", "mcp.json"),
    os.path.join(HOME, "AppData", "Roaming", "Antigravity", "User", "mcp.json"),
    os.path.join(HOME, "AppData", "Roaming", "Antigravity IDE", "User", "mcp.json"),
    os.path.join(HOME, "Library", "Application Support", "Antigravity", "User", "mcp.json"),
    os.path.join(HOME, ".config", "Antigravity", "User", "mcp.json"),
]

PLUGIN_DIR = os.path.join(HOME, ".gemini", "config", "plugins", "code-mode")
PREFS_PATH = os.path.join(PLUGIN_DIR, ".codemode_prefs.json")
BACKUP_DIR = os.path.join(HOME, ".gemini", "config", "backups")
VALID_TOOL_LOADING = ("eager", "lazy")
EAGER_SCHEMA_LIMIT_BYTES = 1280


def build_entry(tool_loading="eager"):
    entry = {
        "command": PYTHON,
        "args": ["-u", SERVER],
    }
    if tool_loading == "eager":
        entry["tools"] = {
            "py_exec": {
                "eager": True,
            },
        }
    return entry


def parse_tool_loading_cli(argv):
    """Parse --lazy / --eager / --tool-loading eager|lazy from argv.

    Returns (mode_or_None, error_or_None).
    """
    chosen = None
    i = 1
    while i < len(argv):
        arg = argv[i]
        val = None
        if arg == "--lazy":
            val = "lazy"
        elif arg == "--eager":
            val = "eager"
        elif arg == "--tool-loading":
            if i + 1 >= len(argv):
                return None, "Missing value after --tool-loading (expected: eager | lazy)"
            i += 1
            val = argv[i].strip().lower()
        elif arg.startswith("--tool-loading="):
            val = arg.split("=", 1)[1].strip().lower()
        if val is not None:
            if val not in VALID_TOOL_LOADING:
                return None, "Invalid tool-loading value %r (expected: eager | lazy)" % (val,)
            if chosen is not None and chosen != val:
                return None, "Conflicting tool-loading flags: %r vs %r" % (chosen, val)
            chosen = val
        i += 1
    return chosen, None


def load_saved_tool_loading():
    try:
        with open(PREFS_PATH, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        val = str(data.get("toolLoading") or "").strip().lower()
        if val in VALID_TOOL_LOADING:
            return val
    except (OSError, ValueError, AttributeError):
        pass
    return None


def save_tool_loading(mode):
    try:
        os.makedirs(PLUGIN_DIR, exist_ok=True)
        with open(PREFS_PATH, "w", encoding="utf-8", newline="\n") as fh:
            json.dump({"toolLoading": mode}, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
    except OSError:
        pass


def infer_entry_tool_loading(entry):
    if not isinstance(entry, dict):
        return None
    tools = entry.get("tools")
    if isinstance(tools, dict):
        py_cfg = tools.get("py_exec")
        if isinstance(py_cfg, dict) and py_cfg.get("eager") is True:
            return "eager"
    return "lazy"


def resolve_tool_loading(cli_mode, existing_entry=None):
    if cli_mode in VALID_TOOL_LOADING:
        return cli_mode
    env_mode = (os.environ.get("CODEMODE_TOOL_LOADING") or "").strip().lower()
    if env_mode in VALID_TOOL_LOADING:
        return env_mode
    saved = load_saved_tool_loading()
    if saved in VALID_TOOL_LOADING:
        return saved
    inferred = infer_entry_tool_loading(existing_entry)
    if inferred in VALID_TOOL_LOADING:
        return inferred
    return "eager"


def _unique_backup_path(base_path):
    cand = base_path
    n = 1
    while os.path.exists(cand):
        cand = "%s-%d" % (base_path, n)
        n += 1
    return cand


def snippet(tool_loading="eager"):
    return json.dumps({"mcpServers": {"code-mode": build_entry(tool_loading)}}, ensure_ascii=False, indent=2)


def install_plugin(tool_loading="eager"):
    if not os.path.isdir(PLUGIN_SRC):
        print("Plugin folder not found, skipping:", PLUGIN_SRC)
        return
    plugins_root = os.path.dirname(PLUGIN_DIR)
    os.makedirs(plugins_root, exist_ok=True)
    for name in sorted(os.listdir(plugins_root)):
        src = os.path.join(plugins_root, name)
        if name.startswith("code-mode.bak-") and os.path.isdir(src):
            os.makedirs(BACKUP_DIR, exist_ok=True)
            dst = os.path.join(BACKUP_DIR, name)
            if os.path.exists(dst):
                dst = dst + "-" + time.strftime("%H%M%S")
            shutil.move(src, dst)
            print("Moved legacy plugin backup:", dst)
    if os.path.isdir(PLUGIN_DIR):
        os.makedirs(BACKUP_DIR, exist_ok=True)
        backup = _unique_backup_path(os.path.join(BACKUP_DIR, "code-mode.bak-" + time.strftime("%Y%m%d-%H%M%S")))
        shutil.copytree(PLUGIN_DIR, backup)
        print("Backed up plugin:", backup)
    shutil.copytree(PLUGIN_SRC, PLUGIN_DIR, dirs_exist_ok=True)
    # Use bare `python` when available on PATH so hooks.json works identically in CMD, PowerShell, and Git Bash.
    # (Forward-slash drive paths like C:/.../python.exe break cmd.exe; quoted paths break PowerShell.)
    if shutil.which("python"):
        py_cmd = "python"
    elif " " not in PYTHON:
        py_cmd = PYTHON
    else:
        py_cmd = "python"
    hook_cmd = '%s -u "%s"' % (py_cmd, SESSION_START.replace("\\", "/"))
    hooks_payload = {
        "code-mode-snapshot": {
            "SessionStart": [
                {
                    "type": "command",
                    "command": hook_cmd,
                    "timeout": 5,
                }
            ]
        }
    }
    with open(os.path.join(PLUGIN_DIR, "hooks.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(hooks_payload, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    save_tool_loading(tool_loading)
    print("Installed plugin:", PLUGIN_DIR)


def do_uninstall(no_plugin=False):
    removed_any = False
    found = [p for p in MCP_CANDIDATES if os.path.exists(p)]
    for path in found:
        try:
            with open(path, "r", encoding="utf-8") as fh:
                raw = fh.read().strip()
            data = json.loads(raw) if raw else {}
        except (OSError, ValueError) as exc:
            print("Skipped", path, "-", exc)
            continue
        servers = data.get("mcpServers")
        if isinstance(servers, dict) and "code-mode" in servers:
            backup = _unique_backup_path(path + ".bak-" + time.strftime("%Y%m%d-%H%M%S"))
            shutil.copy2(path, backup)
            print("Backed up MCP config:", backup)
            del servers["code-mode"]
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(data, fh, ensure_ascii=False, indent=2)
                fh.write("\n")
            print("Removed 'code-mode' from:", path)
            removed_any = True

    if not no_plugin and os.path.isdir(PLUGIN_DIR):
        os.makedirs(BACKUP_DIR, exist_ok=True)
        backup = _unique_backup_path(os.path.join(BACKUP_DIR, "code-mode.uninstalled-" + time.strftime("%Y%m%d-%H%M%S")))
        shutil.copytree(PLUGIN_DIR, backup)
        shutil.rmtree(PLUGIN_DIR)
        print("Backed up and removed plugin:", PLUGIN_DIR)
        print("Backup saved at:", backup)
        removed_any = True

    if not removed_any:
        print("Nothing to uninstall (no 'code-mode' MCP entry or plugin found).")
    else:
        print("\nUninstall complete. Restart Antigravity to apply changes.")
    return 0


def _read_json_safe(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def _count_eager_tools_in_servers(servers):
    total = 0
    if not isinstance(servers, dict):
        return 0
    for srv in servers.values():
        if not isinstance(srv, dict) or srv.get("disabled") is True:
            continue
        tools = srv.get("tools")
        if isinstance(tools, dict):
            for meta in tools.values():
                if isinstance(meta, dict) and meta.get("eager") is True and meta.get("enabled") is not False:
                    total += 1
    return total


def do_doctor():
    ok = True

    def check(cond, label, detail=""):
        nonlocal ok
        tag = "[OK]" if cond else "[!!]"
        if not cond:
            ok = False
        print("%s %s%s" % (tag, label, (" — " + detail) if detail else ""))

    def warn(label, detail=""):
        print("[WARN] %s%s" % (label, (" — " + detail) if detail else ""))

    check(os.path.exists(PYTHON), "Python interpreter", PYTHON)
    check(os.path.exists(SERVER), "server.py", SERVER)
    check(os.path.exists(WORKER), "worker.py", WORKER)
    check(os.path.exists(HELPERS), "cm_helpers.py", HELPERS)
    check(os.path.exists(SESSION_START), "session_start.py", SESSION_START)

    mcp_installed = []
    global_server_count = 0
    total_eager_tools = 0
    for path in MCP_CANDIDATES:
        if not os.path.exists(path):
            continue
        data = _read_json_safe(path)
        if not isinstance(data, dict):
            continue
        servers = data.get("mcpServers") or {}
        if isinstance(servers, dict):
            global_server_count = max(global_server_count, len(servers))
            total_eager_tools += _count_eager_tools_in_servers(servers)
            entry = servers.get("code-mode")
            if isinstance(entry, dict):
                mcp_installed.append((path, entry))

    check(
        bool(mcp_installed),
        "MCP config registered",
        mcp_installed[0][0] if mcp_installed else "run --write to register",
    )
    active_mode = "eager"
    if mcp_installed:
        entry = mcp_installed[0][1]
        args = entry.get("args") or []
        points_here = any(os.path.normcase(str(a)) == os.path.normcase(SERVER) for a in args)
        check(points_here, "MCP config points to this server.py", str(args))

        active_mode = infer_entry_tool_loading(entry) or "lazy"
        disabled_tools = entry.get("disabledTools") or []
        py_cfg = ((entry.get("tools") or {}).get("py_exec") or {}) if isinstance(entry.get("tools"), dict) else {}
        py_enabled = (
            entry.get("disabled") is not True
            and "py_exec" not in disabled_tools
            and (not isinstance(py_cfg, dict) or py_cfg.get("enabled") is not False)
        )
        check(
            py_enabled,
            "py_exec enabled in mcp_config.json",
            "mode=%s%s"
            % (
                active_mode,
                " (call_mcp_tool; immune to eager-budget eviction)" if active_mode == "lazy" else " (direct eager tool)",
            ),
        )

    plugin_rules = os.path.join(PLUGIN_DIR, "rules", "AGENTS.md")
    plugin_hooks = os.path.join(PLUGIN_DIR, "hooks.json")
    check(os.path.isfile(plugin_rules), "Antigravity plugin rules", plugin_rules)
    check(os.path.isfile(plugin_hooks), "Antigravity SessionStart hooks.json", plugin_hooks)

    # Check Antigravity host plugin conflicts & eager-budget pressure (advisory warnings)
    host_cfg = _read_json_safe(os.path.join(HOME, ".gemini", "config", "config.json")) or {}
    plugins_meta = host_cfg.get("plugins") if isinstance(host_cfg.get("plugins"), dict) else {}
    plugins_root = os.path.join(HOME, ".gemini", "config", "plugins")
    agy_fast_enabled = False
    if os.path.isdir(plugins_root):
        for pname in sorted(os.listdir(plugins_root)):
            pdir = os.path.join(plugins_root, pname)
            if not os.path.isdir(pdir):
                continue
            pmeta = plugins_meta.get(pname)
            if isinstance(pmeta, dict) and pmeta.get("enabled") is False:
                continue
            if pname.lower() == "agy-fast":
                agy_fast_enabled = True
            pmcp = _read_json_safe(os.path.join(pdir, "mcp_config.json"))
            if isinstance(pmcp, dict):
                total_eager_tools += _count_eager_tools_in_servers(pmcp.get("mcpServers") or {})

    if agy_fast_enabled:
        warn(
            "Overlapping plugin 'agy-fast' is also enabled",
            "running both increases Antigravity eager-tool budget pressure and runs duplicate SessionStart hooks/AGENTS.md. "
            "Disable one plugin or switch CodeModeAgy to lazy: python install_antigravity.py --write --lazy",
        )
    if active_mode == "eager" and (global_server_count >= 10 or total_eager_tools >= 5):
        warn(
            "High MCP / eager tool footprint detected",
            "%d servers, %d eager tools declared. If Antigravity ever reports 'tool py_exec is not enabled' (eager eviction), "
            "switch to Lazy mode: python install_antigravity.py --write --lazy" % (global_server_count, total_eager_tools),
        )

    # Live SessionStart hook smoke test
    hook_ok = False
    hook_detail = ""
    try:
        t0 = time.perf_counter()
        hp = subprocess.run(
            [PYTHON, "-u", SESSION_START],
            input=json.dumps({"workspaceDir": BASE}),
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=5,
        )
        ms = (time.perf_counter() - t0) * 1000.0
        hdata = json.loads(hp.stdout.strip() or "{}")
        msg = ((hdata.get("injectSteps") or [{}])[0].get("systemMessage") or {}).get("systemMessage", "")
        hook_ok = hp.returncode == 0 and "[code-mode startup snapshot]" in msg and len(msg.encode("utf-8")) <= 1500
        hook_detail = "%.0fms | %dB" % (ms, len(msg.encode("utf-8")))
    except Exception as exc:
        hook_detail = str(exc)
    check(hook_ok, "Live SessionStart snapshot hook", hook_detail)

    # Live JSON-RPC smoke test against server.py
    live_ok = False
    live_detail = ""
    schema_ok = False
    schema_detail = ""
    try:
        proc = subprocess.Popen(
            [PYTHON, "-u", SERVER],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
        )
        try:
            def rpc(req_id, method, params=None):
                msg = {"jsonrpc": "2.0", "id": req_id, "method": method}
                if params is not None:
                    msg["params"] = params
                proc.stdin.write(json.dumps(msg) + "\n")
                proc.stdin.flush()
                line = proc.stdout.readline()
                if not line:
                    raise RuntimeError("no response: " + proc.stderr.read())
                return json.loads(line)

            init = rpc(1, "initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "doctor"}})
            ver = init["result"]["serverInfo"]["version"]
            tlist = rpc(2, "tools/list")
            tools = tlist["result"]["tools"]
            py_tool = next((t for t in tools if t.get("name") == "py_exec"), None)
            if py_tool:
                py_bytes = len(json.dumps(py_tool, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))
                schema_ok = py_bytes <= EAGER_SCHEMA_LIMIT_BYTES
                schema_detail = "py_exec=%dB (limit <=%dB)" % (py_bytes, EAGER_SCHEMA_LIMIT_BYTES)
            res = rpc(
                3,
                "tools/call",
                {
                    "name": "py_exec",
                    "arguments": {
                        "code": (
                            "assert all(callable(globals().get(k)) for k in "
                            "('find_files','grep','fuzzy_files','git','batch_search','outline','read_slices','apply_edits','undo_edits','run_checks','state'))\n"
                            "print(len(find_files('*.py')), state().splitlines()[0])"
                        ),
                        "cwd": BASE,
                    },
                },
            )
            txt = res["result"]["content"][0]["text"]
            rpc(4, "tools/call", {"name": "py_reset", "arguments": {"session": "*"}})
            live_ok = not res["result"].get("isError") and "Session RAM" in txt
            live_detail = "v%s | %s" % (ver, txt.replace("\n", " "))
        finally:
            try:
                proc.stdin.close()
            except OSError:
                pass
            proc.wait(timeout=5)
    except Exception as exc:
        live_detail = str(exc)

    check(schema_ok, "Compact py_exec tool schema", schema_detail)
    check(live_ok, "Live MCP JSON-RPC + helpers check", live_detail)
    print("\nDoctor result:", "HEALTHY" if ok else "ISSUES FOUND")
    return 0 if ok else 1


def main():
    write_mode = "--write" in sys.argv
    no_plugin = "--no-plugin" in sys.argv
    uninstall_mode = "--uninstall" in sys.argv
    doctor_mode = "--doctor" in sys.argv

    cli_mode, err = parse_tool_loading_cli(sys.argv)
    if err:
        print("Error:", err, file=sys.stderr)
        return 2

    if doctor_mode:
        return do_doctor()
    if uninstall_mode:
        return do_uninstall(no_plugin=no_plugin)

    found = [p for p in MCP_CANDIDATES if os.path.exists(p)]
    default_gemini_cfg = MCP_CANDIDATES[0]
    existing_entry = None
    for p in found:
        data = _read_json_safe(p)
        if isinstance(data, dict):
            ent = (data.get("mcpServers") or {}).get("code-mode")
            if isinstance(ent, dict):
                existing_entry = ent
                break
    tool_loading = resolve_tool_loading(cli_mode, existing_entry=existing_entry)

    print("Python :", PYTHON)
    print("Server :", SERVER)
    print("Plugin :", PLUGIN_SRC)
    print("Loading:", tool_loading)
    print("Exists :", os.path.exists(PYTHON), "/", os.path.exists(SERVER), "/", os.path.isdir(PLUGIN_SRC))
    print()
    print(snippet(tool_loading))
    print()

    if not write_mode:
        if found:
            print("Detected MCP config file(s) (pass --write to update):")
            for p in found:
                print(" -", p)
        else:
            print("No existing Antigravity MCP config file found.")
            print("Pass --write to create/update ~/.gemini/config/mcp_config.json,")
            print("or paste the JSON snippet above into Settings > MCP.")
        if not no_plugin:
            print("Plugin target (installed with --write unless --no-plugin is passed):")
            print(" -", PLUGIN_DIR)
        return 0

    targets = found if found else [default_gemini_cfg]
    entry = build_entry(tool_loading)
    for path in targets:
        try:
            if os.path.exists(path):
                with open(path, "r", encoding="utf-8") as fh:
                    raw = fh.read().strip()
                data = json.loads(raw) if raw else {}
                if not isinstance(data, dict):
                    raise ValueError("JSON root is not an object")
                backup = _unique_backup_path(path + ".bak-" + time.strftime("%Y%m%d-%H%M%S"))
                shutil.copy2(path, backup)
                print("Backed up MCP config:", backup)
            else:
                os.makedirs(os.path.dirname(path), exist_ok=True)
                data = {}
        except (OSError, ValueError) as exc:
            print("Skipped", path, "-", exc)
            continue

        servers = data.setdefault("mcpServers", {})
        if not isinstance(servers, dict):
            print("Skipped", path, "- mcpServers is not an object")
            continue
        servers["code-mode"] = entry
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
        print("Updated MCP config (%s mode):" % tool_loading, path)

    if not no_plugin:
        install_plugin(tool_loading=tool_loading)
    else:
        save_tool_loading(tool_loading)

    print("\nDone. Restart Antigravity (or open a New Chat) to load the updated MCP tools and rules.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
