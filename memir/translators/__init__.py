"""Selective Plug-in TranslatorAdapter SDK with non-destructive @memir:begin..@memir:end region merging.

Safety guarantee:
- Re-compiling NEVER overwrites hand-written business logic outside @memir:begin..@memir:end markers.
- If a target file already exists without markers, compilation refuses to overwrite and records a conflict.
- All file writes validate workspace root boundaries and use atomic temp + os.replace.
"""
from __future__ import annotations

import abc
import os
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Union

from ..cache import atomic_write_text, ensure_within_root
from ..syntax import IRDocument, parse_ir


@dataclass
class PlannedFile:
    rel_path: str
    action: str          # "create" | "update_region" | "unchanged" | "conflict"
    content: str = ""
    reason: str = ""


@dataclass
class CompileResult:
    adapter: str
    dry_run: bool
    target_dir: str
    files: List[PlannedFile] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict:
        return {
            "adapter": self.adapter,
            "dry_run": self.dry_run,
            "target_dir": self.target_dir,
            "ok": not self.errors and not any(f.action == "conflict" for f in self.files),
            "files": [
                {"path": f.rel_path, "action": f.action, "bytes": len(f.content.encode("utf-8")), "reason": f.reason}
                for f in self.files
            ],
            "errors": list(self.errors),
        }


_SAFE_BLOCK_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}\Z")


def _validate_region_payload(block_id: str, body: str, comment_prefix: str) -> None:
    if not isinstance(block_id, str) or not _SAFE_BLOCK_ID_RE.match(block_id):
        raise ValueError("Invalid @memir block_id: %r" % (block_id,))
    marker_re = re.compile(r"^[ \t]*%s[ \t]*@memir:(?:begin|end)\b" % re.escape(comment_prefix), re.M)
    if marker_re.search(body or ""):
        raise ValueError("Blocked @memir marker injection inside generated region %r." % (block_id,))


def wrap_region(block_id: str, body: str, comment_prefix: str = "#") -> str:
    _validate_region_payload(block_id, body, comment_prefix)
    begin = "%s @memir:begin %s" % (comment_prefix, block_id)
    end = "%s @memir:end %s" % (comment_prefix, block_id)
    inner = body.rstrip("\n")
    return "%s\n%s\n%s" % (begin, inner, end)


def merge_marked_regions(
    existing_text: str,
    regions: Dict[str, str],
    comment_prefix: str = "#",
) -> Tuple[Optional[str], Optional[str]]:
    """Replace strictly the text inside @memir:begin <id> .. @memir:end <id> blocks.

    Returns (merged_text, None) on success, or (None, conflict_reason) if any block marker is missing.
    """
    updated = existing_text
    esc = re.escape(comment_prefix)
    for block_id, new_body in regions.items():
        _validate_region_payload(block_id, new_body, comment_prefix)
        pat = re.compile(
            r"(^[ \t]*%s[ \t]*@memir:begin[ \t]+%s[ \t]*\r?\n)(.*?)(^[ \t]*%s[ \t]*@memir:end[ \t]+%s[ \t]*$)"
            % (esc, re.escape(block_id), esc, re.escape(block_id)),
            re.M | re.S,
        )
        m = pat.search(updated)
        if not m:
            return None, "Missing @memir:begin/end %r markers in existing hand-written file; refusing overwrite." % block_id
        replacement = m.group(1) + new_body.rstrip("\n") + "\n" + m.group(3)
        updated = updated[:m.start()] + replacement + updated[m.end():]
    return updated, None


def plan_and_apply_file(
    workspace_root: str,
    target_dir: str,
    rel_path: str,
    initial_template: str,
    regions: Dict[str, str],
    comment_prefix: str = "#",
    dry_run: bool = True,
) -> PlannedFile:
    """Safely plan (and optionally write) a generated or marker-managed file inside target_dir & workspace_root."""
    if not isinstance(rel_path, str) or not rel_path.strip() or "\x00" in rel_path:
        raise ValueError("Blocked unsafe generated relative path: %r" % (rel_path,))
    if os.path.isabs(rel_path) or os.path.splitdrive(rel_path)[0]:
        raise ValueError("Blocked absolute or drive-prefixed generated path: %r" % (rel_path,))
    norm_rel = rel_path.replace("\\", "/").lstrip("/")
    if not norm_rel or (os.name == "nt" and ":" in norm_rel):
        raise ValueError("Blocked unsafe generated relative path: %r" % (rel_path,))
    for seg in norm_rel.lower().split("/"):
        cleaned_seg = seg.rstrip(". ") if os.name == "nt" else seg
        if cleaned_seg in ("..", ".git"):
            raise ValueError("Blocked unsafe generated relative path: %r" % (rel_path,))

    abs_target_dir = ensure_within_root(workspace_root, target_dir, block_git=True)
    full_path = ensure_within_root(abs_target_dir, norm_rel, block_git=True)
    ensure_within_root(workspace_root, full_path, block_git=True)

    if os.path.islink(full_path):
        raise ValueError("Refusing to target symlink path: %r" % (rel_path,))

    if not os.path.exists(full_path):
        if not dry_run:
            atomic_write_text(workspace_root, full_path, initial_template)
        return PlannedFile(rel_path=norm_rel, action="create", content=initial_template, reason="new generated file")

    try:
        with open(full_path, "r", encoding="utf-8") as fh:
            existing = fh.read()
    except (OSError, UnicodeDecodeError) as exc:
        return PlannedFile(rel_path=norm_rel, action="conflict", reason="read error: %s" % exc)

    merged, err = merge_marked_regions(existing, regions, comment_prefix=comment_prefix)
    if err is not None or merged is None:
        return PlannedFile(rel_path=norm_rel, action="conflict", reason=err or "marker mismatch")

    if merged == existing:
        return PlannedFile(rel_path=norm_rel, action="unchanged", content=merged, reason="already up to date")

    if not dry_run:
        atomic_write_text(workspace_root, full_path, merged)
    return PlannedFile(rel_path=norm_rel, action="update_region", content=merged, reason="updated @memir regions; user code preserved")


class TranslatorAdapter(abc.ABC):
    """Base interface for pluggable MemIR selective code/config translators."""

    name: str = ""
    description: str = ""

    @abc.abstractmethod
    def can_handle(self, ir_doc: IRDocument) -> bool:
        """Return True if this adapter can compile elements present in ir_doc."""

    @abc.abstractmethod
    def compile(
        self,
        ir_doc: IRDocument,
        target_dir: str,
        workspace_root: Optional[str] = None,
        dry_run: bool = True,
        options: Optional[Dict] = None,
    ) -> CompileResult:
        """Compile ir_doc into target_dir (preview-only when dry_run=True)."""


_ADAPTERS: Dict[str, TranslatorAdapter] = {}


def register_adapter(adapter: TranslatorAdapter) -> None:
    if not adapter.name:
        raise ValueError("TranslatorAdapter must define a non-empty name")
    _ADAPTERS[adapter.name] = adapter


def get_adapter(name: str) -> Optional[TranslatorAdapter]:
    return _ADAPTERS.get(name)


def list_adapters() -> List[Dict[str, str]]:
    return [{"name": a.name, "description": a.description} for a in _ADAPTERS.values()]


def compile_ir(
    ir_input: Union[str, IRDocument],
    target_dir: str,
    workspace_root: Optional[str] = None,
    adapter_name: Optional[str] = None,
    dry_run: bool = True,
    options: Optional[Dict] = None,
) -> CompileResult:
    """Parse MemIR text (or accept IRDocument), select an adapter, and compile safely."""
    doc = parse_ir(ir_input) if isinstance(ir_input, str) else ir_input
    ws = os.path.abspath(workspace_root or target_dir)
    # Validate target_dir inside workspace_root before compiling
    ensure_within_root(ws, target_dir)

    if adapter_name:
        adapter = get_adapter(adapter_name)
        if adapter is None:
            return CompileResult(
                adapter=adapter_name,
                dry_run=dry_run,
                target_dir=target_dir,
                errors=["Unknown adapter %r (available: %s)" % (adapter_name, ", ".join(sorted(_ADAPTERS)))],
            )
    else:
        adapter = next((a for a in _ADAPTERS.values() if a.can_handle(doc)), None)
        if adapter is None:
            return CompileResult(
                adapter="auto",
                dry_run=dry_run,
                target_dir=target_dir,
                errors=["No registered TranslatorAdapter can handle this MemIR document."],
            )

    return adapter.compile(doc, target_dir=target_dir, workspace_root=ws, dry_run=dry_run, options=options)


# Auto-register built-in adapters
from .data_api import DataApiTranslator  # noqa: E402
from .scene_ci import SceneCiTranslator  # noqa: E402

register_adapter(DataApiTranslator())
register_adapter(SceneCiTranslator())
