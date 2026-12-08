"""Canonical <mod>:<Class.func> addressing, cross-file callgraph resolution & symbol slicing."""
from __future__ import annotations

import os
import re
from typing import Dict, List, Optional, Tuple

from .syntax import IRFile, IRSymbol

_BUILTIN_CALLS = {
    # Python builtins / common stdlib methods
    "print", "len", "str", "int", "float", "bool", "list", "dict", "set", "tuple", "range",
    "enumerate", "zip", "sorted", "reversed", "min", "max", "sum", "any", "all", "abs", "round",
    "isinstance", "issubclass", "hasattr", "getattr", "setattr", "super", "type", "open",
    "format", "join", "split", "strip", "lstrip", "rstrip", "replace", "lower", "upper",
    "startswith", "endswith", "append", "extend", "insert", "pop", "get", "items", "keys", "values",
    "update", "setdefault", "copy", "clear", "add", "remove", "encode", "decode", "splitlines",
    "read", "write", "close", "flush", "Path", "ValueError", "TypeError", "KeyError", "RuntimeError",
    "OSError", "Exception",
    # JS/TS builtins
    "console.log", "console.error", "console.warn", "JSON.stringify", "JSON.parse",
    "Object.keys", "Object.values", "Object.entries", "Object.freeze", "Object.assign",
    "Array.isArray", "Math.round", "Math.floor", "Math.ceil", "Math.max", "Math.min", "Math.abs",
    "Number", "String", "Boolean", "Error", "Date", "Map", "Set", "Promise", "RegExp",
    "push", "map", "filter", "reduce", "forEach", "find", "some", "every", "includes", "slice",
    "splice", "trim", "toLowerCase", "toUpperCase", "toFixed", "toString", "parseInt", "parseFloat",
    # Lua/Luau builtins
    "pairs", "ipairs", "next", "pcall", "xpcall", "tostring", "tonumber", "typeof", "require",
    "table.insert", "table.remove", "string.format", "math.floor", "math.clamp", "task.wait",
}


def assign_module_keys(files: List[IRFile]) -> None:
    """Assign deterministic, collision-free <mod> keys across the entire repository."""
    stems: Dict[str, List[IRFile]] = {}
    for f in files:
        norm = f.rel_path.replace("\\", "/")
        parts = norm.split("/")
        base = parts[-1]
        stem = base.rsplit(".", 1)[0]
        if stem in ("__init__", "index") and len(parts) >= 2:
            key = parts[-2]
        else:
            key = stem
        stems.setdefault(key, []).append(f)

    for base_key, group in stems.items():
        if len(group) == 1:
            group[0].mod_key = base_key
            continue
        # Disambiguate colliding stems by prepending parent directory segments until unique
        depth = 1
        while True:
            cand: Dict[str, List[IRFile]] = {}
            for f in group:
                parts = f.rel_path.replace("\\", "/").split("/")
                stem = parts[-1].rsplit(".", 1)[0]
                if stem in ("__init__", "index") and len(parts) >= 2:
                    segs = parts[max(0, len(parts) - 1 - depth):-1]
                else:
                    segs = parts[max(0, len(parts) - 1 - depth):-1] + [stem]
                k = "/".join(segs) if segs else stem
                cand.setdefault(k, []).append(f)
            if all(len(v) == 1 for v in cand.values()) or depth >= 6:
                for k, flist in cand.items():
                    for idx, f in enumerate(flist):
                        f.mod_key = k if idx == 0 else "%s#%d" % (k, idx + 1)
                break
            depth += 1

    # Populate canonical sym_id on every symbol
    for f in files:
        for s in f.symbols:
            s.sym_id = "%s:%s" % (f.mod_key, s.local_key)


def build_callgraph(files: List[IRFile]) -> Dict[str, IRSymbol]:
    """Resolve cross-file callers (<) and callees (>) deterministically."""
    assign_module_keys(files)

    by_id: Dict[str, IRSymbol] = {}
    by_local: Dict[str, List[IRSymbol]] = {}
    by_name: Dict[str, List[IRSymbol]] = {}
    by_file_name: Dict[Tuple[str, str], List[IRSymbol]] = {}
    by_file_cls_method: Dict[Tuple[str, str, str], IRSymbol] = {}
    mod_to_file: Dict[str, IRFile] = {}

    for f in files:
        mod_to_file[f.mod_key] = f
        short_mod = f.mod_key.rsplit("/", 1)[-1]
        mod_to_file.setdefault(short_mod, f)
        for s in f.symbols:
            by_id[s.sym_id] = s
            by_local.setdefault(s.local_key, []).append(s)
            by_name.setdefault(s.name, []).append(s)
            by_file_name.setdefault((f.rel_path, s.name), []).append(s)
            if s.cls_name:
                by_file_cls_method[(f.rel_path, s.cls_name, s.name)] = s

    # Clear existing edges before resolving
    for s in by_id.values():
        s.callers = []
        s.callees = []

    for f in files:
        imp_tokens = set()
        for imp in f.imports:
            for tok in re.split(r"[./\\]", imp):
                if tok and tok not in ("src", "lib", "app", "mjs", "js", "ts", "py"):
                    imp_tokens.add(tok)

        for s in f.symbols:
            resolved_out: List[str] = []
            seen_out = set()
            for raw in s.raw_calls:
                if raw in _BUILTIN_CALLS:
                    continue
                target: Optional[IRSymbol] = None

                if "." in raw:
                    left, right = raw.rsplit(".", 1)
                    if right in _BUILTIN_CALLS:
                        continue
                    # 1. self.m / this.m / cls.m -> exact same-class method
                    if left in ("self", "this", "cls") and s.cls_name:
                        target = by_file_cls_method.get((f.rel_path, s.cls_name, right))
                    # 2. Class.method exact local match
                    if target is None:
                        cands = by_local.get("%s.%s" % (left.rsplit(".", 1)[-1], right), [])
                        if len(cands) == 1:
                            target = cands[0]
                    # 3. mod.fn match
                    if target is None:
                        mf = mod_to_file.get(left.rsplit(".", 1)[-1])
                        if mf is not None:
                            mc = by_file_name.get((mf.rel_path, right), [])
                            if len(mc) == 1:
                                target = mc[0]
                    # 4. Unique method/function name across repo (e.g., obj.save() -> single save method in imported module)
                    if target is None:
                        cands = by_name.get(right, [])
                        if len(cands) == 1:
                            target = cands[0]
                        elif 1 < len(cands) <= 4 and imp_tokens:
                            imp_hits = [
                                c for c in cands
                                if c.rel_path != f.rel_path and (
                                    c.sym_id.split(":", 1)[0].rsplit("/", 1)[-1] in imp_tokens
                                    or (c.cls_name and c.cls_name in imp_tokens)
                                )
                            ]
                            if len(imp_hits) == 1:
                                target = imp_hits[0]
                else:
                    # Bare call fn()
                    # 1. Same file first
                    same = by_file_name.get((f.rel_path, raw), [])
                    if len(same) == 1:
                        target = same[0]
                    else:
                        cands = by_name.get(raw, [])
                        if len(cands) == 1:
                            target = cands[0]
                        elif 1 < len(cands) <= 4 and imp_tokens:
                            imp_hits = [
                                c for c in cands
                                if c.sym_id.split(":", 1)[0].rsplit("/", 1)[-1] in imp_tokens
                                or c.name in imp_tokens
                            ]
                            if len(imp_hits) == 1:
                                target = imp_hits[0]

                if target is not None and target.sym_id != s.sym_id and target.sym_id not in seen_out:
                    seen_out.add(target.sym_id)
                    resolved_out.append(target.sym_id)

            s.callees = resolved_out
            for tid in resolved_out:
                tgt = by_id.get(tid)
                if tgt is not None and s.sym_id not in tgt.callers:
                    tgt.callers.append(s.sym_id)

    # Sort caller/callee lists deterministically (production code before test files, then hotter symbols)
    def _is_test_id(cid: str) -> int:
        sym = by_id.get(cid)
        rp = (sym.rel_path if sym else cid).lower()
        return 1 if ("test" in rp or "spec" in rp) else 0

    for s in by_id.values():
        s.callers.sort(key=lambda cid: (_is_test_id(cid), -len(by_id[cid].callers) if cid in by_id else 0, cid))
        s.callees.sort(key=lambda cid: (_is_test_id(cid), -len(by_id[cid].callers) if cid in by_id else 0, cid))

    return by_id


_LINE_SPEC_RE = re.compile(r"^(.+):(\d+)(?:-(\d+))?$")


def resolve_slice_target(
    root: str,
    target: str,
    by_id: Dict[str, IRSymbol],
    max_lines: int = 120,
) -> Tuple[Optional[str], int, int, Optional[str]]:
    """Resolve either 'path/to/file.py:10-40' OR canonical symbol ID 'mod:Class.func' to (rel_path, start, end, error)."""
    t = (target or "").strip()
    if not t:
        return None, 0, 0, "Empty slice target."

    # 1. Explicit file:line[-end] format
    m = _LINE_SPEC_RE.match(t)
    if m:
        p = m.group(1)
        s = max(1, int(m.group(2)))
        e = max(s, int(m.group(3))) if m.group(3) else min(s + 59, s + max_lines - 1)
        return p, s, e, None

    # 2. Exact canonical symbol ID (e.g. engine:WorkflowEngine.move_task)
    if t in by_id:
        sym = by_id[t]
        end = min(sym.end_line, sym.start_line + max_lines - 1)
        return sym.rel_path, sym.start_line, end, None

    # 3. Suffix / case-insensitive unique match (e.g. WorkflowEngine.move_task or move_task)
    t_low = t.lower()
    exact_local = [s for s in by_id.values() if s.local_key.lower() == t_low or s.sym_id.lower() == t_low]
    if len(exact_local) == 1:
        sym = exact_local[0]
        return sym.rel_path, sym.start_line, min(sym.end_line, sym.start_line + max_lines - 1), None

    bare_hits = [s for s in by_id.values() if s.name.lower() == t_low]
    if len(bare_hits) == 1:
        sym = bare_hits[0]
        return sym.rel_path, sym.start_line, min(sym.end_line, sym.start_line + max_lines - 1), None
    if len(bare_hits) > 1 or len(exact_local) > 1:
        cands = (exact_local or bare_hits)[:6]
        return None, 0, 0, "Ambiguous symbol %r; specify one of: %s" % (t, ", ".join(c.sym_id for c in cands))

    return None, 0, 0, "Symbol or range not found: %r" % (t,)


def read_slice_text(root: str, target: str, by_id: Dict[str, IRSymbol], max_lines: int = 120) -> str:
    """Read exact line range or canonical symbol body safely within workspace root (symlink & .git safe)."""
    from .cache import ensure_within_root

    rel, start, end, err = resolve_slice_target(root, target, by_id, max_lines=max_lines)
    if err or not rel:
        return "[error] %s" % (err or "unresolved target")
    root_abs = os.path.abspath(root)
    try:
        full = ensure_within_root(root_abs, rel, block_git=True)
    except ValueError as exc:
        msg = str(exc).replace("Blocked path", "Blocked read")
        return "[error] %s" % msg
    if not os.path.isfile(full):
        return "[missing file] %s" % rel
    try:
        with open(full, "r", encoding="utf-8", errors="replace") as fh:
            lines = fh.readlines()
    except OSError as exc:
        return "[error] %s" % exc
    total = len(lines)
    s_idx = max(1, min(start, total)) if total else 1
    e_idx = max(s_idx, min(end, total)) if total else 0
    rel_disp = os.path.relpath(full, root_abs).replace("\\", "/")
    out = ["# %s L%d-%d (of %d)" % (rel_disp, s_idx, e_idx, total)]
    for i in range(s_idx, e_idx + 1):
        out.append("%d: %s" % (i, lines[i - 1].rstrip("\r\n")))
    return "\n".join(out)


def read_slices_batch(
    root: str,
    targets: List[str],
    by_id: Dict[str, IRSymbol],
    max_lines: int = 120,
    max_chars: int = 8800,
) -> str:
    """Read multiple canonical symbol IDs or file:L1-L2 ranges in 1 call within max_chars."""
    from .syntax import slice_utf8_bytes

    cleaned: List[str] = []
    for raw in targets or []:
        for part in str(raw).split(","):
            p = part.strip()
            if p and p not in cleaned:
                cleaned.append(p)
    if not cleaned:
        return "[error] No slice targets provided."
    if len(cleaned) == 1:
        return slice_utf8_bytes(read_slice_text(root, cleaned[0], by_id, max_lines=max_lines), max_chars)

    per_cap = max(350, (max_chars - 120) // len(cleaned))
    blocks: List[str] = []
    for tgt in cleaned[:12]:
        txt = read_slice_text(root, tgt, by_id, max_lines=max_lines)
        blocks.append(slice_utf8_bytes(txt, per_cap, suffix="\n... [slice capped]"))
    return slice_utf8_bytes("\n\n".join(blocks), max_chars)


def find_caller_sites(
    root: str,
    files: List[IRFile],
    by_id: Dict[str, IRSymbol],
    target: str,
    max_chars: int = 7800,
    max_sites: int = 40,
) -> str:
    """Find exact call-site file paths, line numbers, enclosing symbols, and snippets for target."""
    from .cache import ensure_within_root
    from .syntax import ascii_sanitize, slice_utf8_bytes

    t = (target or "").strip()
    if not t:
        return "[error] Empty callers target."

    # Resolve definition symbol(s)
    defs: List[IRSymbol] = []
    if t in by_id:
        defs = [by_id[t]]
    else:
        t_low = t.lower()
        exact = [s for s in by_id.values() if s.sym_id.lower() == t_low or s.local_key.lower() == t_low]
        if exact:
            defs = exact
        else:
            bare = t.rsplit(":", 1)[-1].rsplit(".", 1)[-1].lower()
            defs = [s for s in by_id.values() if s.name.lower() == bare]

    bare_name = defs[0].name if defs else t.rsplit(":", 1)[-1].rsplit(".", 1)[-1]
    def_spans = {(d.rel_path, d.start_line) for d in defs}
    call_re = re.compile(r"(?:\b|[.:])" + re.escape(bare_name) + r"\s*\(")
    def_kw_re = re.compile(r"^\s*(?:async\s+)?(?:def|function|local\s+function|func|fn|class)\b")

    root_abs = os.path.abspath(root)
    sites_by_file: Dict[str, List[Tuple[int, str, str]]] = {}
    total_sites = 0

    for f in files:
        try:
            full = ensure_within_root(root_abs, f.rel_path, block_git=True)
        except ValueError:
            continue
        try:
            with open(full, "r", encoding="utf-8", errors="replace") as fh:
                content = fh.read()
        except OSError:
            continue
        if bare_name not in content:
            continue
        lines = content.splitlines()
        # Map line -> enclosing symbol quickly
        for idx, raw_ln in enumerate(lines):
            lineno = idx + 1
            if (f.rel_path, lineno) in def_spans:
                continue
            stripped = raw_ln.strip()
            if not stripped or stripped.startswith(("//", "--", "#", "/*", "*")):
                continue
            if def_kw_re.match(raw_ln) and bare_name in raw_ln:
                continue
            if call_re.search(raw_ln):
                enclosing = ""
                for s in f.symbols:
                    if s.start_line <= lineno <= s.end_line:
                        enclosing = s.sym_id
                        break
                snip = ascii_sanitize(stripped, allow_utf8_payload=True)
                if len(snip) > 96:
                    snip = snip[:93] + "..."
                sites_by_file.setdefault(f.rel_path, []).append((lineno, enclosing, snip))
                total_sites += 1

    # Production files before test files, then higher site count
    ordered_files = sorted(
        sites_by_file.items(),
        key=lambda kv: (1 if ("test" in kv[0].lower() or "spec" in kv[0].lower()) else 0, -len(kv[1]), kv[0]),
    )
    prod_files = sum(1 for rp, _ in ordered_files if "test" not in rp.lower() and "spec" not in rp.lower())

    out: List[str] = []
    for d in defs[:4]:
        f_obj = next((x for x in files if x.rel_path == d.rel_path), None)
        lc = f_obj.line_count if f_obj else 0
        out.append("def %s (%s L%d-%d of %dL) (%s)" % (d.sym_id, d.rel_path, d.start_line, d.end_line, lc, d.args))
    out.append(
        "callers %s (%d files [%d prod], %d sites) [static heuristic; verify dynamic dispatch/aliases via tests]:"
        % (bare_name, len(ordered_files), prod_files, total_sites)
    )
    shown = 0
    for rp, slist in ordered_files:
        for lineno, enc, snip in slist[:3]:
            if shown >= max_sites:
                break
            enc_tag = (" [%s]" % enc) if enc else ""
            out.append("  %s:%d%s %s" % (rp, lineno, enc_tag, snip))
            shown += 1
        if len(slist) > 3 and shown < max_sites:
            out.append("  %s (+%d more sites in file)" % (rp, len(slist) - 3))
        if shown >= max_sites:
            break
    if total_sites > shown:
        out.append("# +%d more call sites omitted" % (total_sites - shown))
    return slice_utf8_bytes("\n".join(out), max_chars)
