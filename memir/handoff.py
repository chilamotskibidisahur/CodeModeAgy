"""Context handoff packer (pack_handoff) and <verb>_<entity> symbol queryability linter."""
from __future__ import annotations

import re
from typing import Dict, List, Optional, Sequence, Tuple

from .syntax import (
    DEFAULT_MAX_CHARS,
    IRDocument,
    IRSymbol,
    ascii_sanitize,
    format_file_header,
    format_memory_line,
    format_route_line,
    format_symbol_line,
    format_table_line,
    slice_utf8_bytes,
)

_STOP_TASK_WORDS = {
    "the", "and", "for", "with", "that", "this", "from", "into", "when", "then", "have",
    "should", "must", "will", "add", "fix", "update", "implement", "check", "make", "code",
    "file", "files", "function", "feature", "task", "project", "change", "changes",
    "cua", "cho", "voi", "trong", "khi", "cac", "mot", "nhung", "hay", "lam", "sua", "them",
}

_GENERIC_BARE_NAMES = {
    "handle", "process", "do_it", "do_work", "do_stuff", "helper", "func", "fn",
    "tmp", "temp", "misc", "util", "utils", "execute", "manager", "data", "stuff", "thing",
    "run_it", "perform", "action", "go", "foo", "bar", "baz",
}

_EXEMPT_CLASS_METHODS = {
    "__init__", "__repr__", "__str__", "__eq__", "__hash__", "__len__", "__iter__",
    "__enter__", "__exit__", "__call__", "main", "setup", "teardown", "setUp", "tearDown",
    "to_dict", "from_dict", "to_json", "from_json", "run", "start", "stop", "close",
    "save", "load", "render", "parse", "read", "write", "get", "set", "delete", "reset",
    "constructor",
}


def pack_handoff(
    doc: IRDocument,
    task: str,
    max_chars: int = 6000,
) -> str:
    """Pack a minimal self-contained ASCII handoff bundle for a subagent or post-/compact resume.

    Includes:
    - @proj header + @handoff task line
    - ALL !RULE and !BUG items (and relevant !DECISION / !NEXT)
    - Task-ranked LOD 1 files, matched symbols + 1-hop callers/callees, relevant T/route records
    - Strictly bounded to <= max_chars UTF-8 bytes (0 spill).
    """
    cap = max(600, min(int(max_chars or 6000), DEFAULT_MAX_CHARS))
    clean_task = ascii_sanitize(task or "resume task", allow_utf8_payload=True)
    keywords = [
        w.lower()
        for w in re.findall(r"[A-Za-z0-9_/:.-]{2,}", clean_task)
        if w.lower() not in _STOP_TASK_WORDS
    ]

    header = "@proj %s | stack:%s | profile:%s\n@handoff %s" % (
        doc.project_name,
        ",".join(doc.stack) or "generic",
        doc.profile or "core",
        clean_task[:140],
    )

    # 1. Immutable rules & active bugs always included first
    mem_must = [format_memory_line(m) for m in doc.memory if m.tag in ("RULE", "BUG")]
    mem_nice = [format_memory_line(m) for m in doc.memory if m.tag in ("NEXT", "DECISION")]

    # 2. Score symbols and files against task keywords + hotness
    sym_by_id: Dict[str, IRSymbol] = {}
    for f in doc.files:
        for s in f.symbols:
            sym_by_id[s.sym_id] = s

    sym_scores: Dict[str, int] = {}
    file_scores: Dict[str, int] = {}
    direct_hits = set()

    for f in doc.files:
        f_hay = (f.rel_path + " " + f.mod_key + " " + f.file_summary).lower()
        f_kw = sum(3 for kw in keywords if kw in f_hay)
        best_sym = 0
        for s in f.symbols:
            s_hay = " ".join([s.sym_id, s.local_key, s.name, s.summary, s.docstring, s.auto_hint]).lower()
            kw_hits = sum(5 for kw in keywords if kw in s_hay)
            if kw_hits > 0:
                direct_hits.add(s.sym_id)
            score = kw_hits * 2 + f_kw + min(s.hotness, 12)
            sym_scores[s.sym_id] = score
            if score > best_sym:
                best_sym = score
        file_scores[f.rel_path] = f_kw * 2 + best_sym + min(f.hotness, 10)

    # Boost 1-hop neighborhood around direct keyword hits
    neighbor_ids = set(direct_hits)
    for sid in direct_hits:
        sym = sym_by_id.get(sid)
        if sym:
            for nb in sym.callers[:4] + sym.callees[:4]:
                if nb in sym_by_id:
                    neighbor_ids.add(nb)
                    sym_scores[nb] = sym_scores.get(nb, 0) + 8
                    file_scores[sym_by_id[nb].rel_path] = file_scores.get(sym_by_id[nb].rel_path, 0) + 6

    ranked_files = sorted(doc.files, key=lambda f: (-file_scores.get(f.rel_path, 0), -f.hotness, f.rel_path))

    lines: List[str] = [header]
    used = len(header.encode("utf-8")) + 1

    # Add mandatory memory lines
    for ml in mem_must:
        need = len(ml.encode("utf-8")) + 1
        if used + need <= int(cap * 0.45):
            lines.append(ml)
            used += need
    for ml in mem_nice[:6]:
        need = len(ml.encode("utf-8")) + 1
        if used + need <= int(cap * 0.55):
            lines.append(ml)
            used += need

    # Add top relevant files + symbols + routes + tables within remaining budget
    shown_files = 0
    seen_tables = set()
    for f in ranked_files:
        fh = format_file_header(f)
        fneed = len(fh.encode("utf-8")) + 1
        if used + fneed > cap - 120:
            break
        lines.append(fh)
        used += fneed
        shown_files += 1

        # Prioritize direct hits & 1-hop neighbors inside file, then hot symbols
        f_syms = sorted(
            f.symbols,
            key=lambda s: (-(1 if s.sym_id in neighbor_ids else 0), -sym_scores.get(s.sym_id, 0), s.start_line),
        )
        max_per_file = 8 if any(s.sym_id in neighbor_ids for s in f.symbols) else 4
        for s in f_syms[:max_per_file]:
            sl = format_symbol_line(s)
            sneed = len(sl.encode("utf-8")) + 1
            if used + sneed <= cap - 100:
                lines.append(sl)
                used += sneed
            else:
                break
        for rt in f.routes[:4]:
            rl = format_route_line(rt)
            rneed = len(rl.encode("utf-8")) + 1
            if used + rneed <= cap - 100:
                lines.append(rl)
                used += rneed
        for tb in f.tables[:3]:
            if tb.name not in seen_tables:
                tl = format_table_line(tb)
                tneed = len(tl.encode("utf-8")) + 1
                if used + tneed <= cap - 80:
                    seen_tables.add(tb.name)
                    lines.append(tl)
                    used += tneed

    omitted = max(0, len(doc.files) - shown_files)
    if omitted > 0:
        lines.append("# +%d files omitted | use ir_read(op='slice', target='<mod>:<sym>') to inspect body" % omitted)

    return slice_utf8_bytes("\n".join(lines), cap)


def lint_symbol_names(
    doc: IRDocument,
    filter_paths: Optional[Sequence[str]] = None,
    max_chars: int = DEFAULT_MAX_CHARS,
) -> str:
    """Check queryability & <verb>_<entity> naming hygiene across the project."""
    norm_filters = [p.replace("\\", "/").strip("/") for p in (filter_paths or []) if p and str(p).strip()]
    generic_hits: List[str] = []
    hot_undoc: List[str] = []
    top_level_by_name: Dict[str, List[str]] = {}

    for f in doc.files:
        if norm_filters:
            rp = f.rel_path.replace("\\", "/")
            if not any(rp == flt or rp.startswith(flt + "/") or flt in rp for flt in norm_filters):
                continue
        for s in f.symbols:
            if s.kind != "fn":
                continue
            bare = s.name.lstrip("_")
            low = bare.lower()
            is_exempt = (s.cls_name is not None and (s.name in _EXEMPT_CLASS_METHODS or low in _EXEMPT_CLASS_METHODS))
            if not is_exempt and (low in _GENERIC_BARE_NAMES or len(low) <= 2):
                generic_hits.append("  generic %s (%s:%d) -> prefer <verb>_<entity>" % (s.sym_id, f.rel_path, s.start_line))
            if s.cls_name is None and not s.name.startswith("_") and low not in ("main",):
                top_level_by_name.setdefault(s.name, []).append(s.sym_id)
            if len(s.callers) >= 2 and s.summary_source not in ("cache", "doc") and not s.name.startswith("_"):
                hot_undoc.append(
                    "  undoc-hot %s (%s:%d) callers=%d -> add docstring or cache summary"
                    % (s.sym_id, f.rel_path, s.start_line, len(s.callers))
                )

    dup_hits: List[str] = []
    for name, sids in sorted(top_level_by_name.items()):
        if len(sids) >= 3:
            dup_hits.append("  dup-top '%s' in %d files: %s" % (name, len(sids), ", ".join(sids[:5])))

    total_issues = len(generic_hits) + len(dup_hits) + len(hot_undoc)
    out = [
        "# lint: %d findings (generic=%d, dup-top=%d, undoc-hot=%d)"
        % (total_issues, len(generic_hits), len(dup_hits), len(hot_undoc))
    ]
    if total_issues == 0:
        out.append("# OK: all symbols follow clean <verb>_<entity> queryable naming")
    else:
        out.extend(generic_hits[:25])
        out.extend(dup_hits[:15])
        out.extend(hot_undoc[:25])
    return slice_utf8_bytes("\n".join(out), max_chars)
