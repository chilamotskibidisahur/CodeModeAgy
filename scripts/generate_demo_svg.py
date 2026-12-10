#!/usr/bin/env python3
"""Generate zero-dependency animated docs/demo.svg for CodeModeAgy README."""

from html import escape
from pathlib import Path

OUT_PATH = Path(__file__).resolve().parent.parent / "docs" / "demo.svg"


def txt(x, y, content, cls="mono", size=11.5, fill="#e6edf3", weight="400", anchor="start"):
    return (
        f'<text x="{x}" y="{y}" class="{cls}" font-size="{size}" '
        f'fill="{fill}" font-weight="{weight}" text-anchor="{anchor}">'
        f"{escape(content)}</text>"
    )


def box(x, y, w, h, fill="#161b22", stroke="#30363d", rx=6, dash="", sw=1.2):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>'
    )


def bezier(x1, y1, x2, y2, stroke="#30363d", sw=1.5, dash=""):
    mx = (x1 + x2) / 2
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return (
        f'<path d="M {x1} {y1} C {mx} {y1}, {mx} {y2}, {x2} {y2}" '
        f'fill="none" stroke="{stroke}" stroke-width="{sw}"{d}/>'
    )


def line_seg(x1, y1, x2, y2, stroke="#30363d", sw=1.5):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-width="{sw}"/>'


def code_lines(x, y_start, lines, line_h=22):
    out = []
    for i, (text, color, weight) in enumerate(lines):
        out.append(txt(x, y_start + i * line_h, text, size=11.3, fill=color, weight=weight))
    return "\n    ".join(out)


def build_svg() -> str:
    # Stage 1: Raw Repo Tree (306 files)
    s1_branches = [
        (102, "assets/ui_icons/ (94F)", "#1c191e", "#6e3630", "#f85149"),
        (144, "vendor/packages/ (112F)", "#1c191e", "#6e3630", "#f85149"),
        (186, "maps/lobby_props/ (68F)", "#1c191e", "#6e3630", "#f85149"),
        (228, "src/combat/ (14F) [target]", "#16202a", "#388bfd", "#79c0ff"),
        (270, "config/locale/ (10F)", "#161b22", "#30363d", "#8b949e"),
        (312, "scripts/build_ci/ (5F)", "#161b22", "#30363d", "#8b949e"),
        (354, "package-lock & .lock (3F)", "#1c191e", "#6e3630", "#f85149"),
    ]
    s1_left = [
        box(28, 218, 114, 40, "#161b22", "#8b949e", rx=6),
        txt(85, 242, "repo/ (306F)", size=12, weight="700", anchor="middle"),
    ]
    for by, label, bfill, bstroke, tfill in s1_branches:
        s1_left.append(bezier(142, 238, 178, by + 15, stroke=bstroke, sw=1.3))
        s1_left.append(box(178, by, 186, 30, bfill, bstroke, rx=5))
        s1_left.append(txt(188, by + 19, label, size=10.8, fill=tfill))
    # Sub-files buried off src/combat/
    for sy, slabel in [(198, "CombatService.luau ?"), (232, "BuffManager.luau ?"), (266, "+12 unindexed files...")]:
        s1_left.append(bezier(364, 243, 392, sy + 13, stroke="#30363d", sw=1.2, dash="3,3"))
        s1_left.append(box(392, sy, 146, 26, "#121720", "#30363d", rx=4))
        s1_left.append(txt(400, sy + 17, slabel, size=10.3, fill="#8b949e"))
    s1_left.append(box(28, 442, 512, 36, "#281418", "#f85149", rx=6))
    s1_left.append(txt(42, 464, "RAW REPO: 306 files (10.77 MB) · Noise buries hot symbols", size=11.5, fill="#ffa198", weight="600"))

    s1_right_lines = code_lines(580, 118, [
        ("# Without MemIR (Baseline Agent):", "#8b949e", "400"),
        ('$ grep "ApplyDamage" -> 48 noisy hits', "#ffa198", "600"),
        ("$ read_file CombatService (184L)", "#c9d1d9", "400"),
        ('$ grep "CalcMitigation" -> 19 hits', "#ffa198", "400"),
        ("$ read_file WaveRunner (320L)", "#c9d1d9", "400"),
        ("$ read_file BossAI (410L)", "#c9d1d9", "400"),
        ("$ read_file TrapSystem (195L)", "#c9d1d9", "400"),
        ("...", "#8b949e", "400"),
        ("# Serial tool round-trips pile up:", "#8b949e", "400"),
        ("  9 work calls · 7 LLM turns", "#f85149", "700"),
        ("  74,184 billable quota tokens", "#f85149", "700"),
    ])

    # Stage 2: LOD 0 Hot-Node Map
    s2_left = [
        box(28, 224, 114, 40, "#12261e", "#2ea043", rx=6),
        txt(85, 248, "repo/ (LOD 0)", size=11.8, fill="#7ee787", weight="700", anchor="middle"),
        # Folded top noise
        bezier(142, 244, 176, 134, stroke="#30363d", dash="4,3"),
        box(176, 116, 360, 36, "#141820", "#30363d", rx=6, dash="4,3"),
        txt(190, 138, "[+] 292 low-degree & lock files folded (0 spills)", size=11, fill="#8b949e"),
        # Active combat branch
        bezier(142, 244, 176, 244, stroke="#2ea043", sw=2.0),
        box(176, 224, 126, 40, "#12261e", "#2ea043", rx=6),
        txt(239, 248, "src/combat/", size=11.8, fill="#7ee787", weight="700", anchor="middle"),
        # 3 Ranked Hot Nodes
        bezier(302, 244, 336, 196, stroke="#3fb950", sw=2.0),
        box(336, 170, 202, 52, "#132a20", "#3fb950", rx=6, sw=1.8),
        txt(348, 192, "* CombatService:ApplyDamage", size=11, fill="#7ee787", weight="700"),
        txt(348, 211, "L42-88 · hot score: 10 (4in/2out)", size=10.2, fill="#a5d6ff"),
        bezier(302, 244, 336, 260, stroke="#2ea043", sw=1.6),
        box(336, 236, 202, 48, "#12211c", "#2ea043", rx=6),
        txt(348, 257, "* BuffManager:CalcMitigation", size=11, fill="#7ee787", weight="600"),
        txt(348, 274, "L19-54 · hot score: 7 (3in/1out)", size=10.2, fill="#8b949e"),
        bezier(302, 244, 336, 320, stroke="#238636", sw=1.3),
        box(336, 298, 202, 44, "#111b1a", "#238636", rx=6),
        txt(348, 318, "• ShieldState:Absorb", size=11, fill="#c9d1d9", weight="600"),
        txt(348, 334, "L12-39 · hot score: 4 (2in/0out)", size=10.2, fill="#8b949e"),
        # Folded bottom summary
        bezier(142, 244, 176, 384, stroke="#30363d", dash="4,3"),
        box(176, 366, 360, 34, "#141820", "#30363d", rx=6, dash="4,3"),
        txt(190, 387, "[+] src/ai, src/world headers indexed with line counts", size=10.8, fill="#8b949e"),
        # Status bar
        box(28, 442, 512, 36, "#12261e", "#2ea043", rx=6),
        txt(42, 464, "LOD 0 PRUNED: 10.77 MB -> 8.59 KB (1,283.7x) in 141.5 ms", size=11.5, fill="#7ee787", weight="700"),
    ]

    s2_right_lines = code_lines(580, 118, [
        ('$ cm_read(op="map", cwd="/repo")', "#79c0ff", "700"),
        ("# readOnlyHint: true · 0 exec · 141ms", "#8b949e", "400"),
        ("", "#8b949e", "400"),
        ("@proj game | 306F 5619sym | 8.59KB", "#d2a8ff", "600"),
        ("F src/combat/CombatService.luau (184L)", "#7ee787", "700"),
        ("  fn ApplyDamage(t, raw) L42-88", "#e6edf3", "600"),
        ("    < 4 callers  > CalcMitigation,Absorb", "#ffa657", "400"),
        ("F src/combat/BuffManager.luau (112L)", "#7ee787", "600"),
        ("  fn CalcMitigation(arm, pen) L19-54", "#e6edf3", "400"),
        ("F src/combat/ShieldState.luau (76L)", "#7ee787", "600"),
        ("  fn Absorb(sh, dmg) L12-39", "#e6edf3", "400"),
    ])

    # Shared Bowtie layout helper for Stage 3 & Stage 4
    callers = [
        (112, "WaveRunner.luau:114", False),
        (170, "BossAI.luau:209", True),
        (228, "TrapSystem.luau:77", False),
        (286, "TurretAI.luau:51", False),
    ]

    def build_bowtie(done=False):
        elems = []
        accent = "#3fb950" if done else "#d29922"
        hub_fill = "#132a20" if done else "#241d12"
        for cy, clabel, edited in callers:
            c_stroke = "#3fb950" if (done and edited) else accent
            c_fill = "#132a20" if (done and edited) else "#1b1813"
            elems.append(bezier(180, cy + 20, 212, 212, stroke=c_stroke, sw=1.8))
            elems.append(box(28, cy, 152, 40, c_fill, c_stroke, rx=6))
            prefix = "[OK] " if (done and edited) else "<- "
            t_col = "#7ee787" if (done and edited) else "#f2cc60"
            elems.append(txt(37, cy + 24, prefix + clabel, size=10.5, fill=t_col, weight="600"))

        # Center target hub
        elems.append(box(212, 168, 154, 88, hub_fill, accent, rx=8, sw=2.0))
        hub_tag = "[OK] CombatService" if done else "CombatService"
        elems.append(txt(289, 194, hub_tag, size=11.3, fill="#7ee787" if done else "#f2cc60", weight="700", anchor="middle"))
        elems.append(txt(289, 215, ":ApplyDamage", size=12.5, fill="#ffffff", weight="700", anchor="middle"))
        elems.append(txt(289, 237, "L42-88 (1-hop focus)", size=10.2, fill="#8b949e", anchor="middle"))

        # Attached Session Memory (!RULE / !BUG)
        elems.append(line_seg(289, 256, 289, 278, "#a371f7"))
        elems.append(box(196, 278, 186, 56, "#1c1626", "#a371f7", rx=6))
        elems.append(txt(206, 299, "!RULE clamp raw >= 0", size=10.5, fill="#d2a8ff", weight="600"))
        elems.append(txt(206, 319, "!BUG boss crit overflow", size=10.5, fill="#ffa198", weight="600"))

        # Callees on right
        callees = [(154, "BuffManager", ":CalcMitigation"), (226, "ShieldState", ":Absorb")]
        for ry, mname, fname in callees:
            r_stroke = "#3fb950" if done else "#388bfd"
            elems.append(bezier(366, 212, 398, ry + 24, stroke=r_stroke, sw=1.7))
            elems.append(box(398, ry, 142, 48, "#121d2b" if not done else "#12261e", r_stroke, rx=6))
            elems.append(txt(408, ry + 20, mname, size=10.6, fill="#79c0ff" if not done else "#7ee787", weight="600"))
            elems.append(txt(408, ry + 37, fname, size=10.8, fill="#e6edf3", weight="600"))
        return elems

    s3_left = build_bowtie(done=False) + [
        box(28, 442, 512, 36, "#261d10", "#d29922", rx=6),
        txt(42, 464, "LOD 1 BOWTIE: 4 exact callers + !RULE isolated (-42.1% quota)", size=11.4, fill="#f2cc60", weight="700"),
    ]

    s3_right_lines = code_lines(580, 118, [
        ('$ cm_read(op="map",', "#79c0ff", "700"),
        ('    pattern="callers:ApplyDamage")', "#79c0ff", "700"),
        ("", "#8b949e", "400"),
        ("src/ai/WaveRunner.luau:114", "#f2cc60", "600"),
        ("src/ai/BossAI.luau:209", "#f2cc60", "600"),
        ("src/world/TrapSystem.luau:77", "#f2cc60", "600"),
        ("src/ai/TurretAI.luau:51", "#f2cc60", "600"),
        ("", "#8b949e", "400"),
        ("# + handoff:fix_crit_shield packs:", "#8b949e", "400"),
        ("!RULE clamp raw >= 0 pre-armor", "#d2a8ff", "600"),
        ("!BUG boss crit shield overflow", "#ffa198", "600"),
    ])

    s4_left = build_bowtie(done=True) + [
        box(28, 362, 512, 62, "#10241c", "#3fb950", rx=6, sw=1.5),
        txt(44, 386, "RESULT: -68.0% Work Calls  ·  -42.1% Token Quota", size=12.5, fill="#7ee787", weight="700"),
        txt(44, 408, "        -31.0% LLM Turns   ·  0 Disk Spills (<= 8.8 KB)", size=11.5, fill="#a5d6ff", weight="600"),
        box(28, 442, 512, 36, "#12261e", "#3fb950", rx=6),
        txt(42, 464, "ATOMIC APPLY + VERIFY: 2 files patched & tested in 1 turn", size=11.5, fill="#7ee787", weight="700"),
    ]

    s4_right_lines = code_lines(580, 118, [
        ("$ py_exec (1 atomic round-trip)", "#56d364", "700"),
        ("apply_edits([", "#e6edf3", "400"),
        ('  {"path": ".../CombatService.luau",', "#a5d6ff", "400"),
        ('   "old": "raw - arm", "new": "max(0,raw)-arm"},', "#a5d6ff", "400"),
        ('  {"path": ".../BossAI.luau", ...}', "#a5d6ff", "400"),
        ('], verify="pytest -q")', "#e6edf3", "400"),
        ("", "#8b949e", "400"),
        ("[OK] 2 files, 2 hunks applied", "#7ee787", "700"),
        ("[OK] undo_edits() snapshot in RAM", "#7ee787", "600"),
        ("[verify] 26 passed in 0.42s", "#56d364", "700"),
        ("[budget] 1,840 B / 8,800 B (0 spills)", "#79c0ff", "600"),
    ])

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="960" height="540" viewBox="0 0 960 540">
  <style>
    .mono {{
      font-family: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace;
    }}
    .s1 {{ animation: fade1 14s infinite; }}
    .s2 {{ animation: fade2 14s infinite; opacity: 0; }}
    .s3 {{ animation: fade3 14s infinite; opacity: 0; }}
    .s4 {{ animation: fade4 14s infinite; opacity: 0; }}

    .p1 {{ animation: pill1 14s infinite; }}
    .p2 {{ animation: pill2 14s infinite; }}
    .p3 {{ animation: pill3 14s infinite; }}
    .p4 {{ animation: pill4 14s infinite; }}
    .bar {{ animation: progress 14s linear infinite; }}

    @keyframes fade1 {{
      0%, 22% {{ opacity: 1; }}
      25%, 97% {{ opacity: 0; }}
      100% {{ opacity: 1; }}
    }}
    @keyframes fade2 {{
      0%, 22% {{ opacity: 0; }}
      25%, 47% {{ opacity: 1; }}
      50%, 100% {{ opacity: 0; }}
    }}
    @keyframes fade3 {{
      0%, 47% {{ opacity: 0; }}
      50%, 72% {{ opacity: 1; }}
      75%, 100% {{ opacity: 0; }}
    }}
    @keyframes fade4 {{
      0%, 72% {{ opacity: 0; }}
      75%, 97% {{ opacity: 1; }}
      100% {{ opacity: 0; }}
    }}

    @keyframes pill1 {{
      0%, 22% {{ stroke: #f85149; fill: #281418; }}
      25%, 97% {{ stroke: #30363d; fill: #21262d; }}
      100% {{ stroke: #f85149; fill: #281418; }}
    }}
    @keyframes pill2 {{
      0%, 22% {{ stroke: #30363d; fill: #21262d; }}
      25%, 47% {{ stroke: #3fb950; fill: #12261e; }}
      50%, 100% {{ stroke: #30363d; fill: #21262d; }}
    }}
    @keyframes pill3 {{
      0%, 47% {{ stroke: #30363d; fill: #21262d; }}
      50%, 72% {{ stroke: #d29922; fill: #261d10; }}
      75%, 100% {{ stroke: #30363d; fill: #21262d; }}
    }}
    @keyframes pill4 {{
      0%, 72% {{ stroke: #30363d; fill: #21262d; }}
      75%, 97% {{ stroke: #3fb950; fill: #12261e; }}
      100% {{ stroke: #30363d; fill: #21262d; }}
    }}
    @keyframes progress {{
      0% {{ width: 0px; }}
      100% {{ width: 960px; }}
    }}
  </style>

  <!-- Outer Window -->
  <rect x="0.5" y="0.5" width="959" height="539" rx="12" fill="#0d1117" stroke="#30363d"/>

  <!-- Top HUD -->
  <path d="M 1 12 Q 1 1 12 1 L 948 1 Q 959 1 959 12 L 959 44 L 1 44 Z" fill="#161b22"/>
  <line x1="0" y1="44" x2="960" y2="44" stroke="#30363d"/>
  <rect class="bar" x="0" y="43" height="2" fill="#58a6ff"/>
  <circle cx="22" cy="22" r="5.5" fill="#ff5f56"/>
  <circle cx="40" cy="22" r="5.5" fill="#ffbd2e"/>
  <circle cx="58" cy="22" r="5.5" fill="#27c93f"/>
  {txt(78, 26, "CodeModeAgy v1.1.2 · MemIR Call-Tree", size=12.5, weight="700")}

  <!-- 4 Stage Pills -->
  <rect class="p1" x="418" y="10" width="122" height="24" rx="12" stroke-width="1.3"/>
  {txt(479, 26, "1. Raw 306F", size=10.8, weight="600", anchor="middle")}
  <rect class="p2" x="548" y="10" width="124" height="24" rx="12" stroke-width="1.3"/>
  {txt(610, 26, "2. LOD 0 Map", size=10.8, weight="600", anchor="middle")}
  <rect class="p3" x="680" y="10" width="130" height="24" rx="12" stroke-width="1.3"/>
  {txt(745, 26, "3. 1-Hop Callers", size=10.8, weight="600", anchor="middle")}
  <rect class="p4" x="818" y="10" width="128" height="24" rx="12" stroke-width="1.3"/>
  {txt(882, 26, "4. Handoff+Edit", size=10.8, weight="600", anchor="middle")}

  <!-- Left & Right Static Frames -->
  {box(16, 56, 536, 434, "#0f141c", "#21262d", rx=8)}
  <line x1="16" y1="88" x2="552" y2="88" stroke="#21262d"/>
  {txt(30, 77, "MEMIR CALL-TREE & PRUNING TOPOLOGY", size=11, fill="#8b949e", weight="700")}

  {box(564, 56, 380, 434, "#090c10", "#21262d", rx=8)}
  <line x1="564" y1="88" x2="944" y2="88" stroke="#21262d"/>
  {txt(580, 77, "AGENT MCP PAYLOAD (<= 8.8 KB CAP)", size=11, fill="#8b949e", weight="700")}

  <!-- Stage 1 -->
  <g class="s1">
    {"".join(s1_left)}
    {s1_right_lines}
    {box(576, 442, 356, 36, "#281418", "#f85149", rx=6)}
    {txt(590, 464, "Baseline: 9 calls · 74.2k billable tok", size=11.2, fill="#ffa198", weight="600")}
  </g>

  <!-- Stage 2 -->
  <g class="s2">
    {"".join(s2_left)}
    {s2_right_lines}
    {box(576, 442, 356, 36, "#12261e", "#2ea043", rx=6)}
    {txt(590, 464, "cm_read: 1 call · 0 exec · Plan-safe", size=11.2, fill="#7ee787", weight="600")}
  </g>

  <!-- Stage 3 -->
  <g class="s3">
    {"".join(s3_left)}
    {s3_right_lines}
    {box(576, 442, 356, 36, "#261d10", "#d29922", rx=6)}
    {txt(590, 464, "Exact line sites + memory rules ready", size=11.2, fill="#f2cc60", weight="600")}
  </g>

  <!-- Stage 4 -->
  <g class="s4">
    {"".join(s4_left)}
    {s4_right_lines}
    {box(576, 442, 356, 36, "#12261e", "#3fb950", rx=6)}
    {txt(590, 464, "Total: 2 calls (-77.8%) · 42.9k tok", size=11.2, fill="#7ee787", weight="700")}
  </g>

  <!-- Bottom HUD -->
  <path d="M 1 504 L 959 504 L 959 528 Q 959 539 948 539 L 12 539 Q 1 539 1 528 Z" fill="#161b22"/>
  <line x1="0" y1="504" x2="960" y2="504" stroke="#30363d"/>
  {txt(20, 526, "github.com/memir-dev/CodeModeAgy · Zero-Dependency MCP Server (Python 3.8+ stdlib)", size=11, fill="#8b949e")}
  {txt(940, 526, "Antigravity · Claude Code · Cursor · Codex", size=11, fill="#58a6ff", weight="600", anchor="end")}
</svg>
"""


if __name__ == "__main__":
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    svg_data = build_svg()
    OUT_PATH.write_text(svg_data, encoding="utf-8")
    print(f"[OK] Wrote {OUT_PATH} ({len(svg_data):,} bytes)")
