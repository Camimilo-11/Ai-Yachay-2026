"""Builds the n8n workflow figure of Mode C as an editable draw.io diagram, with generic line icons.

Writes fig_n8n_workflow.drawio (open it in draw.io / diagrams.net; the .drawio.svg export can be imported in Figma).
render_drawio.js turns it into SVG, and rsvg-convert into the vector PDF used by LaTeX.
Every label matches the implemented workflow (code/n8n/modo_c_workflow.json) node by node.
The icons are simple generic drawings (folder, document, flask, wrench...), not product logos; each is a
separate image cell, so in draw.io it can be moved, recoloured or replaced from the shape libraries.
"""
from xml.sax.saxutils import escape
import base64
import sys

OUT = sys.argv[1] if len(sys.argv) > 1 else "fig_n8n_workflow.drawio"
cells, edges = [], []
FONT = "fontFamily=Helvetica;fontSize=14;fontColor=#1A1A1A;"

# ---- generic line icons (24x24, stroke-only), drawn for this figure -----------------------------------------
ICONS = {
    "folder": '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><path d="M12 10v5m-2.5-2.5L12 15l2.5-2.5"/>',
    "download": '<path d="M12 4v11"/><path d="M7 10l5 5 5-5"/><path d="M4 17v2a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-2"/>',
    "idcard": '<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4"/><circle cx="11" cy="13" r="2.6"/><path d="M13 15l2.5 2.5"/>',
    "globe": '<circle cx="12" cy="12" r="8.5"/><path d="M3.5 12h17"/><path d="M12 3.5c2.6 2.6 2.6 14.4 0 17M12 3.5c-2.6 2.6-2.6 14.4 0 17"/>',
    "database": '<ellipse cx="12" cy="6" rx="7" ry="2.8"/><path d="M5 6v12c0 1.5 3.1 2.8 7 2.8s7-1.3 7-2.8V6"/><path d="M5 12c0 1.5 3.1 2.8 7 2.8s7-1.3 7-2.8"/>',
    "bulb": '<path d="M9 18h6M10 21h4"/><path d="M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2V16h5v-.1c0-.8.4-1.5 1-2A6 6 0 0 0 12 3z"/>',
    "flask": '<path d="M9.5 3h5M10 3v6L4.8 18.2A1.5 1.5 0 0 0 6.1 20.5h11.8a1.5 1.5 0 0 0 1.3-2.3L14 9V3"/><path d="M7.5 15h9"/>',
    "funnel": '<path d="M4 5h16l-6 7.5V19l-4 1.5v-8z"/>',
    "wrench": '<path d="M14.7 6.3a4 4 0 0 0-5.4 5.1L4 16.7 7.3 20l5.3-5.3a4 4 0 0 0 5.1-5.4l-2.6 2.6-2.4-.6-.6-2.4z"/>',
    "play": '<circle cx="12" cy="12" r="8.5"/><path d="M10 8.5l5.5 3.5-5.5 3.5z"/>',
    "check": '<circle cx="12" cy="12" r="8.5"/><path d="M8 12.3l2.8 2.8L16.2 9.5"/>',
    "cross": '<circle cx="12" cy="12" r="8.5"/><path d="M9 9l6 6M15 9l-6 6"/>',
    "cycle": '<path d="M19 12a7 7 0 0 1-12.3 4.6"/><path d="M5 12a7 7 0 0 1 12.3-4.6"/><path d="M17.5 3.5v4h-4M6.5 20.5v-4h4"/>',
    "clipboard": '<path d="M8 4h8v3H8z"/><path d="M8 5.5H6a1 1 0 0 0-1 1V20a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V6.5a1 1 0 0 0-1-1h-2"/><path d="M8.5 11h7M8.5 14.5h7M8.5 18h4"/>',
    "file": '<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4"/><path d="M9 12h6M9 15.5h6"/>',
    "upload": '<path d="M7 18a4.5 4.5 0 0 1-.6-9A6 6 0 0 1 18 9a4 4 0 0 1-.5 9"/><path d="M12 20v-8m-3 3l3-3 3 3"/>',
    "mail": '<rect x="3" y="5.5" width="18" height="13" rx="1.5"/><path d="M3.5 6.5l8.5 6.5 8.5-6.5"/>',
    "lock": '<rect x="5" y="10.5" width="14" height="10" rx="1.5"/><path d="M8 10.5V7.5a4 4 0 0 1 8 0v3"/>',
    "shield": '<path d="M12 3l7 3v5c0 4.6-3 8.6-7 10-4-1.4-7-5.4-7-10V6z"/><path d="M9 12l2.2 2.2L15.5 10"/>',
}


def icon_style(name, color):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" '
           f'stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>')
    b64 = base64.b64encode(svg.encode()).decode()
    # draw.io convention: data URI without ';base64' inside a style
    return f"shape=image;verticalLabelPosition=bottom;aspect=fixed;imageAspect=0;image=data:image/svg+xml,{b64};"


def lane(cid, x, y, w, h, title, fill, stroke, valign="top"):
    cells.append((cid, title, f"rounded=1;arcSize=3;whiteSpace=wrap;html=0;fillColor={fill};strokeColor={stroke};"
                  f"strokeWidth=1.6;verticalAlign={valign};spacingBottom=8;align=left;spacingLeft=14;spacingTop=8;"
                  f"fontStyle=1;fontFamily=Helvetica;fontSize=17;fontColor={stroke};", x, y, w, h))


def node(cid, x, y, w, h, text, icon=None, color="#4D4D4D", fill="#FFFFFF", extra="", isize=40):
    """A step: rounded card with a soft shadow, its icon on top and the text below."""
    cells.append((cid, text, f"rounded=1;arcSize=9;whiteSpace=wrap;html=0;fillColor={fill};strokeColor={color};"
                  f"strokeWidth=1.4;shadow=1;verticalAlign=bottom;spacingBottom=9;{FONT}{extra}", x, y, w, h))
    if icon:
        cells.append((cid + "i", "", icon_style(icon, color), x + (w - isize) / 2, y + 14, isize, isize))


def side_node(cid, x, y, w, h, text, icon, color):
    """Output step: icon on the left, text on the right."""
    cells.append((cid, text, f"rounded=1;arcSize=12;whiteSpace=wrap;html=0;fillColor=#FFFFFF;strokeColor={color};"
                  f"strokeWidth=1.4;shadow=1;align=left;spacingLeft=52;{FONT}", x, y, w, h))
    cells.append((cid + "i", "", icon_style(icon, color), x + 12, y + (h - 32) / 2, 32, 32))


def badge(cid, x, y, text, color):
    cells.append((cid, text, f"shape=ellipse;perimeter=ellipsePerimeter;whiteSpace=wrap;html=0;fillColor={color};strokeColor=none;fontColor=#FFFFFF;"
                  f"fontStyle=1;fontFamily=Helvetica;fontSize=13;", x, y, 26, 26))


def edge(eid, s, t, label="", pts=(), color="#333333", dashed=False, exit=None, entry=None, width=1.8):
    st = (f"edgeStyle=orthogonalEdgeStyle;rounded=1;html=0;endArrow=block;endFill=1;strokeWidth={width};"
          f"strokeColor={color};fontFamily=Helvetica;fontSize=13;fontStyle=1;fontColor={color};labelBackgroundColor=#FFFFFF;")
    if dashed:
        st += "dashed=1;"
    if exit:
        st += f"exitX={exit[0]};exitY={exit[1]};exitDx=0;exitDy=0;"
    if entry:
        st += f"entryX={entry[0]};entryY={entry[1]};entryDx=0;entryDy=0;"
    edges.append((eid, label, st, s, t, pts))


GRAY, BLUE, ORANGE, GREEN = "#5F5F5F", "#0B5EA8", "#B35C00", "#0B7A55"
# ---- lanes -------------------------------------------------------------------------------------------------
lane("L1", 20, 20, 560, 215, "1 · Trigger and input (Google Drive → n8n)", "#F4F4F4", GRAY)
lane("L2", 610, 20, 970, 215, "2 · Case preparation (EC2 instance)", "#EAF2FB", BLUE)
lane("L3", 20, 275, 1200, 410, "3 · Mode C: a claim only when executed tests back it", "#FFF5E6", ORANGE, "bottom")
lane("L4", 1250, 275, 330, 410, "4 · Output (n8n → Google)", "#E9F6EF", GREEN)

# ---- 1 · trigger and input ---------------------------------------------------------------------------------
node("n1", 40, 75, 160, 135, "New file in\nDrive /input\n(polled every minute)", "folder", GRAY)
node("n2", 225, 75, 150, 135, "Download\nthe file", "download", GRAY)
node("n3", 400, 75, 160, 135, "Read CVE ID\n(CVE / GHSA)", "idcard", GRAY)
# ---- 2 · case preparation ----------------------------------------------------------------------------------
node("n4", 630, 75, 220, 135, "Fetch public advisory\n(GitHub Advisory API)\nstart run · run id", "globe", BLUE)
node("n5", 880, 75, 330, 135, "Retrieval: fixes of OTHER projects\nwith the same CWE\n+ MITRE mitigations", "database", BLUE)
node("n6", 1240, 75, 320, 135, "Analyst (Claude Opus 5.5)\nwrites the repair brief", "bulb", BLUE)
# ---- 3 · Mode C ----------------------------------------------------------------------------------------------
node("n7", 40, 345, 175, 130, "Write exploit tests\nfrom the advisory\n(before any repair)", "flask", ORANGE)
node("n8", 240, 345, 175, 130, "Keep the tests that\nfail on the vulnerable\ncode (reproduce)", "funnel", ORANGE)
node("n9", 440, 345, 175, 130, "Repairer\n(Claude Opus 5.5):\npatch with the brief", "wrench", ORANGE)
node("n10", 640, 345, 190, 130, "Run project tests\n+ reproducing tests\non the patch", "play", ORANGE)
cells.append(("n11", "All pass?", "shape=rhombus;perimeter=rhombusPerimeter;whiteSpace=wrap;html=0;fillColor=#FFE9B3;"
              f"strokeColor={ORANGE};strokeWidth=1.6;shadow=1;{FONT}fontStyle=1;", 855, 350, 150, 120))
node("n12", 1030, 345, 170, 130, "Claim: FIXED\n(backed by\nexecuted tests)", "check", GREEN, fill="#D7F0E2",
     extra="fontStyle=1;")
node("n13", 640, 515, 190, 115, "Revise the patch\nwith the failing tests\n(at most 2 times)", "cycle", ORANGE)
node("n14", 1030, 515, 170, 115, "NO CLAIM\n(evidence did\nnot pass)", "cross", GRAY, fill="#ECECEC",
     extra="fontStyle=1;")
# ---- 4 · output --------------------------------------------------------------------------------------------
side_node("n15", 1270, 330, 290, 64, "Build report\n(report.md, report.json)", "clipboard", GREEN)
side_node("n16", 1270, 418, 290, 56, "Read report → .md file", "file", GREEN)
side_node("n17", 1270, 498, 290, 56, "Upload to Drive /results", "upload", GREEN)
side_node("n18", 1270, 578, 290, 56, "Notify by e-mail (Gmail)", "mail", GREEN)

# ---- step numbers (the n8n nodes, in order) ------------------------------------------------------------------
for i, (cid, x, y, c) in enumerate([("n1", 40, 75, GRAY), ("n2", 225, 75, GRAY), ("n3", 400, 75, GRAY),
                                    ("n4", 630, 75, BLUE), ("n5", 880, 75, BLUE), ("n6", 1240, 75, BLUE),
                                    ("n7", 40, 345, ORANGE), ("n8", 240, 345, ORANGE), ("n9", 440, 345, ORANGE),
                                    ("n10", 640, 345, ORANGE)], start=1):
    badge(cid + "b", x - 9, y - 9, str(i), c)

# ---- edges ---------------------------------------------------------------------------------------------------
edge("e1", "n1", "n2"); edge("e2", "n2", "n3"); edge("e3", "n3", "n4", "CVE id")
edge("e4", "n4", "n5"); edge("e5", "n5", "n6")
edge("e6", "n4", "n7", "advisory", pts=[(740, 252), (127, 252)], exit=(0.5, 1), entry=(0.5, 0), color=BLUE)
edge("e7", "n6", "n9", "repair brief", pts=[(1400, 262), (527, 262)], exit=(0.5, 1), entry=(0.5, 0), color=BLUE)
edge("e8", "n7", "n8"); edge("e9", "n8", "n9"); edge("e10", "n9", "n10"); edge("e11", "n10", "n11")
edge("e12", "n11", "n12", "yes", color=GREEN, width=2.2)
edge("e13", "n11", "n13", "no", pts=[(930, 572)], color=ORANGE, exit=(0.5, 1), entry=(1, 0.5), width=2.2)
edge("e14", "n13", "n10", "", color=ORANGE, exit=(0.5, 0), entry=(0.5, 1), width=2.2)
edge("e15", "n13", "n14", "still failing after 2", color=GRAY, dashed=True, pts=[(735, 648), (1115, 648)],
     exit=(0.5, 1), entry=(0.5, 1))
edge("e16", "n12", "n15", "", color=GREEN, exit=(1, 0.5), entry=(0, 0.5), width=2.2)
edge("e17", "n14", "n15", "", color=GRAY, pts=[(1232, 572), (1232, 362)], exit=(1, 0.5), entry=(0, 0.5))
edge("e18", "n15", "n16", color=GREEN); edge("e19", "n16", "n17", color=GREEN); edge("e20", "n17", "n18", color=GREEN)

# ---- notes -----------------------------------------------------------------------------------------------------
NOTE = ("rounded=1;arcSize=14;whiteSpace=wrap;html=0;fillColor=#FFFFFF;strokeColor=#9E9E9E;dashed=1;align=left;"
        "spacingLeft=52;fontFamily=Helvetica;fontSize=13;fontColor=#333333;fontStyle=2;")
cells.append(("t1", "The official Vul4Py oracle only scores the final patch for research;\nthe model never sees it, "
              "and outside the benchmark it does not exist.", NOTE, 20, 710, 600, 58))
cells.append(("t1i", "", icon_style("shield", "#5F5F5F"), 34, 724, 30, 30))
cells.append(("t2", "One run per case (run id); steps that run tests share a lock.\nAll calls over HTTPS; n8n reached "
              "only through an SSH tunnel.", NOTE, 650, 710, 600, 58))
cells.append(("t2i", "", icon_style("lock", "#5F5F5F"), 664, 724, 30, 30))


def cell_xml(c):
    cid, val, st, x, y, w, h = c
    v = escape(val, {"\n": "&#xa;", '"': "&quot;"})
    return (f'<mxCell id="{cid}" value="{v}" style="{st}" vertex="1" parent="1">'
            f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')


def edge_xml(e):
    eid, val, st, s, t, pts = e
    p = "".join(f'<mxPoint x="{x}" y="{y}"/>' for x, y in pts)
    arr = f'<Array as="points">{p}</Array>' if pts else ""
    return (f'<mxCell id="{eid}" value="{escape(val)}" style="{st}" edge="1" parent="1" source="{s}" target="{t}">'
            f'<mxGeometry relative="1" as="geometry">{arr}</mxGeometry></mxCell>')


# lanes first, then edges, then cards and icons, so arrows run under the cards and over the lanes
lanes = [c for c in cells if c[0].startswith("L")]
rest = [c for c in cells if not c[0].startswith("L")]
model = ('<mxGraphModel dx="1600" dy="790" grid="1" gridSize="10" guides="1" page="1" pageWidth="1600" '
         'pageHeight="790" background="#FFFFFF"><root><mxCell id="0"/><mxCell id="1" parent="0"/>'
         + "".join(cell_xml(c) for c in lanes) + "".join(edge_xml(e) for e in edges)
         + "".join(cell_xml(c) for c in rest) + "</root></mxGraphModel>")
mxfile = (f'<mxfile host="app.diagrams.net" agent="make_n8n_drawio.py" version="24.7.17">'
          f'<diagram id="n8n-mode-c" name="n8n workflow of Mode C">{model}</diagram></mxfile>')
open(OUT, "w", encoding="utf-8").write(mxfile)
open(OUT + ".model.xml", "w", encoding="utf-8").write(model)
print("wrote", OUT)
