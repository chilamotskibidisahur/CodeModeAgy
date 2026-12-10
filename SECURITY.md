# Security Policy — CodeModeAgy

## Supported Versions

| Version | Supported |
|---|---|
| `1.1.x` | Yes |
| `< 1.1.0` | No (upgrade to latest `1.1.x` for symlink/junction, secret-file, and `--workspace-root` hardening) |

---

## Security Architecture & Trust Boundaries

CodeModeAgy uses an explicit **split-privilege architecture** so MCP hosts (Claude Desktop, Claude Code, Google Antigravity, Cursor, Codex) can separate safe read-only code navigation from local execution:

1. **Static Read-Only Surface (`cm_read`, `ir_read`):**
   - Annotated with `readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false`.
   - Zero `exec()` / `eval()`, zero disk writes, zero network calls.
   - Enforces workspace root containment, symlink and Windows NTFS directory junction resolution (including dangling junctions via `os.path.lexists()` + `os.path.realpath()`), `.git` blocking (case-folded for macOS `.GIT` and Windows trailing-dot `.git.`), NUL byte & Windows Alternate Data Stream (`file:stream`) rejection, and default blocking of sensitive secret files (`.env`, `*.pem`, `*.key`, `id_rsa`, `credentials.json`, `.ssh/`, `.aws/`, `.gnupg/`, `.kube/`).
   - Read-only `git()` uses a strict subcommand/flag allowlist, blocks secret-file git specs (e.g., `HEAD:.env`), and disables git hooks/locks (`GIT_OPTIONAL_LOCKS=0`, `-c core.fsmonitor=false`).

2. **Execution Surface (`py_exec`, `py_reset`):**
   - Annotated with `readOnlyHint: false, destructiveHint: true, openWorldHint: true`.
   - **Honest trust boundary:** `py_exec` runs Python in a local subprocess with your host OS user privileges — equivalent to giving the AI agent a local terminal/shell. It is **not** an OS container or kernel sandbox.
   - Built-in helper `apply_edits()` enforces workspace-root containment, symlink/junction checks, `.git` blocking, secret-file blocking, and in-RAM `undo_edits()` snapshots.

3. **Hard Lockdown Modes (Recommended for Untrusted Repos or Claude Desktop):**
   - **`--readonly` (`CODEMODE_MODE=readonly`):** Physically removes `py_exec`, `py_reset`, and `ir_write` from `tools/list` and rejects any direct call to them at the server layer.
   - **`--workspace-root <dir>` (`CODEMODE_WORKSPACE_ROOT` / `MEMIR_WORKSPACE_ROOT`):** Hard-pins every `cm_read`, `ir_read`, and `ir_write` operation (including `cm_read(op="diff")` and `op="map"`) to subdirectories of `<dir>`, disables global cwd inference, and pins `py_exec`'s `cwd` parameter and `apply_edits()` helper to `<dir>`. *(Note: arbitrary Python `open()`/`os.chdir()` inside `py_exec` still requires `--readonly` or an OS container/VM for hard OS isolation.)*

### Recommended Hardened Configuration (Claude Desktop / Claude Code / Any MCP Host)

**Strict Read-Only + Workspace-Pinned (highest privacy/safety):**

```json
{
  "mcpServers": {
    "code-mode": {
      "command": "python",
      "args": [
        "-u",
        "/path/to/CodeModeAgy/server.py",
        "--readonly",
        "--workspace-root",
        "/path/to/your/project"
      ]
    }
  }
}
```

**Split-Privilege + Workspace-Pinned (read-only `cm_read` + workspace-pinned `py_exec`):**

```json
{
  "mcpServers": {
    "code-mode": {
      "command": "python",
      "args": [
        "-u",
        "/path/to/CodeModeAgy/server.py",
        "--workspace-root",
        "/path/to/your/project"
      ]
    }
  }
}
```

For untrusted third-party repositories where you still want `py_exec`, run the MCP server inside an OS container (Docker/Podman) or VM.

---

## Reporting a Vulnerability

Please **do not** disclose security vulnerabilities in public GitHub issues.

- Report privately via **GitHub Security Advisories**: https://github.com/memir-dev/CodeModeAgy/security/advisories/new
- Include: affected version/commit, OS & Python version, reproduction steps or PoC, and potential impact.
- We aim to acknowledge reports within **72 hours** and release a verified fix promptly.

For privacy and data-handling details, see [PRIVACY.md](PRIVACY.md).
