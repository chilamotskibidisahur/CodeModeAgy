"""Adapter 2 (Custom Domain SDK Demo): CI Workflow & 3D Scene Spec Translator.

Proves new domains plug directly into TranslatorAdapter without modifying MemIR's core parser.
"""
from __future__ import annotations

import json
import os
import re
from typing import Dict, List, Optional

from ..syntax import IRDocument
from . import CompileResult, TranslatorAdapter, plan_and_apply_file, wrap_region

_SAFE_ENV_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,63}\Z")


def _safe_env_var(raw: str) -> Optional[str]:
    s = str(raw or "").strip()
    if not _SAFE_ENV_RE.match(s):
        return None
    return s.upper()


def _safe_project_label(raw: str) -> str:
    s = re.sub(r"[\r\n\x00]+", " ", str(raw or "project")).strip()
    return (s[:80] if s else "project")


class SceneCiTranslator(TranslatorAdapter):
    name = "scene_ci"
    description = "Custom domain adapter SDK demo: compiles MemIR into CI workflow YAML (default) or 3D scene manifest (profile:3d)."

    def can_handle(self, ir_doc: IRDocument) -> bool:
        return ir_doc.profile in ("3d", "devops") or bool(ir_doc.envs) or bool(ir_doc.project_name)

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
        mode = str(opts.get("mode") or ("3d" if ir_doc.profile == "3d" else "ci")).lower()
        res = CompileResult(adapter=self.name, dry_run=dry_run, target_dir=target_dir)

        if mode == "3d":
            entities: List[Dict] = []
            for tbl in ir_doc.tables:
                entities.append({
                    "entity": tbl.name,
                    "components": [{"name": f.name, "type": f.type_name, "flags": f.constraints} for f in tbl.fields],
                })
            for ui in ir_doc.uis:
                entities.append({
                    "hud": ui.name,
                    "props": ui.props,
                    "state": ui.state,
                    "bindings": ui.targets,
                })
            manifest_obj = {
                "project": ir_doc.project_name,
                "profile": "3d",
                "stack": ir_doc.stack,
                "entities": entities,
                "rules": [m.body for m in ir_doc.memory if m.tag == "RULE"],
            }
            py_body = "import json as _memir_json\nSCENE_MANIFEST = _memir_json.loads(%r)" % json.dumps(manifest_obj, ensure_ascii=False)
            py_tpl = (
                '"""Generated 3D scene manifest by MemIR scene_ci adapter."""\n'
                + wrap_region("scene", py_body, comment_prefix="#")
                + "\n\n# Hand-written 3D gameplay/render hooks below (preserved across recompiles):\n"
            )
            res.files.append(
                plan_and_apply_file(ws, target_dir, "scene_manifest_generated.py", py_tpl, {"scene": py_body}, comment_prefix="#", dry_run=dry_run)
            )
            return res

        # Default CI workflow YAML
        stack_l = {s.lower() for s in ir_doc.stack}
        steps: List[str] = ["      - uses: actions/checkout@v4"]
        if "python" in stack_l or not stack_l:
            steps.append("      - uses: actions/setup-python@v5\n        with:\n          python-version: '3.12'")
            steps.append("      - name: Run Python tests\n        run: python -m unittest discover -s tests -v")
        if stack_l.intersection({"js", "ts", "node", "mjs"}):
            steps.append("      - uses: actions/setup-node@v4\n        with:\n          node-version: '22'")
            steps.append("      - name: Run Node tests\n        run: node --test")

        env_block = ""
        safe_envs = []
        for ev in ir_doc.envs[:10]:
            cleaned_ev = _safe_env_var(ev.name)
            if cleaned_ev and cleaned_ev not in safe_envs:
                safe_envs.append(cleaned_ev)
        if safe_envs:
            env_lines = ["    env:"]
            for ev_name in safe_envs:
                env_lines.append("      %s: ${{ secrets.%s }}" % (ev_name, ev_name))
            env_block = "\n".join(env_lines) + "\n"

        ci_body = (
            "jobs:\n"
            "  verify:\n"
            "    runs-on: ubuntu-latest\n"
            + env_block
            + "    steps:\n"
            + "\n".join(steps)
        )
        ci_tpl = (
            "name: %s\n"
            "on: [push, pull_request]\n\n"
            % json.dumps("MemIR CI (%s)" % _safe_project_label(ir_doc.project_name), ensure_ascii=True)
            + wrap_region("ci_jobs", ci_body, comment_prefix="#")
            + "\n\n# Custom release/deploy jobs below (preserved across recompiles):\n"
        )
        res.files.append(
            plan_and_apply_file(ws, target_dir, "ci_generated.yml", ci_tpl, {"ci_jobs": ci_body}, comment_prefix="#", dry_run=dry_run)
        )
        return res
