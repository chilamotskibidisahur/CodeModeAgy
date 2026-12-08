"""Persistent session memory codec (.memir/memory.ir) with atomic delta (~ + -) patching.

Pure ASCII format:
  !RULE R1 <immutable constraint>
  !DECISION D1 <decision and rationale>
  !DONE X1 <completed milestone>
  !BUG B1 <target_symbol> | <issue>
  !NEXT N1 <pending step>
"""
from __future__ import annotations

import os
import re
from typing import Dict, List, Tuple

from .cache import MEMIR_DIR_NAME, atomic_write_text, ensure_within_root
from .syntax import IRMemoryItem, ascii_sanitize, format_memory_line

MEMORY_FILE_NAME = "memory.ir"
VALID_TAGS = ("RULE", "DECISION", "DONE", "BUG", "NEXT")
TAG_PREFIX = {"RULE": "R", "DECISION": "D", "DONE": "X", "BUG": "B", "NEXT": "N"}

_MEM_LINE_RE = re.compile(r"^!(RULE|DECISION|DONE|BUG|NEXT)\s+([A-Za-z0-9_-]+)\s+(.*)$")
_MEM_NO_ID_RE = re.compile(r"^!(RULE|DECISION|DONE|BUG|NEXT)\s+(.*)$")


def memory_path(root: str) -> str:
    return os.path.join(os.path.abspath(root), MEMIR_DIR_NAME, MEMORY_FILE_NAME)


def load_memory(root: str) -> List[IRMemoryItem]:
    """Strictly read-only load of .memir/memory.ir (symlink-safe)."""
    p = memory_path(root)
    try:
        ensure_within_root(root, p, block_git=True)
    except ValueError:
        return []
    if not os.path.isfile(p):
        return []
    try:
        with open(p, "r", encoding="utf-8") as fh:
            text = fh.read()
    except OSError:
        return []
    return parse_memory_text(text)


def parse_memory_text(text: str) -> List[IRMemoryItem]:
    items: List[IRMemoryItem] = []
    auto_seq: Dict[str, int] = {}
    for raw in (text or "").splitlines():
        ln = raw.strip()
        if not ln or ln.startswith("#"):
            continue
        m = _MEM_LINE_RE.match(ln)
        if m and re.match(r"^[A-Z]+\d+$", m.group(2)):
            items.append(IRMemoryItem(tag=m.group(1), item_id=m.group(2), body=m.group(3).strip()))
            continue
        m2 = _MEM_NO_ID_RE.match(ln)
        if m2:
            tag = m2.group(1)
            auto_seq[tag] = auto_seq.get(tag, 0) + 1
            iid = "%s%d" % (TAG_PREFIX[tag], auto_seq[tag])
            items.append(IRMemoryItem(tag=tag, item_id=iid, body=m2.group(2).strip()))
    return items


def render_memory(items: List[IRMemoryItem]) -> str:
    if not items:
        return "# memory.ir empty"
    order = {t: i for i, t in enumerate(VALID_TAGS)}
    ordered = sorted(items, key=lambda x: (order.get(x.tag, 99), x.item_id))
    return "\n".join(format_memory_line(it) for it in ordered) + "\n"


def _next_id(items: List[IRMemoryItem], tag: str) -> str:
    pre = TAG_PREFIX.get(tag, "M")
    used = set()
    for it in items:
        if it.item_id.startswith(pre) and it.item_id[len(pre):].isdigit():
            used.add(int(it.item_id[len(pre):]))
    n = 1
    while n in used:
        n += 1
    return "%s%d" % (pre, n)


def apply_memory_delta(root: str, delta_text: str, dry_run: bool = False) -> Dict:
    """Apply ASCII MemIR memory mutations (+, ~, -, or bare !TAG lines) atomically.

    Supported lines:
      + !RULE R1 Never overwrite user code
      + !BUG auth:login | token expiry off by 1s   (auto-assigns B1)
      ~ B1 auth:login | fixed with UTC comparison
      - N1
      !NEXT Add benchmark suite                     (treated as +)
    """
    items = load_memory(root)
    by_id: Dict[str, IRMemoryItem] = {it.item_id: it for it in items}
    added, updated, removed = 0, 0, 0
    errors: List[str] = []

    for raw in (delta_text or "").splitlines():
        ln = raw.strip()
        if not ln or ln.startswith("#"):
            continue
        if ln.startswith("!"):
            ln = "+ " + ln

        op = ln[0]
        rest = ln[1:].strip()
        if op == "+":
            m = _MEM_LINE_RE.match(rest)
            if m and re.match(r"^[A-Z]+\d+$", m.group(2)):
                tag, iid, body = m.group(1), m.group(2), ascii_sanitize(m.group(3), allow_utf8_payload=True)
            else:
                m2 = _MEM_NO_ID_RE.match(rest)
                if not m2:
                    errors.append("Invalid + line: %s" % ln)
                    continue
                tag = m2.group(1)
                iid = _next_id(items, tag)
                body = ascii_sanitize(m2.group(2), allow_utf8_payload=True)
            if iid in by_id:
                by_id[iid].tag = tag
                by_id[iid].body = body
                updated += 1
            else:
                item = IRMemoryItem(tag=tag, item_id=iid, body=body)
                items.append(item)
                by_id[iid] = item
                added += 1
        elif op == "~":
            toks = rest.split(None, 1)
            if len(toks) < 2:
                errors.append("Invalid ~ line (expected '~ <ID> <new text>'): %s" % ln)
                continue
            iid, new_body = toks[0], ascii_sanitize(toks[1], allow_utf8_payload=True)
            if iid.startswith("!") and len(toks[1].split(None, 1)) == 2:
                # Allow "~ !BUG B1 new text"
                tag_cand = iid[1:].upper()
                sub = toks[1].split(None, 1)
                iid, new_body = sub[0], ascii_sanitize(sub[1], allow_utf8_payload=True)
                if iid in by_id and tag_cand in VALID_TAGS:
                    by_id[iid].tag = tag_cand
            if iid not in by_id:
                errors.append("Memory ID not found for ~: %s" % iid)
                continue
            by_id[iid].body = new_body
            updated += 1
        elif op == "-":
            iid = rest.split()[0] if rest else ""
            if iid.startswith("!") and len(rest.split()) >= 2:
                iid = rest.split()[1]
            if iid not in by_id:
                errors.append("Memory ID not found for -: %s" % iid)
                continue
            items = [it for it in items if it.item_id != iid]
            del by_id[iid]
            removed += 1
        else:
            errors.append("Unknown delta operator %r in: %s" % (op, ln))

    rendered = render_memory(items)
    if not dry_run and not errors:
        atomic_write_text(root, memory_path(root), rendered)

    return {
        "dry_run": dry_run,
        "added": added,
        "updated": updated,
        "removed": removed,
        "total": len(items),
        "errors": errors,
        "content": rendered.rstrip("\n"),
        "path": os.path.join(MEMIR_DIR_NAME, MEMORY_FILE_NAME),
    }
