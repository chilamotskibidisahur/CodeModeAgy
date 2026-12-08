"""Adapter 1: Data & API Scaffold Pack (T & route -> SQL + Python stdlib or Node ESM + tests).

Preserves all hand-written business logic outside @memir:begin..@memir:end markers.
"""
from __future__ import annotations

import json
import os
import re
from typing import Dict, List, Optional

from ..syntax import IRDocument, IRRoute, IRTable
from . import CompileResult, TranslatorAdapter, plan_and_apply_file, wrap_region

_SQL_TYPE_MAP = {
    "str": "TEXT", "string": "TEXT", "text": "TEXT", "uuid": "TEXT",
    "int": "INTEGER", "integer": "INTEGER", "bigint": "INTEGER", "number": "INTEGER",
    "float": "REAL", "double": "REAL", "decimal": "REAL",
    "bool": "INTEGER", "boolean": "INTEGER",
    "date": "TEXT", "datetime": "TEXT", "timestamp": "TEXT", "json": "TEXT",
}

_PY_TYPE_MAP = {
    "str": "str", "string": "str", "text": "str", "uuid": "str", "date": "str", "datetime": "str",
    "int": "int", "integer": "int", "bigint": "int",
    "float": "float", "double": "float", "decimal": "float", "number": "float",
    "bool": "bool", "boolean": "bool", "json": "dict",
}

_TS_TYPE_MAP = {
    "str": "string", "string": "string", "text": "string", "uuid": "string", "date": "string", "datetime": "string",
    "int": "number", "integer": "number", "bigint": "number", "float": "number", "double": "number", "number": "number",
    "bool": "boolean", "boolean": "boolean", "json": "Record<string, unknown>",
}


_ALLOWED_HTTP_METHODS = {"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"}

_RESERVED_IDENTS = {
    "class", "def", "return", "import", "from", "global", "nonlocal", "lambda", "pass", "break",
    "continue", "raise", "try", "except", "finally", "with", "as", "assert", "del", "yield",
    "async", "await", "if", "elif", "else", "for", "while", "in", "is", "not", "and", "or",
    "none", "true", "false", "null", "function", "var", "let", "const", "export", "default",
    "new", "this", "super", "extends", "implements", "interface", "enum", "switch", "case",
    "catch", "throw", "void", "typeof", "do", "instanceof", "select", "table", "drop", "insert",
    "update", "delete", "where", "order", "group", "create", "alter", "index", "values", "join",
    "when", "then", "end", "exec", "eval",
}


def _safe_ident(raw: str, fallback: str = "field") -> str:
    clean = re.sub(r"[^A-Za-z0-9_]+", "_", str(raw or "")).strip("_")
    if not clean:
        clean = fallback
    if clean[0].isdigit():
        clean = "_" + clean
    if clean.lower() in _RESERVED_IDENTS:
        clean = clean + "_"
    return clean[:64]


def _safe_class_name(raw: str, fallback: str = "Record") -> str:
    clean = re.sub(r"[^A-Za-z0-9_]+", "_", str(raw or "")).strip("_")
    if not clean:
        clean = fallback
    if clean[0].isdigit():
        clean = "M_" + clean
    if clean.lower() in _RESERVED_IDENTS:
        clean = clean + "Model"
    return clean[:64]


def _safe_http_method(raw: str) -> str:
    m = str(raw or "GET").strip().upper()
    return m if m in _ALLOWED_HTTP_METHODS else "GET"


def _safe_route_path(raw: str) -> str:
    s = re.sub(r"[\r\n\x00]+", "", str(raw or "/")).strip()
    if not s:
        return "/"
    if not s.startswith("/"):
        s = "/" + s
    return s[:256]


def _snake(name: str) -> str:
    s = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", name)
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s)
    return _safe_ident(re.sub(r"[^a-zA-Z0-9]+", "_", s).strip("_").lower(), fallback="item")


def _handler_name(rt: IRRoute) -> str:
    if rt.handler:
        h = rt.handler.rsplit(":", 1)[-1].rsplit(".", 1)[-1]
        clean = re.sub(r"[^A-Za-z0-9_]", "_", h).strip("_")
        if clean:
            return _safe_ident(clean, fallback="route_handler")
    segs = [re.sub(r"[^A-Za-z0-9]", "", s) for s in _safe_route_path(rt.path).strip("/").split("/") if s and not s.startswith(("{", ":"))]
    suffix = "_".join(segs[:3]) or "root"
    return _safe_ident("%s_%s" % (_safe_http_method(rt.method).lower(), suffix.lower()), fallback="route_handler")


def _render_sql_body(tables: List[IRTable]) -> str:
    stmts: List[str] = []
    for tbl in tables:
        col_lines: List[str] = []
        for f in tbl.fields:
            base_t = f.type_name.split("[")[0].split("|")[0].lower()
            sql_t = _SQL_TYPE_MAP.get(base_t, "TEXT")
            cons = []
            cset = {c.lower() for c in f.constraints}
            if "pk" in cset:
                cons.append("PRIMARY KEY")
            if "nn" in cset or "notnull" in cset or "req" in cset:
                cons.append("NOT NULL")
            if "uniq" in cset or "unique" in cset:
                cons.append("UNIQUE")
            col_lines.append("  %s %s%s" % (_safe_ident(f.name, "col"), sql_t, (" " + " ".join(cons)) if cons else ""))
        if not col_lines:
            col_lines.append("  id TEXT PRIMARY KEY")
        stmts.append("CREATE TABLE IF NOT EXISTS %s (\n%s\n);" % (_snake(tbl.name), ",\n".join(col_lines)))
    return "\n\n".join(stmts) if stmts else "-- no tables declared"


def _render_py_models_body(tables: List[IRTable]) -> str:
    blocks: List[str] = []
    for tbl in tables:
        lines = ["@dataclass", "class %s:" % _safe_class_name(tbl.name)]
        if not tbl.fields:
            lines.append("    id: str = ''")
        for f in tbl.fields:
            base_t = f.type_name.split("|")[0].lower()
            py_t = _PY_TYPE_MAP.get(base_t, "str")
            default = "0" if py_t == "int" else ("0.0" if py_t == "float" else ("False" if py_t == "bool" else ("field(default_factory=dict)" if py_t == "dict" else "''")))
            lines.append("    %s: %s = %s" % (_safe_ident(f.name, "field"), py_t, default))
        lines.append("")
        lines.append("    def to_dict(self) -> Dict[str, Any]:")
        lines.append("        return asdict(self)")
        blocks.append("\n".join(lines))
    return "\n\n\n".join(blocks) if blocks else "# no models declared"


def _render_py_routes_body(routes: List[IRRoute]) -> str:
    lines = ["ROUTES: List[Tuple[str, str, str]] = ["]
    for rt in routes:
        lines.append("    (%r, %r, %r)," % (_safe_http_method(rt.method), _safe_route_path(rt.path), _handler_name(rt)))
    lines.append("]")
    return "\n".join(lines)


def _render_ts_types_body(tables: List[IRTable]) -> str:
    blocks: List[str] = []
    for tbl in tables:
        lines = ["export interface %s {" % _safe_class_name(tbl.name)]
        for f in tbl.fields:
            base_t = f.type_name.split("|")[0].lower()
            ts_t = _TS_TYPE_MAP.get(base_t, "string")
            lines.append("  %s: %s;" % (_safe_ident(f.name, "field"), ts_t))
        lines.append("}")
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks) if blocks else "// no tables declared"


def _render_js_routes_body(routes: List[IRRoute]) -> str:
    lines = ["export const ROUTES = ["]
    for rt in routes:
        lines.append(
            "  { method: %s, path: %s, handler: %s },"
            % (
                json.dumps(_safe_http_method(rt.method)),
                json.dumps(_safe_route_path(rt.path)),
                json.dumps(_handler_name(rt)),
            )
        )
    lines.append("];")
    return "\n".join(lines)


class DataApiTranslator(TranslatorAdapter):
    name = "data_api"
    description = "Compile MemIR T (tables/models) & route lines into SQL + Python stdlib or Node ESM router + test stubs."

    def can_handle(self, ir_doc: IRDocument) -> bool:
        return bool(ir_doc.tables or ir_doc.routes)

    def compile(
        self,
        ir_doc: IRDocument,
        target_dir: str,
        workspace_root: Optional[str] = None,
        dry_run: bool = True,
        options: Optional[Dict] = None,
    ) -> CompileResult:
        opts = options or {}
        ws = os.path.abspath(workspace_root or target_dir)
        lang = str(opts.get("lang") or "").lower()
        if not lang:
            stack_l = {s.lower() for s in ir_doc.stack}
            lang = "node" if stack_l.intersection({"js", "ts", "node", "mjs"}) and "python" not in stack_l else "python"

        res = CompileResult(adapter=self.name, dry_run=dry_run, target_dir=target_dir)

        # 1. SQL schema (always generated if tables present)
        if ir_doc.tables:
            sql_body = _render_sql_body(ir_doc.tables)
            sql_tpl = (
                "-- Generated by MemIR data_api adapter. Edit custom migrations below the marker.\n"
                + wrap_region("schema", sql_body, comment_prefix="--")
                + "\n\n-- Custom user indexes or migrations go below (preserved across recompiles):\n"
            )
            res.files.append(
                plan_and_apply_file(ws, target_dir, "schema_generated.sql", sql_tpl, {"schema": sql_body}, comment_prefix="--", dry_run=dry_run)
            )

        if lang in ("node", "js", "ts"):
            # TypeScript interfaces + Node ESM router + test stub
            if ir_doc.tables:
                ts_body = _render_ts_types_body(ir_doc.tables)
                ts_tpl = (
                    "// Generated by MemIR data_api adapter.\n"
                    + wrap_region("types", ts_body, comment_prefix="//")
                    + "\n\n// Custom user type extensions (preserved across recompiles):\n"
                )
                res.files.append(
                    plan_and_apply_file(ws, target_dir, "types_generated.d.ts", ts_tpl, {"types": ts_body}, comment_prefix="//", dry_run=dry_run)
                )

            js_routes = _render_js_routes_body(ir_doc.routes)
            js_router_tpl = (
                "// Generated router scaffold by MemIR data_api adapter.\n"
                + wrap_region("routes", js_routes, comment_prefix="//")
                + "\n\n"
                + "export function dispatchRoute(method, path, handlers, payload = {}) {\n"
                + "  const m = String(method || '').toUpperCase();\n"
                + "  const hit = ROUTES.find((r) => r.method === m && r.path === path);\n"
                + "  if (!hit) return { status: 404, body: { error: 'not_found' } };\n"
                + "  const fn = handlers && Object.prototype.hasOwnProperty.call(handlers, hit.handler) ? handlers[hit.handler] : undefined;\n"
                + "  if (typeof fn !== 'function') return { status: 501, body: { error: 'unimplemented', handler: hit.handler } };\n"
                + "  return fn(payload);\n"
                + "}\n\n"
                + "// Hand-written custom helpers below (preserved across recompiles):\n"
            )
            res.files.append(
                plan_and_apply_file(ws, target_dir, "router_generated.mjs", js_router_tpl, {"routes": js_routes}, comment_prefix="//", dry_run=dry_run)
            )

            test_body = (
                'test("MemIR generated routes register cleanly", () => {\n'
                "  assert.ok(Array.isArray(ROUTES));\n"
                "  assert.equal(ROUTES.length, %d);\n"
                "});" % len(ir_doc.routes)
            )
            test_tpl = (
                'import assert from "node:assert/strict";\n'
                'import test from "node:test";\n'
                'import { ROUTES, dispatchRoute } from "./router_generated.mjs";\n\n'
                + wrap_region("tests", test_body, comment_prefix="//")
                + "\n\n// Hand-written business tests below (preserved across recompiles):\n"
            )
            res.files.append(
                plan_and_apply_file(ws, target_dir, "scaffold.test.mjs", test_tpl, {"tests": test_body}, comment_prefix="//", dry_run=dry_run)
            )
        else:
            # Python dataclasses + stdlib router + unittest stub
            if ir_doc.tables:
                py_models = _render_py_models_body(ir_doc.tables)
                py_models_tpl = (
                    '"""Generated data models by MemIR data_api adapter."""\n'
                    "from __future__ import annotations\n"
                    "from dataclasses import asdict, dataclass, field\n"
                    "from typing import Any, Dict\n\n"
                    + wrap_region("models", py_models, comment_prefix="#")
                    + "\n\n# Hand-written model helpers below (preserved across recompiles):\n"
                )
                res.files.append(
                    plan_and_apply_file(ws, target_dir, "models_generated.py", py_models_tpl, {"models": py_models}, comment_prefix="#", dry_run=dry_run)
                )

            py_routes = _render_py_routes_body(ir_doc.routes)
            py_router_tpl = (
                '"""Generated router scaffold by MemIR data_api adapter."""\n'
                "from __future__ import annotations\n"
                "from typing import Any, Callable, Dict, List, Tuple\n\n"
                + wrap_region("routes", py_routes, comment_prefix="#")
                + "\n\n"
                + "def dispatch_route(method: str, path: str, handlers: Dict[str, Callable[..., Any]], payload: Any = None) -> Tuple[int, Any]:\n"
                + "    m = str(method or '').upper()\n"
                + "    for rm, rp, hname in ROUTES:\n"
                + "        if rm == m and rp == path:\n"
                + "            fn = handlers.get(hname)\n"
                + "            if fn is None:\n"
                + "                return 501, {'error': 'unimplemented', 'handler': hname}\n"
                + "            return 200, fn(payload)\n"
                + "    return 404, {'error': 'not_found'}\n\n"
                + "# Hand-written route middleware/helpers below (preserved across recompiles):\n"
            )
            res.files.append(
                plan_and_apply_file(ws, target_dir, "router_generated.py", py_router_tpl, {"routes": py_routes}, comment_prefix="#", dry_run=dry_run)
            )

            py_test_body = (
                "    def test_generated_route_count(self):\n"
                "        self.assertEqual(len(ROUTES), %d)" % len(ir_doc.routes)
            )
            py_test_tpl = (
                "import unittest\n"
                "from router_generated import ROUTES, dispatch_route\n\n"
                "class TestGeneratedScaffold(unittest.TestCase):\n"
                + wrap_region("tests", py_test_body, comment_prefix="#")
                + "\n\n    # Hand-written tests below (preserved across recompiles):\n"
                + '\nif __name__ == "__main__":\n    unittest.main()\n'
            )
            res.files.append(
                plan_and_apply_file(ws, target_dir, "test_scaffold.py", py_test_tpl, {"tests": py_test_body}, comment_prefix="#", dry_run=dry_run)
            )

        return res
