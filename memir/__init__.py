"""MemIR — Dual-Use Tokenizer-Native Project IR & Unified RepoMap Engine.

Zero external dependencies (Python 3.8+ stdlib).
"""
from __future__ import annotations

import os
from typing import Dict, Optional, Sequence, Tuple

from .cache import (
    apply_cache,
    atomic_write_text,
    ensure_within_root,
    get_stale_symbols,
    load_cache,
    load_snapshot,
    save_snapshot,
    update_cache,
)
from .callgraph import build_callgraph, read_slice_text, resolve_slice_target
from .extractor import clear_parse_cache, detect_stack_and_profile, discover_files, extract_file
from .handoff import lint_symbol_names, pack_handoff
from .memory import apply_memory_delta, load_memory, render_memory
from .syntax import (
    DEFAULT_MAX_CHARS,
    IRDocument,
    IRSymbol,
    compute_delta,
    parse_ir,
    render_ir,
    render_unicode_tree,
    slice_utf8_bytes,
)
from .translators import CompileResult, TranslatorAdapter, compile_ir, get_adapter, list_adapters, register_adapter

__version__ = "1.0.0"


def extract_project(root: str = ".") -> Tuple[IRDocument, Dict[str, IRSymbol]]:
    """Run Tier-1 static extraction (RAM cached) + callgraph + read-only Tier-2 cache & memory merge."""
    root_abs = os.path.abspath(root)
    rel_files, extra_docs = discover_files(root_abs)
    ir_files = []
    for rel in rel_files:
        parsed = extract_file(root_abs, rel)
        if parsed is not None:
            ir_files.append(parsed)

    by_id = build_callgraph(ir_files)
    stack, profile = detect_stack_and_profile(ir_files)
    doc = IRDocument(
        project_name=os.path.basename(root_abs) or "project",
        stack=stack,
        profile=profile,
        files=ir_files,
        memory=load_memory(root_abs),
        extra_docs_count=extra_docs,
    )
    apply_cache(doc, root_abs)
    return doc, by_id


def repo_map(
    root: str = ".",
    paths: Optional[Sequence[str]] = None,
    query: Optional[str] = None,
    lod: int = 0,
    files_only: bool = False,
    max_chars: int = DEFAULT_MAX_CHARS,
    export_md: Optional[str] = None,
) -> str:
    """Build and render Tokenizer-Native ASCII MemIR project map (read-only unless export_md is given)."""
    doc, _ = extract_project(root)
    effective_lod = 1 if (query or paths) and lod == 0 else lod
    text = render_ir(
        doc,
        lod=effective_lod,
        max_chars=max_chars,
        files_only=files_only,
        filter_paths=paths,
        query=query,
    )
    if export_md:
        md = "# MemIR Map: %s\n\n```text\n%s\n```\n" % (doc.project_name, text)
        atomic_write_text(root, export_md, md)
    return text


def slice_target(root: str, target: str, max_lines: int = 120, max_chars: int = DEFAULT_MAX_CHARS) -> str:
    """Read exact body by canonical symbol ID ('mod:Class.func') or 'file:start-end'."""
    _, by_id = extract_project(root)
    return slice_utf8_bytes(read_slice_text(root, target, by_id, max_lines=max_lines), max_chars)


def render_delta(root: str = ".", max_chars: int = DEFAULT_MAX_CHARS) -> str:
    """Render LOD 2 delta (~ + -) against .memir/snapshot.json (strictly read-only)."""
    snap = load_snapshot(root)
    cur = repo_map(root, lod=0, max_chars=DEFAULT_MAX_CHARS)
    if snap is None:
        return "# no baseline snapshot (.memir/snapshot.json); run ir_write(op='snapshot') first\n" + slice_utf8_bytes(
            cur, max(400, max_chars - 100)
        )
    return compute_delta(snap["ir"], cur, base_id=str(snap.get("id") or "prev"), max_chars=max_chars)


def update_map_summaries(
    summaries: Optional[Dict[str, str]] = None,
    file_summaries: Optional[Dict[str, str]] = None,
    root: str = ".",
    prune: bool = True,
    dry_run: bool = False,
) -> Dict:
    """Persist Tier-2 symbol/file summaries into .memir/cache.json keyed by live body_sha1."""
    doc, _ = extract_project(root)
    return update_cache(root, doc, summaries=summaries, file_summaries=file_summaries, prune=prune, dry_run=dry_run)


def build_handoff(root: str = ".", task: str = "", max_chars: int = 6000) -> str:
    doc, _ = extract_project(root)
    return pack_handoff(doc, task=task, max_chars=max_chars)


def check_stale(root: str = ".", paths: Optional[Sequence[str]] = None, max_chars: int = DEFAULT_MAX_CHARS) -> str:
    doc, _ = extract_project(root)
    return get_stale_symbols(doc, filter_paths=paths, max_chars=max_chars)


def check_lint(root: str = ".", paths: Optional[Sequence[str]] = None, max_chars: int = DEFAULT_MAX_CHARS) -> str:
    doc, _ = extract_project(root)
    return lint_symbol_names(doc, filter_paths=paths, max_chars=max_chars)
