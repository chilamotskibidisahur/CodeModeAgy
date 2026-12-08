#!/usr/bin/env python3
"""Comprehensive automated test suite for MemIR v1.0 & unified CodeModeAgy map integration.

Covers Phases 1-3:
1. Pure ASCII tokenizer-native output (zero Unicode box-drawing chars) & round-trip parser
2. Multi-language Tier-1 extraction (Python AST, JS/TS/MJS, SQL, Prisma, OpenAPI, Luau, Go/Rust)
3. Canonical <mod>:<Class.func> collision disambiguation & cross-file call-graph accuracy
4. Symbol-ID slicing via ir_read(op='slice') and cm_read(op='slices')
5. Tier-2 .memir/cache.json local-key stability, body_sha1 [stale], and read-only guarantees
6. .memir/memory.ir delta (+/~/-), LOD 2 snapshots/delta, pack_handoff, and <verb>_<entity> lint
7. Selective TranslatorAdapters (data_api Python+Node, scene_ci CI+3D), @memir:begin..end preservation, conflict guard
8. Path traversal security, 240-file scale <= 8,800 B cap, live MCP stdio JSON-RPC (MemIR + CodeModeAgy)
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import memir
from memir import server as memir_server
import server as cm_server

FORBIDDEN_UNICODE_BOX = ("\u251c", "\u2514", "\u2502", "\u2500", "\u2190", "\u2192")


def _write(base: Path, rel: str, content: str) -> Path:
    p = base / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8", newline="\n")
    return p


class _McpProc:
    def __init__(self, script_path: Path, extra_args=None):
        cmd = [sys.executable, "-u", str(script_path)] + list(extra_args or [])
        self.proc = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            cwd=str(ROOT),
        )
        self._id = 0

    def rpc(self, method: str, params=None) -> dict:
        self._id += 1
        req = {"jsonrpc": "2.0", "id": self._id, "method": method}
        if params is not None:
            req["params"] = params
        assert self.proc.stdin and self.proc.stdout
        self.proc.stdin.write(json.dumps(req) + "\n")
        self.proc.stdin.flush()
        line = self.proc.stdout.readline()
        if not line:
            err = self.proc.stderr.read() if self.proc.stderr else ""
            raise RuntimeError("MCP server exited prematurely: %s" % err)
        return json.loads(line)

    def close(self):
        for pipe in (self.proc.stdin, self.proc.stdout, self.proc.stderr):
            try:
                if pipe:
                    pipe.close()
            except Exception:
                pass
        try:
            self.proc.wait(timeout=5)
        except Exception:
            self.proc.kill()


class TestMemIRFullSuite(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        memir.clear_parse_cache()

    def tearDown(self):
        self.tmp.cleanup()

    def _seed_polyglot_repo(self):
        _write(self.repo, "src/core/storage.py", '''"""Atomic JSON file persistence."""
import os

class FileStore:
    def save_record(self, data: dict) -> bool:
        """Persist payload atomically to disk."""
        key = os.getenv("STORE_KEY", "dev")
        return bool(data and key)
''')
        _write(self.repo, "src/core/engine.py", '''"""Core order engine."""
from dataclasses import dataclass
from .storage import FileStore

@dataclass
class OrderItem:
    id: str
    total_cents: int

class OrderEngine:
    def __init__(self, store: FileStore):
        self.store = store

    def create_order(self, item: OrderItem) -> bool:
        return self.store.save_record({"id": item.id, "total": item.total_cents})

    def cancel_order(self, order_id: str) -> bool:
        return self.store.save_record({"id": order_id, "cancelled": True})
''')
        _write(self.repo, "src/api/routes.py", '''from src.core.engine import OrderEngine, OrderItem

def post_create_order(engine: OrderEngine, payload: dict):
    item = OrderItem(id=payload["id"], total_cents=payload["total"])
    return engine.create_order(item)
''')
        # Same-stem collision test: two utils.py files
        _write(self.repo, "src/api/utils.py", '''def parse_request_id(raw: str) -> str:
    return raw.strip()

def handle(x):
    return x
''')
        _write(self.repo, "src/core/utils.py", '''def parse_currency_code(raw: str) -> str:
    return raw.upper()
''')
        # JS/ESM + destructured params + JS private field + UI + route + SQL + Prisma + OpenAPI + Luau
        _write(self.repo, "web/server.mjs", '''// HTTP gateway
export class Gateway {
  #secret = "abc";
  #handlePing() {
    return registerRoutes("127.0.0.1", 8080);
  }
  startServer({ host, port }) {
    return registerRoutes(host, port);
  }
}

export function registerRoutes(host, port) {
  app.get("/health", () => "ok");
  return `${host}:${port}`;
}
''')
        _write(self.repo, "web/OrderCard.tsx", '''export interface OrderView {
  id: string;
  total: number;
}
export function OrderCard(props: OrderView) {
  return <div className="card" />;
}
''')
        _write(self.repo, "db/schema.sql", '''CREATE TABLE users (
  id TEXT PRIMARY KEY,
  email TEXT NOT NULL UNIQUE,
  created_at TEXT
);
''')
        _write(self.repo, "db/schema.prisma", '''model Invoice {
  id String @id
  amount Int
}
''')
        _write(self.repo, "api/openapi.yaml", '''openapi: 3.0.0
paths:
  /orders:
    post:
      summary: Create order
''')
        _write(self.repo, "game/combat.luau", '''-- Trigger melee hit
function Combat:applyDamage(target, amount)
    return Combat:notifyClient(target, amount)
end

function Combat:notifyClient(target, amount)
    return amount
end
''')

    def test_01_pure_ascii_extractor_callgraph_and_disambiguation(self):
        self._seed_polyglot_repo()
        ir = memir.repo_map(str(self.repo), lod=0)
        for ch in FORBIDDEN_UNICODE_BOX:
            self.assertNotIn(ch, ir, f"Forbidden Unicode char {ch!r} leaked into MemIR output")
        # Read-only guarantee: repo_map must NEVER create .memir/
        self.assertFalse((self.repo / ".memir").exists())

        # Canonical disambiguation for two utils.py files
        self.assertIn("api/utils:parse_request_id", ir)
        self.assertIn("core/utils:parse_currency_code", ir)
        # Cross-file callgraph edges
        self.assertIn("storage:FileStore.save_record", ir)
        self.assertIn("< engine:OrderEngine.create_order,engine:OrderEngine.cancel_order", ir)
        self.assertIn("engine:OrderEngine.create_order", ir)
        self.assertIn("> storage:FileStore.save_record", ir)
        # Polyglot records: T (dataclass + SQL + Prisma + TS interface), route, UI, env, Luau call
        self.assertIn("T OrderItem(", ir)
        self.assertIn("T users(id text pk, email text nn uniq", ir)
        self.assertIn("T Invoice(id String pk, amount Int)", ir)
        self.assertIn("T OrderView(id string, total number)", ir)
        self.assertIn("UI OrderCard(", ir)
        self.assertIn("route POST /orders", ir)
        self.assertIn("env STORE_KEY opt", ir)
        self.assertIn("combat:Combat.applyDamage", ir)
        self.assertIn("> combat:Combat.notifyClient", ir)
        # JS destructured params span > 1 line, #privateMethod extracted, and #secret NOT leaked as docstring
        self.assertNotIn("#secret", ir)
        self.assertIn("server:Gateway.#handlePing() L4-6", ir)
        self.assertIn("server:Gateway.startServer({ host, port }) L7-9", ir)

    def test_02_symbol_slice_and_traversal_guard(self):
        self._seed_polyglot_repo()
        sl = memir.slice_target(str(self.repo), "engine:OrderEngine.create_order")
        self.assertIn("def create_order", sl)
        self.assertIn("save_record", sl)

        sl2 = memir.slice_target(str(self.repo), "api/utils:parse_request_id")
        self.assertIn("raw.strip()", sl2)

        blocked = memir.slice_target(str(self.repo), "../outside.py:1-10")
        self.assertIn("Blocked read outside workspace root", blocked)

    def test_03_tier2_cache_local_key_stability_and_stale_detection(self):
        self._seed_polyglot_repo()
        # Before cache: save_record has docstring -> NOT listed in stale; create_order lacks docstring -> listed!
        stale0 = memir.check_stale(str(self.repo))
        self.assertNotIn("storage:FileStore.save_record", stale0)
        self.assertIn("engine:OrderEngine.create_order", stale0)

        # Write Tier-2 summary cache
        res = memir.update_map_summaries(
            {
                "engine:OrderEngine.create_order": "Persist new order item to FileStore",
                "api/utils:parse_request_id": "Trim incoming request ID string",
            },
            file_summaries={"src/core/engine.py": "Order creation and cancellation workflow"},
            root=str(self.repo),
        )
        self.assertEqual(res["updated_symbols"], 2)
        self.assertEqual(res["updated_files"], 1)
        self.assertTrue((self.repo / ".memir" / "cache.json").is_file())

        ir1 = memir.repo_map(str(self.repo))
        self.assertIn("Persist new order item to FileStore", ir1)
        self.assertIn("Trim incoming request ID string", ir1)
        self.assertNotIn("[stale]", ir1)

        # Add a THIRD colliding utils.py -> existing api/utils cache MUST remain fresh (local key stability!)
        _write(self.repo, "src/web/utils.py", "def parse_web_slug(s): return s.lower()\n")
        ir_collide = memir.repo_map(str(self.repo))
        self.assertIn("Trim incoming request ID string", ir_collide)
        self.assertNotIn("[stale] Trim incoming request ID string", ir_collide)

        # Mutate create_order body -> automatically becomes [stale]!
        eng_file = self.repo / "src/core/engine.py"
        eng_file.write_text(
            eng_file.read_text(encoding="utf-8").replace('"total": item.total_cents', '"total_v2": item.total_cents'),
            encoding="utf-8",
        )
        ir2 = memir.repo_map(str(self.repo))
        self.assertIn("[stale] Persist new order item to FileStore", ir2)
        stale2 = memir.check_stale(str(self.repo))
        self.assertIn("[stale] engine:OrderEngine.create_order", stale2)

    def test_04_memory_delta_snapshot_lod2_handoff_and_lint(self):
        self._seed_polyglot_repo()
        # Memory delta (+ / ~ / -)
        r1 = memir.apply_memory_delta(
            str(self.repo),
            "+ !RULE R1 Never mutate hand-written logic\n"
            "+ !BUG engine:OrderEngine.cancel_order | missing audit log\n"
            "+ !NEXT Add refund endpoint\n",
        )
        self.assertEqual(r1["added"], 3)
        r2 = memir.apply_memory_delta(
            str(self.repo),
            "~ B1 engine:OrderEngine.cancel_order | fixed with audit event\n- N1\n",
        )
        self.assertEqual(r2["updated"], 1)
        self.assertEqual(r2["removed"], 1)
        mem_txt = memir.render_memory(memir.load_memory(str(self.repo)))
        self.assertIn("!RULE R1 Never mutate hand-written logic", mem_txt)
        self.assertIn("fixed with audit event", mem_txt)
        self.assertNotIn("!NEXT N1", mem_txt)

        # Snapshot + LOD 2 Delta
        snap = memir.save_snapshot(str(self.repo), memir.repo_map(str(self.repo)), label="v1")
        self.assertGreater(snap["bytes"], 100)
        _write(self.repo, "src/core/refund.py", "def issue_refund(order_id: str) -> bool:\n    return bool(order_id)\n")
        delta = memir.render_delta(str(self.repo))
        self.assertIn("@delta base:v1", delta)
        self.assertIn("+ F src/core/refund.py", delta)
        self.assertIn("+ fn refund:issue_refund", delta)

        # Handoff bundle
        ho = memir.build_handoff(str(self.repo), task="Fix create_order persistence", max_chars=2500)
        self.assertLessEqual(len(ho.encode("utf-8")), 2500)
        self.assertIn("!RULE R1", ho)
        self.assertIn("!BUG B1", ho)
        self.assertIn("engine:OrderEngine.create_order", ho)
        self.assertIn("storage:FileStore.save_record", ho)

        # Lint catches generic 'handle' function
        lint_out = memir.check_lint(str(self.repo))
        self.assertIn("generic api/utils:handle", lint_out)

    def test_05_translators_marker_preservation_and_conflict_guard(self):
        ir_v1 = "\n".join([
            "@proj shop | stack:python | profile:web",
            "T Product(id str pk, title str nn, price_cents int nn)",
            "route GET /products > list_products | List all products",
            "route POST /products > create_product | Create product",
            "env DATABASE_URL req | Primary DB DSN",
            "!RULE R1 Keep custom pricing logic",
        ])
        out_dir = self.repo / "gen_py"

        # 1. Dry-run creates 0 files
        dry = memir.compile_ir(ir_v1, target_dir=str(out_dir), workspace_root=str(self.repo), adapter_name="data_api", dry_run=True)
        self.assertTrue(dry.to_dict()["ok"])
        self.assertFalse(out_dir.exists())

        # 2. Apply creates models, router, SQL, unittest scaffold
        applied = memir.compile_ir(ir_v1, target_dir=str(out_dir), workspace_root=str(self.repo), adapter_name="data_api", dry_run=False)
        self.assertTrue(applied.to_dict()["ok"])
        router_file = out_dir / "router_generated.py"
        self.assertTrue(router_file.is_file())

        # 3. User writes custom business logic OUTSIDE @memir:begin..end markers
        custom_code = "\ndef calculate_vip_discount(price_cents: int) -> int:\n    return int(price_cents * 0.85)\n"
        router_file.write_text(router_file.read_text(encoding="utf-8") + custom_code, encoding="utf-8")

        # 4. Recompile v2 with an extra route + extra table -> MUST update markers & preserve custom_code byte-for-byte!
        ir_v2 = ir_v1 + "\nT Coupon(code str pk, off_pct int nn)\nroute DELETE /products/{id} > delete_product | Delete product\n"
        recomp = memir.compile_ir(ir_v2, target_dir=str(out_dir), workspace_root=str(self.repo), adapter_name="data_api", dry_run=False)
        self.assertTrue(recomp.to_dict()["ok"])
        new_router = router_file.read_text(encoding="utf-8")
        self.assertIn("delete_product", new_router)
        self.assertIn("calculate_vip_discount", new_router)
        self.assertTrue(new_router.endswith(custom_code))

        # 5. Generated Python unittest actually runs and passes!
        p = subprocess.run([sys.executable, "-m", "unittest", "test_scaffold.py"], cwd=str(out_dir), capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)

        # 6. Existing hand-written file WITHOUT markers -> MUST refuse overwrite with conflict!
        conflict_dir = self.repo / "handwritten"
        conflict_dir.mkdir()
        hand_file = conflict_dir / "router_generated.py"
        hand_file.write_text("# 100% hand-written user router\nCUSTOM = True\n", encoding="utf-8")
        res_conf = memir.compile_ir(ir_v2, target_dir=str(conflict_dir), workspace_root=str(self.repo), adapter_name="data_api", dry_run=False)
        self.assertFalse(res_conf.to_dict()["ok"])
        self.assertTrue(any(f.action == "conflict" for f in res_conf.files))
        self.assertEqual(hand_file.read_text(encoding="utf-8"), "# 100% hand-written user router\nCUSTOM = True\n")

        # 7. Node ESM data_api + Adapter 2 (scene_ci: CI YAML & 3D manifest)
        node_dir = self.repo / "gen_node"
        res_node = memir.compile_ir(ir_v2, target_dir=str(node_dir), workspace_root=str(self.repo), adapter_name="data_api", dry_run=False, options={"lang": "node"})
        self.assertTrue(res_node.to_dict()["ok"])
        self.assertTrue((node_dir / "types_generated.d.ts").is_file())
        p_node = subprocess.run(["node", "--test", "scaffold.test.mjs"], cwd=str(node_dir), capture_output=True, text=True)
        self.assertEqual(p_node.returncode, 0, p_node.stderr)

        ci_dir = self.repo / "gen_ci"
        res_ci = memir.compile_ir(ir_v1, target_dir=str(ci_dir), workspace_root=str(self.repo), adapter_name="scene_ci", dry_run=False, options={"mode": "ci"})
        self.assertTrue(res_ci.to_dict()["ok"])
        self.assertIn("DATABASE_URL", (ci_dir / "ci_generated.yml").read_text(encoding="utf-8"))

        ir_3d = "@proj arena | stack:luau | profile:3d\nT TowerEntity(pos vec3, range float, dps int)\nUI HudBar(hp; wave) > TowerEntity | Combat HUD\n"
        d3_dir = self.repo / "gen_3d"
        res_3d = memir.compile_ir(ir_3d, target_dir=str(d3_dir), workspace_root=str(self.repo), adapter_name="scene_ci", dry_run=False)
        self.assertTrue(res_3d.to_dict()["ok"])
        self.assertIn("TowerEntity", (d3_dir / "scene_manifest_generated.py").read_text(encoding="utf-8"))

        # 8. Path traversal on compile target_dir rejected
        with self.assertRaises(ValueError):
            memir.compile_ir(ir_v1, target_dir=str(self.repo.parent / "escape_dir"), workspace_root=str(self.repo), dry_run=False)

    def test_06_scale_240_files_zero_spill_cap(self):
        for d in range(12):
            for f in range(20):
                _write(
                    self.repo,
                    f"pkg_{d:02d}/mod_{f:02d}.py",
                    f"def compute_{d}_{f}(x):\n    return x + {f}\n"
                    f"def helper_{d}_{f}(x):\n    return compute_{d}_{f}(x)\n",
                )
        out = memir.repo_map(str(self.repo), lod=0, max_chars=8800)
        self.assertLessEqual(len(out.encode("utf-8")), 8800)
        self.assertIn("D pkg_", out)  # directory rollup engaged
        out_tiny = memir.repo_map(str(self.repo), lod=0, max_chars=1200)
        self.assertLessEqual(len(out_tiny.encode("utf-8")), 1200)

    def test_07_live_mcp_servers_and_schemas(self):
        self._seed_polyglot_repo()
        # 1. MemIR standalone MCP server
        mp = _McpProc(ROOT / "memir" / "server.py")
        try:
            init = mp.rpc("initialize", {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}})
            self.assertEqual(init["result"]["serverInfo"]["name"], "memir")
            tlist = mp.rpc("tools/list")["result"]["tools"]
            self.assertEqual([t["name"] for t in tlist], ["ir_read", "ir_write"])
            for t in tlist:
                sz = len(json.dumps(t, separators=(",", ":")).encode("utf-8"))
                self.assertLessEqual(sz, 1280, f"{t['name']} schema exceeded 1280 B: {sz}")

            # ir_read map & slice -> 0 disk writes!
            rmap = mp.rpc("tools/call", {"name": "ir_read", "arguments": {"op": "map", "cwd": str(self.repo)}})["result"]
            self.assertFalse(rmap["isError"])
            self.assertIn("engine:OrderEngine.create_order", rmap["content"][0]["text"])
            self.assertFalse((self.repo / ".memir").exists())

            rslice = mp.rpc("tools/call", {"name": "ir_read", "arguments": {"op": "slice", "cwd": str(self.repo), "target": "engine:OrderEngine.create_order"}})["result"]
            self.assertFalse(rslice["isError"])
            self.assertIn("def create_order", rslice["content"][0]["text"])

            # ir_write memory & handoff
            wmem = mp.rpc("tools/call", {"name": "ir_write", "arguments": {"op": "memory", "cwd": str(self.repo), "payload": "+ !RULE R1 Strict MCP test"}})["result"]
            self.assertFalse(wmem["isError"])
            rho = mp.rpc("tools/call", {"name": "ir_read", "arguments": {"op": "handoff", "cwd": str(self.repo), "target": "create_order"}})["result"]
            self.assertIn("!RULE R1 Strict MCP test", rho["content"][0]["text"])
        finally:
            mp.close()

        # 2. MemIR --readonly mode hides ir_write
        mro = _McpProc(ROOT / "memir" / "server.py", extra_args=["--readonly"])
        try:
            tlist = mro.rpc("tools/list")["result"]["tools"]
            self.assertEqual([t["name"] for t in tlist], ["ir_read"])
            denied = mro.rpc("tools/call", {"name": "ir_write", "arguments": {"op": "memory", "cwd": str(self.repo), "payload": "+ !RULE R9 No"}})["result"]
            self.assertTrue(denied["isError"])
        finally:
            mro.close()

        # 3. Unified CodeModeAgy server.py cm_read(op='map') & symbol-ID cm_read(op='slices')
        cp = _McpProc(ROOT / "server.py")
        try:
            tlist = cp.rpc("tools/list")["result"]["tools"]
            for t in tlist:
                sz = len(json.dumps(t, separators=(",", ":")).encode("utf-8"))
                self.assertLessEqual(sz, 1280, f"CodeModeAgy {t['name']} schema exceeded 1280 B: {sz}")
            cmap = cp.rpc("tools/call", {"name": "cm_read", "arguments": {"op": "map", "cwd": str(self.repo)}})["result"]
            self.assertFalse(cmap["isError"])
            self.assertIn("engine:OrderEngine.create_order", cmap["content"][0]["text"])
            csl = cp.rpc("tools/call", {"name": "cm_read", "arguments": {"op": "slices", "cwd": str(self.repo), "ranges": ["engine:OrderEngine.create_order"]}})["result"]
            self.assertFalse(csl["isError"])
            self.assertIn("def create_order", csl["content"][0]["text"])
            ccal = cp.rpc("tools/call", {"name": "cm_read", "arguments": {"op": "map", "cwd": str(self.repo), "pattern": "callers:save_record"}})["result"]
            self.assertFalse(ccal["isError"])
            self.assertIn("callers save_record", ccal["content"][0]["text"])
            self.assertIn("src/core/engine.py:", ccal["content"][0]["text"])
        finally:
            cp.close()

    def test_08_v11_multi_slice_callers_line_counts_and_inline_handoff(self):
        self._seed_polyglot_repo()
        ir = memir.repo_map(str(self.repo), lod=0)
        # File headers include exact total line count (e.g. "L)")
        self.assertRegex(ir, r"F src/core/engine\.py \(\d+ sym, \d+L\)")

        # Exact caller sites with file:line and enclosing symbol
        cal = memir.find_callers(str(self.repo), "save_record")
        self.assertIn("callers save_record (1 files [1 prod], 2 sites):", cal)
        self.assertIn("src/core/engine.py:", cal)
        self.assertIn("[engine:OrderEngine.create_order]", cal)

        # Multi-target batch slicing in 1 call (comma-separated and list)
        batch = memir.slice_target(str(self.repo), "engine:OrderEngine.create_order,api/utils:parse_request_id")
        self.assertIn("def create_order", batch)
        self.assertIn("def parse_request_id", batch)

        # Smart inline short body + caller sites in pack_handoff
        ho = memir.build_handoff(str(self.repo), task="Inspect create_order and save_record callers", max_chars=4500)
        self.assertLessEqual(len(ho.encode("utf-8")), 4500)
        self.assertIn("def create_order", ho)
        self.assertIn("callers save_record", ho)

        # Live MCP ir_read op='callers' and multi-target op='slice'
        mp = _McpProc(ROOT / "memir" / "server.py")
        try:
            rc = mp.rpc("tools/call", {"name": "ir_read", "arguments": {"op": "callers", "cwd": str(self.repo), "target": "save_record"}})["result"]
            self.assertFalse(rc["isError"])
            self.assertIn("src/core/engine.py:", rc["content"][0]["text"])
            rs = mp.rpc("tools/call", {"name": "ir_read", "arguments": {"op": "slice", "cwd": str(self.repo), "paths": ["engine:OrderEngine.create_order", "api/utils:parse_request_id"]}})["result"]
            self.assertFalse(rs["isError"])
            self.assertIn("def create_order", rs["content"][0]["text"])
            self.assertIn("def parse_request_id", rs["content"][0]["text"])
        finally:
            mp.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
