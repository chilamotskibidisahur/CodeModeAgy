"""Tier-2 hash-keyed summary cache (.memir/cache.json) and LOD 2 snapshot store (.memir/snapshot.json).

Strict Read/Write separation:
- load_cache() / apply_cache() / load_snapshot() are 100% READ-ONLY (0 disk writes, never create .memir/).
- update_cache() / save_snapshot() validate workspace boundaries and write atomically via temp + os.replace.
"""
from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timezone
from typing import Dict, List, Optional, Sequence, Tuple

from .syntax import DEFAULT_MAX_CHARS, IRDocument, IRFile, IRSymbol, slice_utf8_bytes, telegraphic

MEMIR_DIR_NAME = ".memir"
CACHE_FILE_NAME = "cache.json"
SNAPSHOT_FILE_NAME = "snapshot.json"


def ensure_within_root(root: str, target_path: str) -> str:
    """Resolve target_path and raise ValueError if it escapes root."""
    root_abs = os.path.abspath(root)
    full = os.path.abspath(target_path if os.path.isabs(target_path) else os.path.join(root_abs, target_path))
    try:
        common = os.path.commonpath([root_abs, full])
    except ValueError as exc:
        raise ValueError("Blocked path outside workspace root: %s" % target_path) from exc
    if common != root_abs:
        raise ValueError("Blocked path outside workspace root: %s" % target_path)
    return full


def atomic_write_text(root: str, rel_or_abs_path: str, content: str) -> str:
    """Atomically write UTF-8 LF text inside root using temp file + os.replace."""
    full = ensure_within_root(root, rel_or_abs_path)
    parent = os.path.dirname(full)
    os.makedirs(parent, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(prefix=".memir_tmp_", dir=parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(content)
        os.replace(tmp_path, full)
    except Exception:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise
    return full


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def cache_path(root: str) -> str:
    return os.path.join(os.path.abspath(root), MEMIR_DIR_NAME, CACHE_FILE_NAME)


def snapshot_path(root: str) -> str:
    return os.path.join(os.path.abspath(root), MEMIR_DIR_NAME, SNAPSHOT_FILE_NAME)


def load_cache(root: str) -> Dict:
    """Strictly read-only load of .memir/cache.json (returns empty structure if absent)."""
    p = cache_path(root)
    if not os.path.isfile(p):
        return {"version": 1, "files": {}}
    try:
        with open(p, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        if isinstance(data, dict) and isinstance(data.get("files"), dict):
            return data
    except (OSError, ValueError):
        pass
    return {"version": 1, "files": {}}


def apply_cache(doc: IRDocument, root: str) -> Dict[str, int]:
    """Merge cached Tier-2 summaries into doc in RAM (0 disk writes). Returns stats dict."""
    raw = load_cache(root)
    files_map = raw.get("files") or {}
    stats = {"fresh": 0, "stale": 0, "doc": 0, "auto": 0, "undoc": 0}

    for f in doc.files:
        fentry = files_map.get(f.rel_path) or {}
        if isinstance(fentry, dict) and fentry.get("file_summary"):
            f.file_summary = telegraphic(str(fentry["file_summary"]), max_words=12)
        sym_map = fentry.get("symbols") if isinstance(fentry, dict) else {}
        if not isinstance(sym_map, dict):
            sym_map = {}

        for s in f.symbols:
            cent = sym_map.get(s.local_key)
            if isinstance(cent, dict) and cent.get("summary"):
                if cent.get("body_sha1") == s.body_sha1:
                    s.summary = telegraphic(str(cent["summary"]), max_words=12)
                    s.summary_source = "cache"
                    stats["fresh"] += 1
                else:
                    s.summary = telegraphic(str(cent["summary"]), max_words=10)
                    s.summary_source = "stale"
                    stats["stale"] += 1
            elif s.docstring:
                s.summary = s.docstring
                s.summary_source = "doc"
                stats["doc"] += 1
            elif s.auto_hint:
                s.summary = s.auto_hint
                s.summary_source = "auto"
                stats["auto"] += 1
            else:
                s.summary = ""
                s.summary_source = ""
                stats["undoc"] += 1

    doc.cache_stats = stats
    return stats


def get_stale_symbols(
    doc: IRDocument,
    filter_paths: Optional[Sequence[str]] = None,
    max_chars: int = DEFAULT_MAX_CHARS,
) -> str:
    """List symbols needing Tier-2 summary enrichment (stale hash OR undocumented, excluding docstring-covered)."""
    norm_filters = [p.replace("\\", "/").strip("/") for p in (filter_paths or []) if p and str(p).strip()]
    rows: List[Tuple[int, str, IRSymbol, str]] = []
    for f in doc.files:
        if norm_filters:
            rp = f.rel_path.replace("\\", "/")
            if not any(rp == flt or rp.startswith(flt + "/") or flt in rp for flt in norm_filters):
                continue
        for s in f.symbols:
            if s.summary_source in ("cache", "doc"):
                continue
            reason = "stale" if s.summary_source == "stale" else "missing"
            rows.append((-s.hotness, f.rel_path, s, reason))

    rows.sort(key=lambda x: (x[0], x[1], x[2].start_line))
    if not rows:
        return "# stale: 0 symbols (all symbols have fresh cache or live docstring)"

    out = ["# stale: %d symbols (ranked by hotness; excludes docstring-covered)" % len(rows)]
    for _, rp, s, reason in rows:
        out.append(
            "  [%s] %s (%s:%d-%d) hot=%d"
            % (reason, s.sym_id, rp, s.start_line, s.end_line, s.hotness)
        )
    return slice_utf8_bytes("\n".join(out), max_chars)


def update_cache(
    root: str,
    doc: IRDocument,
    summaries: Optional[Dict[str, str]] = None,
    file_summaries: Optional[Dict[str, str]] = None,
    prune: bool = True,
    dry_run: bool = False,
) -> Dict:
    """Update .memir/cache.json using stable file-local symbol keys and current body_sha1.

    Accepts symbol keys as canonical '<mod>:<Class.func>' OR '<rel_path>::<Class.func>'.
    """
    existing = load_cache(root)
    files_data: Dict[str, Dict] = dict(existing.get("files") or {})

    # Build lookup tables from live doc
    by_sym_id: Dict[str, Tuple[IRFile, IRSymbol]] = {}
    by_rel_local: Dict[str, Tuple[IRFile, IRSymbol]] = {}
    live_files: Dict[str, IRFile] = {}

    for f in doc.files:
        live_files[f.rel_path] = f
        for s in f.symbols:
            by_sym_id[s.sym_id] = (f, s)
            by_rel_local["%s::%s" % (f.rel_path, s.local_key)] = (f, s)

    updated_syms = 0
    updated_files = 0
    unresolved: List[str] = []

    for key, raw_sum in (summaries or {}).items():
        clean_sum = telegraphic(str(raw_sum), max_words=12)
        if not clean_sum:
            continue
        hit = by_sym_id.get(key) or by_rel_local.get(key)
        if hit is None:
            unresolved.append(key)
            continue
        f, s = hit
        fentry = files_data.setdefault(f.rel_path, {"file_sha1": f.file_sha1, "symbols": {}})
        fentry["file_sha1"] = f.file_sha1
        fentry.setdefault("symbols", {})
        fentry["symbols"][s.local_key] = {
            "body_sha1": s.body_sha1,
            "summary": clean_sum,
            "source": "ai",
        }
        updated_syms += 1

    for rp, raw_fsum in (file_summaries or {}).items():
        norm_rp = rp.replace("\\", "/").lstrip("./")
        clean_fs = telegraphic(str(raw_fsum), max_words=12)
        if not clean_fs:
            continue
        f = live_files.get(norm_rp)
        if f is None:
            unresolved.append(rp)
            continue
        fentry = files_data.setdefault(f.rel_path, {"file_sha1": f.file_sha1, "symbols": {}})
        fentry["file_sha1"] = f.file_sha1
        fentry["file_summary"] = clean_fs
        fentry.setdefault("symbols", {})
        updated_files += 1

    pruned_files = 0
    pruned_syms = 0
    if prune:
        for rp in list(files_data.keys()):
            if rp not in live_files:
                del files_data[rp]
                pruned_files += 1
                continue
            live_locals = {s.local_key for s in live_files[rp].symbols}
            smap = files_data[rp].get("symbols") or {}
            for lk in list(smap.keys()):
                if lk not in live_locals:
                    del smap[lk]
                    pruned_syms += 1

    payload = {
        "version": 1,
        "updated_at": _utc_now(),
        "files": files_data,
    }
    if not dry_run:
        atomic_write_text(root, cache_path(root), json.dumps(payload, ensure_ascii=False, separators=(",", ":")))

    return {
        "dry_run": dry_run,
        "updated_symbols": updated_syms,
        "updated_files": updated_files,
        "pruned_files": pruned_files,
        "pruned_symbols": pruned_syms,
        "unresolved": unresolved,
        "path": os.path.join(MEMIR_DIR_NAME, CACHE_FILE_NAME),
    }


def load_snapshot(root: str) -> Optional[Dict]:
    p = snapshot_path(root)
    if not os.path.isfile(p):
        return None
    try:
        with open(p, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        if isinstance(data, dict) and isinstance(data.get("ir"), str):
            return data
    except (OSError, ValueError):
        pass
    return None


def save_snapshot(root: str, ir_text: str, label: Optional[str] = None, dry_run: bool = False) -> Dict:
    snap_id = label or _utc_now()
    payload = {"version": 1, "id": snap_id, "ir": ir_text}
    if not dry_run:
        atomic_write_text(root, snapshot_path(root), json.dumps(payload, ensure_ascii=False))
    return {"dry_run": dry_run, "id": snap_id, "bytes": len(ir_text.encode("utf-8")), "path": os.path.join(MEMIR_DIR_NAME, SNAPSHOT_FILE_NAME)}
