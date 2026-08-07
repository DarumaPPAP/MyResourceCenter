from __future__ import annotations

from dataclasses import dataclass, field
from html import escape
from pathlib import Path
import math
import re
import unicodedata
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
IMAGE_DIR = ROOT / "sources" / "markdown" / "images"
CANVAS_W = 1600
CANVAS_H = 900
MARKER_RE = re.compile(r"knowledge-figure-design type:\s*(.+?)\s*-->")
V2_MARKER = "knowledge-figure-design generation: full-redesign-v2"

# The previous migration attached a diagram type without always changing the
# structure. These overrides correct cases where the content clearly calls for
# another visual grammar.
TYPE_OVERRIDES = {
    "relink_battle__companion_ai_ja.svg": "Architecture",
}

@dataclass
class TextItem:
    text: str
    x: float
    y: float
    cls: str = ""

@dataclass
class Node:
    title: str
    lines: list[str] = field(default_factory=list)
    metric: str | None = None

@dataclass
class FigureModel:
    path: Path
    figure_type: str
    title: str
    subtitle: str
    nodes: list[Node]
    footer: str


def visual_units(text: str) -> float:
    units = 0.0
    for ch in text:
        if ch.isspace():
            units += 0.5
        elif unicodedata.east_asian_width(ch) in {"W", "F", "A"}:
            units += 2.0
        elif ch in "ilI1|.,:;'`":
            units += 0.55
        elif ch in "MW@#%&":
            units += 1.35
        else:
            units += 1.0
    return units


def wrap_text(text: str, max_units: float, max_lines: int = 4) -> list[str]:
    text = " ".join(text.split())
    if not text:
        return []
    out: list[str] = []
    current = ""
    for token in re.split(r"(\s+|(?<=[、。・/→＋+,:：]))", text):
        if not token:
            continue
        candidate = current + token
        if current and visual_units(candidate) > max_units:
            out.append(current.strip())
            current = token.lstrip()
        elif not current and visual_units(token) > max_units:
            chunk = ""
            for ch in token:
                if chunk and visual_units(chunk + ch) > max_units:
                    out.append(chunk)
                    chunk = ch
                    if len(out) >= max_lines:
                        break
                else:
                    chunk += ch
            current = chunk
        else:
            current = candidate
        if len(out) >= max_lines:
            break
    if current and len(out) < max_lines:
        out.append(current.strip())
    if len(out) > max_lines:
        out = out[:max_lines]
    return out


def parse_float(value: str | None, default: float = 0.0) -> float:
    if value is None:
        return default
    m = re.match(r"[-+]?\d+(?:\.\d+)?", value)
    return float(m.group(0)) if m else default


def local_name(tag: str) -> str:
    return tag.split("}")[-1]


def extract_model(path: Path) -> FigureModel:
    raw = path.read_text(encoding="utf-8")
    marker = MARKER_RE.search(raw)
    figure_type = TYPE_OVERRIDES.get(path.name, marker.group(1).strip() if marker else "High-Level")
    root = ET.fromstring(raw)

    texts: list[TextItem] = []
    rects: list[tuple[float, float, float, float]] = []
    for el in root.iter():
        name = local_name(el.tag)
        if name == "text":
            txt = "".join(el.itertext()).strip()
            if txt:
                texts.append(TextItem(txt, parse_float(el.get("x")), parse_float(el.get("y")), el.get("class", "")))
        elif name == "rect":
            x = parse_float(el.get("x")); y = parse_float(el.get("y"))
            w = parse_float(el.get("width")); h = parse_float(el.get("height"))
            if w >= 150 and h >= 60 and not (w >= 1500 and h >= 850):
                rects.append((x, y, w, h))

    title_item = next((t for t in texts if "title" in t.cls), texts[0] if texts else TextItem(path.stem, 0, 0))
    sub_item = next((t for t in texts if "sub" in t.cls), None)
    title = title_item.text
    subtitle = sub_item.text if sub_item else ""
    footer_candidates = [t for t in texts if t.y >= 790 and t.text not in {title, subtitle}]
    footer = footer_candidates[-1].text if footer_candidates else ""

    body_texts = [t for t in texts if t.text not in {title, subtitle, footer} and 150 <= t.y <= 780]

    # Top-level visual panels are large rectangles not substantially contained
    # by another large rectangle. Text is assigned to the smallest matching panel.
    panels = []
    for r in rects:
        x, y, w, h = r
        contained = False
        for o in rects:
            if o == r:
                continue
            ox, oy, ow, oh = o
            if ow * oh <= w * h:
                continue
            if x >= ox and y >= oy and x + w <= ox + ow and y + h <= oy + oh:
                if ow * oh < 3.5 * w * h:
                    contained = True
                    break
        if not contained and y >= 140:
            panels.append(r)

    node_groups: list[list[TextItem]] = []
    if panels:
        panels = sorted(panels, key=lambda r: (r[1], r[0]))
        for x, y, w, h in panels:
            group = [t for t in body_texts if x + 10 <= t.x <= x + w - 6 and y + 8 <= t.y <= y + h - 4]
            if group:
                node_groups.append(sorted(group, key=lambda t: (t.y, t.x)))

    if len(node_groups) < 2:
        # Fallback: cluster by horizontal anchor. This handles figures whose
        # geometry is mostly lines/shapes rather than card rectangles.
        anchors = sorted(body_texts, key=lambda t: t.x)
        buckets: list[list[TextItem]] = []
        for t in anchors:
            if not buckets or abs(t.x - sum(i.x for i in buckets[-1]) / len(buckets[-1])) > 170:
                buckets.append([t])
            else:
                buckets[-1].append(t)
        node_groups = [sorted(b, key=lambda t: (t.y, t.x)) for b in buckets if b]

    nodes: list[Node] = []
    seen = set()
    for group in node_groups:
        clean = []
        for item in group:
            if item.text in seen:
                continue
            seen.add(item.text)
            clean.append(item)
        if not clean:
            continue
        heading = next((i for i in clean if "h" in i.cls.split() or i.cls in {"h", "eyebrow"}), clean[0])
        metric_item = next((i for i in clean if "metric" in i.cls or "big" in i.cls), None)
        lines = [i.text for i in clean if i is not heading and i is not metric_item and i.text not in {title, subtitle, footer}]
        if not lines and metric_item is None and len(clean) > 1:
            lines = [i.text for i in clean[1:]]
        nodes.append(Node(heading.text, lines[:6], metric_item.text if metric_item else None))

    # If a visually dense figure produced too many tiny panels, retain the most
    # meaningful groups while preserving order. 6 nodes is the practical maximum
    # for a single 1600x900 Knowledge Figure.
    if len(nodes) > 6:
        scored = []
        for idx, n in enumerate(nodes):
            score = len(n.lines) * 2 + (3 if n.metric else 0) + visual_units(n.title) / 20
            scored.append((score, idx, n))
        keep_indices = sorted(idx for _, idx, _ in sorted(scored, reverse=True)[:6])
        nodes = [nodes[i] for i in keep_indices]

    if not nodes:
        nodes = [Node("要点", [t.text for t in body_texts[:5]])]

    return FigureModel(path, figure_type, title, subtitle, nodes, footer)


def svg_header(model: FigureModel, eyebrow: str) -> list[str]:
    title_lines = wrap_text(model.title, 64, 2)
    subtitle_lines = wrap_text(model.subtitle, 108, 2) if model.subtitle else []
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{CANVAS_W}" height="{CANVAS_H}" viewBox="0 0 {CANVAS_W} {CANVAS_H}">',
        f'<!-- knowledge-figure-design type: {escape(model.figure_type)} -->',
        f'<!-- {V2_MARKER} -->',
        '<rect width="1600" height="900" fill="#111318"/>',
        '<style>text{font-family:Inter,\'Noto Sans JP\',\'Yu Gothic UI\',\'Yu Gothic\',Meiryo,sans-serif;fill:#f4f6f8}.eyebrow{font-size:15px;font-weight:700;letter-spacing:2px;fill:#778190}.title{font-size:38px;font-weight:700}.sub{font-size:19px;fill:#a8b0bd}.h{font-size:23px;font-weight:700}.body{font-size:17px}.small{font-size:15px;fill:#a8b0bd}.metric{font-size:30px;font-weight:800;fill:#ff8a3d}.mono{font-family:SFMono-Regular,Consolas,\'Liberation Mono\',monospace}.node{fill:#181c23;stroke:#343c49;stroke-width:2}.node2{fill:#202631;stroke:#343c49;stroke-width:2}.focal{fill:#2b211a;stroke:#ff8a3d;stroke-width:3}.edge{fill:none;stroke:#a8b0bd;stroke-width:3}.primary{fill:none;stroke:#ff8a3d;stroke-width:4}.guide{fill:none;stroke:#343c49;stroke-width:2}.axis{stroke:#778190;stroke-width:2}</style>',
        '<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10Z" fill="#a8b0bd"/></marker><marker id="arrA" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10Z" fill="#ff8a3d"/></marker></defs>',
        f'<text x="72" y="54" class="eyebrow">{escape(eyebrow)}</text>',
    ]
    y = 100
    for i, line in enumerate(title_lines):
        lines.append(f'<text x="72" y="{y + i * 46}" class="title" data-bounds="strict">{escape(line)}</text>')
    sub_y = y + len(title_lines) * 46 + 8
    for i, line in enumerate(subtitle_lines):
        lines.append(f'<text x="72" y="{sub_y + i * 28}" class="sub" data-bounds="strict">{escape(line)}</text>')
    return lines


def footer(model: FigureModel) -> list[str]:
    text = model.footer or "原資料の技術内容を基に日本語で再構成"
    wrapped = wrap_text(text, 130, 2)
    out = []
    y = 846 if len(wrapped) == 1 else 826
    for i, line in enumerate(wrapped):
        out.append(f'<text x="72" y="{y + i * 24}" class="small" data-bounds="strict">{escape(line)}</text>')
    return out


def text_block(x: float, y: float, w: float, h: float, node: Node, *, focal: bool = False, title_prefix: str = "") -> list[str]:
    pad = 26
    max_units = max(18, (w - pad * 2) / 10.2)
    title_lines = wrap_text((title_prefix + node.title).strip(), max_units, 2)
    body_lines: list[str] = []
    for src in node.lines:
        body_lines.extend(wrap_text(src, max_units + 4, 2))
    body_lines = body_lines[:5]
    metric_lines = wrap_text(node.metric, max_units, 1) if node.metric else []
    inner_y = y + 34
    out = [f'<g data-fit="text" data-box="{x+pad},{y+18},{w-pad*2},{h-36}">']
    for line in title_lines:
        out.append(f'<text x="{x+pad}" y="{inner_y}" class="h">{escape(line)}</text>')
        inner_y += 29
    if metric_lines:
        inner_y += 8
        out.append(f'<text x="{x+pad}" y="{inner_y+20}" class="metric">{escape(metric_lines[0])}</text>')
        inner_y += 54
    else:
        inner_y += 8
    for line in body_lines:
        out.append(f'<text x="{x+pad}" y="{inner_y}" class="body">{escape(line)}</text>')
        inner_y += 25
    out.append('</g>')
    return out


def render_process(model: FigureModel) -> str:
    nodes = model.nodes[:6]
    lines = svg_header(model, "PROCESS")
    top = 240
    if len(nodes) <= 4:
        gap = 28
        w = (1456 - gap * (len(nodes)-1)) / len(nodes)
        h = 390
        xs = [72 + i * (w + gap) for i in range(len(nodes))]
        for i in range(len(nodes)-1):
            x1 = xs[i] + w; x2 = xs[i+1]
            lines.append(f'<path d="M {x1:.0f} 435 H {x2:.0f}" class="edge" marker-end="url(#arr)"/>')
        for i, (x, n) in enumerate(zip(xs, nodes), 1):
            cls = "focal" if i == len(nodes) else "node"
            lines.append(f'<rect x="{x:.0f}" y="{top}" width="{w:.0f}" height="{h}" rx="8" class="{cls}" data-bounds="strict"/>')
            lines.append(f'<text x="{x+24:.0f}" y="{top+34}" class="eyebrow">STEP {i:02}</text>')
            lines.extend(text_block(x, top+30, w, h-34, n))
    else:
        w, h, gapx, gapy = 430, 220, 84, 70
        coords = [(72,235),(586,235),(1100,235),(1100,525),(586,525),(72,525)]
        for i in range(len(nodes)-1):
            x1,y1=coords[i]; x2,y2=coords[i+1]
            if y1 == y2:
                sx = x1+w if x2>x1 else x1; ex = x2 if x2>x1 else x2+w
                lines.append(f'<path d="M {sx} {y1+h/2:.0f} H {ex}" class="edge" marker-end="url(#arr)"/>')
            else:
                sx=x1+w/2; sy=y1+h; ex=x2+w/2; ey=y2
                lines.append(f'<path d="M {sx:.0f} {sy} V {ey}" class="edge" marker-end="url(#arr)"/>')
        for i,(n,(x,y)) in enumerate(zip(nodes,coords),1):
            lines.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" class="node" data-bounds="strict"/>')
            lines.append(f'<text x="{x+24}" y="{y+32}" class="eyebrow">STEP {i:02}</text>')
            lines.extend(text_block(x,y+28,w,h-28,n))
    lines += footer(model) + ['</svg>']
    return "\n".join(lines)


def render_architecture(model: FigureModel) -> str:
    nodes = model.nodes[:6]
    lines = svg_header(model, "ARCHITECTURE")
    hub_idx = next((i for i,n in enumerate(nodes) if n.metric), min(1, len(nodes)-1))
    hub = nodes[hub_idx]
    others = [n for i,n in enumerate(nodes) if i != hub_idx]
    hx, hy, hw, hh = 580, 330, 440, 230
    positions = [(72,250,360,190),(1168,250,360,190),(72,560,360,190),(1168,560,360,190),(620,620,360,150)]
    for x,y,w,h in positions[:len(others)]:
        cx=x+w/2; cy=y+h/2; hcx=hx+hw/2; hcy=hy+hh/2
        if cx < hcx: sx=x+w; ex=hx; sy=cy; ey=hcy
        elif cx > hcx: sx=x; ex=hx+hw; sy=cy; ey=hcy
        else: sx=cx; ex=hcx; sy=y; ey=hy+hh
        if abs(sy-ey)<5:
            d=f'M {sx:.0f} {sy:.0f} H {ex:.0f}'
        else:
            mid=(sx+ex)/2
            d=f'M {sx:.0f} {sy:.0f} H {mid:.0f} V {ey:.0f} H {ex:.0f}'
        lines.append(f'<path d="{d}" class="edge" marker-end="url(#arr)"/>')
    lines.append(f'<rect x="{hx}" y="{hy}" width="{hw}" height="{hh}" rx="8" class="focal" data-bounds="strict"/>')
    lines.append(f'<text x="{hx+26}" y="{hy+36}" class="eyebrow">CORE</text>')
    lines.extend(text_block(hx,hy+26,hw,hh-26,hub))
    for n,(x,y,w,h) in zip(others,positions):
        lines.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" class="node" data-bounds="strict"/>')
        lines.extend(text_block(x,y,w,h,n))
    lines += footer(model) + ['</svg>']
    return "\n".join(lines)


def render_data_flow(model: FigureModel) -> str:
    nodes=model.nodes[:6]
    lines=svg_header(model,"DATA FLOW")
    y=320; gap=34; w=(1456-gap*(len(nodes)-1))/len(nodes); h=300
    xs=[72+i*(w+gap) for i in range(len(nodes))]
    for i in range(len(nodes)-1):
        lines.append(f'<path d="M {xs[i]+w:.0f} {y+h/2:.0f} H {xs[i+1]:.0f}" class="primary" marker-end="url(#arrA)"/>')
        lines.append(f'<text x="{(xs[i]+w+xs[i+1])/2-18:.0f}" y="{y+h/2-16:.0f}" class="small">data</text>')
    for i,(x,n) in enumerate(zip(xs,nodes)):
        cls="focal" if i==len(nodes)-1 else "node"
        lines.append(f'<rect x="{x:.0f}" y="{y}" width="{w:.0f}" height="{h}" rx="8" class="{cls}" data-bounds="strict"/>')
        lines.append(f'<text x="{x+22:.0f}" y="{y+34}" class="eyebrow">{("OUTPUT" if i==len(nodes)-1 else "STAGE")}</text>')
        lines.extend(text_block(x,y+26,w,h-26,n))
    lines += footer(model)+['</svg>']
    return "\n".join(lines)


def numeric_value(text: str) -> float | None:
    m=re.search(r"(?<![A-Za-z])(-?\d+(?:\.\d+)?)\s*(ms|MB|GB|%|fps|draw calls?|slices?|x|×)?", text, re.I)
    if not m:
        return None
    try: return float(m.group(1))
    except ValueError: return None


def render_bar_chart(model: FigureModel) -> str:
    nodes=model.nodes[:6]
    entries=[]
    for n in nodes:
        candidates=([n.metric] if n.metric else [])+n.lines+[n.title]
        val=None; val_text=""
        for c in candidates:
            if not c: continue
            v=numeric_value(c)
            if v is not None:
                val=v; val_text=c; break
        entries.append((n,val,val_text))
    numeric=[v for _,v,_ in entries if v is not None]
    lines=svg_header(model,"BAR CHART" if len(numeric)>=2 else "COMPARISON")
    if len(numeric)>=2:
        maxv=max(numeric) or 1
        chart_x,chart_y,chart_w=470,260,930
        row_h=70
        lines.append(f'<line x1="{chart_x}" y1="{chart_y-20}" x2="{chart_x}" y2="{chart_y+row_h*len(entries)}" class="axis"/>')
        for i,(n,v,val_text) in enumerate(entries):
            y=chart_y+i*row_h
            label=wrap_text(n.title,34,1)[0]
            lines.append(f'<text x="72" y="{y+30}" class="body" data-bounds="strict">{escape(label)}</text>')
            if v is not None:
                bw=max(18,chart_w*(v/maxv))
                cls="#ff8a3d" if v==maxv else "#a8b0bd"
                lines.append(f'<rect x="{chart_x}" y="{y+7}" width="{bw:.0f}" height="32" rx="4" fill="{cls}" data-bounds="strict"/>')
                metric=wrap_text(val_text,30,1)[0]
                tx=min(chart_x+bw+14,1480)
                lines.append(f'<text x="{tx:.0f}" y="{y+31}" class="small" data-bounds="strict">{escape(metric)}</text>')
            else:
                lines.append(f'<text x="{chart_x+16}" y="{y+30}" class="small" data-bounds="strict">{escape(" / ".join(n.lines[:2]))}</text>')
    else:
        gap=32; w=(1456-gap*(len(nodes)-1))/len(nodes); y=290; h=350
        for i,n in enumerate(nodes):
            x=72+i*(w+gap); cls="focal" if i==len(nodes)-1 else "node"
            lines.append(f'<rect x="{x:.0f}" y="{y}" width="{w:.0f}" height="{h}" rx="8" class="{cls}" data-bounds="strict"/>')
            lines.extend(text_block(x,y,w,h,n))
    lines+=footer(model)+['</svg>']
    return "\n".join(lines)


def render_tree(model: FigureModel) -> str:
    nodes=model.nodes[:6]
    lines=svg_header(model,"TREE")
    root=nodes[0]; children=nodes[1:] or [Node("詳細",[])]
    rx,ry,rw,rh=560,230,480,170
    lines.append(f'<rect x="{rx}" y="{ry}" width="{rw}" height="{rh}" rx="8" class="focal" data-bounds="strict"/>')
    lines.extend(text_block(rx,ry,rw,rh,root))
    gap=24; cw=(1456-gap*(len(children)-1))/len(children); cy=540; ch=200
    for i,c in enumerate(children):
        cx=72+i*(cw+gap)
        mid=cx+cw/2
        lines.append(f'<path d="M {rx+rw/2:.0f} {ry+rh} V 470 H {mid:.0f} V {cy}" class="edge" marker-end="url(#arr)"/>')
        lines.append(f'<rect x="{cx:.0f}" y="{cy}" width="{cw:.0f}" height="{ch}" rx="8" class="node" data-bounds="strict"/>')
        lines.extend(text_block(cx,cy,cw,ch,c))
    lines+=footer(model)+['</svg>']
    return "\n".join(lines)


def render_layers(model: FigureModel) -> str:
    nodes=model.nodes[:6]
    lines=svg_header(model,"LAYER STACK")
    x=220; w=1160; top=230; gap=18; h=(510-gap*(len(nodes)-1))/len(nodes)
    for i,n in enumerate(nodes):
        y=top+i*(h+gap); cls="focal" if i==0 else "node"
        lines.append(f'<rect x="{x}" y="{y:.0f}" width="{w}" height="{h:.0f}" rx="8" class="{cls}" data-bounds="strict"/>')
        lines.append(f'<text x="{x+26}" y="{y+34:.0f}" class="eyebrow">LAYER {i+1:02}</text>')
        title=wrap_text(n.title,44,1)[0]
        lines.append(f'<text x="{x+190}" y="{y+36:.0f}" class="h" data-bounds="strict">{escape(title)}</text>')
        detail=wrap_text(" / ".join(([n.metric] if n.metric else [])+n.lines[:2]),72,1)
        if detail:
            lines.append(f'<text x="{x+190}" y="{y+68:.0f}" class="small" data-bounds="strict">{escape(detail[0])}</text>')
    lines+=footer(model)+['</svg>']
    return "\n".join(lines)


def render_org(model: FigureModel) -> str:
    nodes=model.nodes[:6]
    lines=svg_header(model,"ORG / RESPONSIBILITY")
    root=nodes[0]; children=nodes[1:] or [Node("Support",[])]
    rx,ry,rw,rh=550,225,500,165
    lines.append(f'<rect x="{rx}" y="{ry}" width="{rw}" height="{rh}" rx="8" class="focal" data-bounds="strict"/>')
    lines.extend(text_block(rx,ry,rw,rh,root))
    gap=24; cw=(1456-gap*(len(children)-1))/len(children); cy=535; ch=205
    for i,n in enumerate(children):
        x=72+i*(cw+gap); mid=x+cw/2
        lines.append(f'<path d="M 800 {ry+rh} V 470 H {mid:.0f} V {cy}" class="edge" marker-end="url(#arr)"/>')
        lines.append(f'<rect x="{x:.0f}" y="{cy}" width="{cw:.0f}" height="{ch}" rx="8" class="node" data-bounds="strict"/>')
        lines.extend(text_block(x,cy,cw,ch,n))
    lines+=footer(model)+['</svg>']
    return "\n".join(lines)


def render_sequence(model: FigureModel) -> str:
    nodes=model.nodes[:6]
    lines=svg_header(model,"SEQUENCE")
    gap=30; w=(1456-gap*(len(nodes)-1))/len(nodes); top=240; head_h=100; bottom=745
    xs=[]
    for i,n in enumerate(nodes):
        x=72+i*(w+gap); xs.append(x+w/2)
        lines.append(f'<rect x="{x:.0f}" y="{top}" width="{w:.0f}" height="{head_h}" rx="8" class="node" data-bounds="strict"/>')
        title=wrap_text(n.title,(w-36)/10,2)
        yy=top+40
        for line in title:
            lines.append(f'<text x="{x+18:.0f}" y="{yy}" class="h" data-bounds="strict">{escape(line)}</text>'); yy+=27
        lines.append(f'<line x1="{x+w/2:.0f}" y1="{top+head_h}" x2="{x+w/2:.0f}" y2="{bottom}" stroke="#778190" stroke-width="2" stroke-dasharray="8 8"/>')
    for i in range(len(nodes)-1):
        y=405+i*64
        lines.append(f'<path d="M {xs[i]:.0f} {y} H {xs[i+1]:.0f}" class="edge" marker-end="url(#arr)"/>')
        payload=nodes[i].lines[0] if nodes[i].lines else nodes[i].title
        lab=wrap_text(payload,35,1)[0]
        lines.append(f'<text x="{(xs[i]+xs[i+1])/2-90:.0f}" y="{y-12}" class="small" data-bounds="strict">{escape(lab)}</text>')
    lines+=footer(model)+['</svg>']
    return "\n".join(lines)


def render_flowchart(model: FigureModel) -> str:
    nodes=model.nodes[:6]
    lines=svg_header(model,"FLOWCHART")
    cx=800; y=225
    for i,n in enumerate(nodes):
        if i>0:
            lines.append(f'<path d="M {cx} {y-44} V {y-10}" class="edge" marker-end="url(#arr)"/>')
        if i==1 and len(nodes)>=3:
            w,h=420,140; x=cx-w/2
            pts=f'{cx},{y} {x+w},{y+70} {cx},{y+140} {x},{y+70}'
            lines.append(f'<polygon points="{pts}" fill="#2b211a" stroke="#ff8a3d" stroke-width="3" data-bounds="strict"/>')
            title=wrap_text(n.title,32,2); yy=y+58
            for line in title:
                lines.append(f'<text x="{cx}" y="{yy}" class="h" text-anchor="middle" data-bounds="strict">{escape(line)}</text>'); yy+=26
            y+=200
        else:
            w,h=560,125; x=cx-w/2
            lines.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" class="node" data-bounds="strict"/>')
            lines.extend(text_block(x,y,w,h,n)); y+=185
    lines+=footer(model)+['</svg>']
    return "\n".join(lines)


def render_quadrant(model: FigureModel) -> str:
    nodes=model.nodes[:4]
    lines=svg_header(model,"QUADRANT")
    x,y,w,h=250,245,1100,500
    lines.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="#181c23" stroke="#343c49" stroke-width="2" data-bounds="strict"/>')
    lines.append(f'<line x1="{x+w/2}" y1="{y}" x2="{x+w/2}" y2="{y+h}" class="axis"/><line x1="{x}" y1="{y+h/2}" x2="{x+w}" y2="{y+h/2}" class="axis"/>')
    cells=[(x,y),(x+w/2,y),(x,y+h/2),(x+w/2,y+h/2)]
    for n,(cx,cy) in zip(nodes,cells):
        lines.extend(text_block(cx+8,cy+8,w/2-16,h/2-16,n))
    lines+=footer(model)+['</svg>']
    return "\n".join(lines)


def render_radar(model: FigureModel) -> str:
    nodes=model.nodes[:6]
    lines=svg_header(model,"RADAR / AXES")
    cx,cy,r=800,500,230
    count=max(3,len(nodes))
    points=[]
    for i in range(count):
        a=-math.pi/2+2*math.pi*i/count
        points.append((cx+r*math.cos(a),cy+r*math.sin(a)))
    lines.append(f'<polygon points="{" ".join(f"{x:.0f},{y:.0f}" for x,y in points)}" fill="#181c23" stroke="#343c49" stroke-width="2" data-bounds="strict"/>')
    for i,(x,y) in enumerate(points):
        lines.append(f'<line x1="{cx}" y1="{cy}" x2="{x:.0f}" y2="{y:.0f}" class="axis"/>')
        if i < len(nodes):
            n=nodes[i]
            lx=cx+(r+85)*math.cos(-math.pi/2+2*math.pi*i/count)
            ly=cy+(r+65)*math.sin(-math.pi/2+2*math.pi*i/count)
            anchor="middle"
            label=wrap_text(n.title,24,2)
            yy=ly
            for line in label:
                lines.append(f'<text x="{lx:.0f}" y="{yy:.0f}" class="h" text-anchor="{anchor}" data-bounds="strict">{escape(line)}</text>'); yy+=27
    lines.append(f'<circle cx="{cx}" cy="{cy}" r="55" fill="#2b211a" stroke="#ff8a3d" stroke-width="3" data-bounds="strict"/>')
    lines.append(f'<text x="{cx}" y="{cy+6}" class="eyebrow" text-anchor="middle">BALANCE</text>')
    lines+=footer(model)+['</svg>']
    return "\n".join(lines)


def render_timeline(model: FigureModel) -> str:
    nodes=model.nodes[:6]
    lines=svg_header(model,"TIMELINE")
    y=490; x0=120; x1=1480
    lines.append(f'<line x1="{x0}" y1="{y}" x2="{x1}" y2="{y}" class="primary"/>')
    step=(x1-x0)/(max(1,len(nodes)-1))
    for i,n in enumerate(nodes):
        x=x0+i*step; up=i%2==0
        lines.append(f'<circle cx="{x:.0f}" cy="{y}" r="12" fill="#ff8a3d"/>')
        by=245 if up else 545
        bh=175
        lines.append(f'<path d="M {x:.0f} {y} V {by+bh if up else by}" class="guide"/>')
        bw=240; bx=max(72,min(1288,x-bw/2))
        lines.append(f'<rect x="{bx:.0f}" y="{by}" width="{bw}" height="{bh}" rx="8" class="node" data-bounds="strict"/>')
        lines.extend(text_block(bx,by,bw,bh,n))
    lines+=footer(model)+['</svg>']
    return "\n".join(lines)


def render_context(model: FigureModel, eyebrow: str) -> str:
    # High-Level / IT current-state / generic system map.
    nodes=model.nodes[:6]
    lines=svg_header(model,eyebrow)
    gap=28; cols=3; w=(1456-gap*2)/3; h=205
    coords=[]
    for i in range(len(nodes)):
        row=i//3; col=i%3; coords.append((72+col*(w+gap),260+row*260))
    for i in range(len(nodes)-1):
        x,y=coords[i]; nx,ny=coords[i+1]
        if y==ny:
            lines.append(f'<path d="M {x+w:.0f} {y+h/2:.0f} H {nx:.0f}" class="edge" marker-end="url(#arr)"/>')
    for i,(n,(x,y)) in enumerate(zip(nodes,coords)):
        cls="focal" if i==0 else "node"
        lines.append(f'<rect x="{x:.0f}" y="{y}" width="{w:.0f}" height="{h}" rx="8" class="{cls}" data-bounds="strict"/>')
        lines.extend(text_block(x,y,w,h,n))
    lines+=footer(model)+['</svg>']
    return "\n".join(lines)


def render(model: FigureModel) -> str:
    t=model.figure_type
    if t in {"Process"}: return render_process(model)
    if t in {"Architecture"}: return render_architecture(model)
    if t in {"Data flow","DP integration","ER / data model","Medallion","DP security matrix"}: return render_data_flow(model)
    if t in {"Bar chart","Line chart","Scatter plot"}: return render_bar_chart(model)
    if t in {"Tree"}: return render_tree(model)
    if t in {"Layer stack","Pyramid / funnel","Nested"}: return render_layers(model)
    if t in {"Org chart"}: return render_org(model)
    if t in {"Sequence"}: return render_sequence(model)
    if t in {"Flowchart","State machine"}: return render_flowchart(model)
    if t in {"Quadrant","Venn"}: return render_quadrant(model)
    if t in {"Radar / Spider"}: return render_radar(model)
    if t in {"Timeline","Gantt","Loop / flywheel"}: return render_timeline(model)
    return render_context(model, "SYSTEM MAP" if t=="High-Level" else "CURRENT STATE")


def main() -> int:
    files=sorted(IMAGE_DIR.glob("*_ja.svg"))
    if not files:
        print("No localized SVGs found")
        return 1
    changed=0
    counts={}
    for path in files:
        raw=path.read_text(encoding="utf-8")
        if V2_MARKER in raw:
            continue
        model=extract_model(path)
        output=render(model)
        path.write_text(output+"\n",encoding="utf-8")
        changed+=1
        counts[model.figure_type]=counts.get(model.figure_type,0)+1
    print(f"Full-redesigned {changed} Knowledge Figures (target total: {len(files)})")
    for k in sorted(counts): print(f"- {k}: {counts[k]}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
