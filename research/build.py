#!/usr/bin/env python3
"""Generate research-style pages (shadcn look + Excalidraw sketches) for 20 agent systems.
Reads systems.json, writes index.html hub + pages/<slug>.html
"""
import json, html, os, sys, math

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "systems.json")
OUT = os.path.join(HERE)
PAGES = os.path.join(OUT, "pages")

PALETTE = [
    ("#13293d", "#4dabf7"), ("#3a2410", "#ffa94d"), ("#122e1c", "#69db7c"),
    ("#251539", "#b197fc"), ("#381418", "#ff8787"), ("#0d2b26", "#63e6be"),
    ("#332b12", "#ffd43b"), ("#26262b", "#a1a1aa"),
]

def e(s):
    return html.escape(str(s), quote=True)

def sketch_defs(p):
    return f'''<defs>
<filter id="rough-{p}" x="-5%" y="-5%" width="110%" height="110%">
<feTurbulence type="fractalNoise" baseFrequency="0.015" numOctaves="2" seed="7" result="n"/>
<feDisplacementMap in="SourceGraphic" in2="n" scale="3.2"/>
</filter>
<marker id="arr-{p}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
<path d="M0,0 L10,5 L0,10 z" fill="#9aa0a8"/>
</marker>
</defs>'''

def node(p, x, y, w, h, label, sub="", idx=0, fontsize=21):
    fill, stroke = PALETTE[idx % len(PALETTE)]
    lines = label.split("\n")
    tys = []
    total = len(lines) + (1 if sub else 0)
    sy = y + h/2 - (total-1)*13 + 7
    for i, ln in enumerate(lines):
        tys.append((ln, sy + i*26, "#eceef2", fontsize, 700))
    if sub:
        tys.append((sub, sy + (len(lines))*26, "#a8adb3", 15, 500))
    texts = "".join(
        f'<text x="{x+w/2:.0f}" y="{ty:.0f}" text-anchor="middle" font-family="Comic Sans MS, Comic Neue, cursive" font-size="{fs}" font-weight="{fw}" fill="{col}">{e(t)}</text>'
        for t, ty, col, fs, fw in tys)
    return (f'<g filter="url(#rough-{p})"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="2.4"/></g>{texts}')

def arrow(p, x1, y1, x2, y2, label="", bend=18, color="#9aa0a8"):
    mx, my = (x1+x2)/2, (y1+y2)/2 - bend
    lab = ""
    if label:
        lab = (f'<text x="{mx:.0f}" y="{my-6:.0f}" text-anchor="middle" font-family="Comic Sans MS, Comic Neue, cursive" '
               f'font-size="16" fill="#868e96">{e(label)}</text>')
    return (f'<path d="M{x1:.0f},{y1:.0f} Q{mx:.0f},{my:.0f} {x2:.0f},{y2:.0f}" fill="none" '
            f'stroke="{color}" stroke-width="2.2" marker-end="url(#arr-{p})" filter="url(#rough-{p})"/>{lab}')

def diagram_loop(s, p="d1"):
    nodes, center = s["nodes"], s.get("center", "agent")
    W, H = 880, 560
    cx, cy, rx, ry = 440, 280, 300, 185
    n = len(nodes)
    pts = []
    for i in range(n):
        a = -math.pi/2 + i * 2*math.pi/n
        pts.append((cx + rx*math.cos(a), cy + ry*math.sin(a)))
    bw, bh = 190, 76
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Loop diagram for {e(s["title"])}">{sketch_defs(p)}']
    # arrows between consecutive (curved along ellipse)
    for i in range(n):
        x1, y1 = pts[i]; x2, y2 = pts[(i+1) % n]
        # shrink toward node edges approx
        out.append(arrow(p, x1, y1, x2, y2, bend=6))
    # centre
    out.append(node(p, cx-105, cy-52, 210, 104, center, s.get("centerSub", ""), idx=7, fontsize=24))
    for i, (x, y) in enumerate(pts):
        lab = nodes[i]["label"] if isinstance(nodes[i], dict) else nodes[i]
        sub = nodes[i].get("sub", "") if isinstance(nodes[i], dict) else ""
        out.append(f'<g filter="url(#rough-{p})"><circle cx="{x:.0f}" cy="{y:.0f}" r="6" fill="#212529"/></g>')
        out.append(node(p, x-bw/2, y-bh/2, bw, bh, lab, sub, idx=i))
    out.append("</svg>")
    return "".join(out)

def diagram_pipeline(s, p="d1"):
    stages, supports = s["nodes"], s.get("supports", [])
    W = 920
    bw, bh = 168, 92
    gap = (W - len(stages)*bw) / (len(stages)+1)
    y1 = 90
    H = 430 if supports else 300
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Pipeline diagram for {e(s["title"])}">{sketch_defs(p)}']
    xs = [gap + i*(bw+gap) for i in range(len(stages))]
    for i, st in enumerate(stages):
        lab = st["label"] if isinstance(st, dict) else st
        sub = st.get("sub", "") if isinstance(st, dict) else ""
        out.append(node(p, xs[i], y1, bw, bh, lab, sub, idx=i, fontsize=20))
        if i < len(stages)-1:
            out.append(arrow(p, xs[i]+bw+2, y1+bh/2, xs[i+1]-2, y1+bh/2, bend=10))
    if supports:
        sy = y1 + bh + 110
        sw = min(200, (W-2*gap)/len(supports) - 16)
        sgap = (W - len(supports)*sw) / (len(supports)+1)
        for i, sup in enumerate(supports):
            lab = sup["label"] if isinstance(sup, dict) else sup
            sub = sup.get("sub", "") if isinstance(sup, dict) else ""
            x = sgap + i*(sw+sgap)
            out.append(node(p, x, sy, sw, 78, lab, sub, idx=i+3, fontsize=19))
            tx = xs[min(i, len(xs)-1)] + bw/2
            out.append(arrow(p, tx, y1+bh+2, x+sw/2, sy-2, bend=14))
        out.append(f'<text x="{W/2:.0f}" y="{sy-14}" text-anchor="middle" font-family="Comic Sans MS, Comic Neue, cursive" font-size="19" fill="#868e96">supporting systems ↕</text>')
    out.append("</svg>")
    return "".join(out)

def diagram_swarm(s, p="d1"):
    agents, center = s["nodes"], s.get("center", "orchestrator")
    W, H = 880, 560
    cx, cy = 440, 280
    n = len(agents)
    rx, ry = 305, 195
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Swarm diagram for {e(s["title"])}">{sketch_defs(p)}']
    pts = []
    for i in range(n):
        a = -math.pi/2 + i * 2*math.pi/n
        pts.append((cx + rx*math.cos(a), cy + ry*math.sin(a)))
    for i, (x, y) in enumerate(pts):
        out.append(arrow(p, cx, cy, x, y, bend=12))
    out.append(node(p, cx-115, cy-56, 230, 112, center, s.get("centerSub", ""), idx=7, fontsize=25))
    bw, bh = 196, 82
    for i, (x, y) in enumerate(pts):
        lab = agents[i]["label"] if isinstance(agents[i], dict) else agents[i]
        sub = agents[i].get("sub", "") if isinstance(agents[i], dict) else ""
        out.append(node(p, x-bw/2, y-bh/2, bw, bh, lab, sub, idx=i))
    out.append("</svg>")
    return "".join(out)

def _wrap_px(text, max_w, fs):
    import re as _re
    if not text:
        return []
    max_chars = max(8, int(max_w / (fs * 0.54)))
    lines = []
    for part in str(text).split("\n"):
        part = part.strip()
        if not part:
            continue
        tokens = []
        for word in part.split():
            if len(word) <= max_chars:
                tokens.append(word)
                continue
            chunks = _re.findall(r'[^/\u00b7.-]+[/\u00b7.-]?', word) or [word]
            cur = ""
            for ch in chunks:
                if len(cur) + len(ch) <= max_chars:
                    cur += ch
                else:
                    if cur:
                        tokens.append(cur)
                    while len(ch) > max_chars:
                        tokens.append(ch[:max_chars])
                        ch = ch[max_chars:]
                    cur = ch
            if cur:
                tokens.append(cur)
        cur = ""
        for tok in tokens:
            if not cur:
                cur = tok
            elif len(cur) + 1 + len(tok) <= max_chars:
                cur += " " + tok
            else:
                lines.append(cur)
                cur = tok
        if cur:
            lines.append(cur)
    return lines

def _measure(title, detail, w, icon=True):
    text_w = w - (78 if icon else 30)
    _words = str(title).split()
    _longest = max((len(x) for x in _words), default=1)
    tfs = min(19, max(12, int(text_w / max(1, _longest * 0.54))))
    tlines = _wrap_px(title, text_w, tfs)
    while len(tlines) > 2 and tfs > 12:
        tfs -= 1
        tlines = _wrap_px(title, text_w, tfs)
    if len(tlines) > 2:
        tlines = tlines[:2]
        tlines[1] = tlines[1][:24] + "…"
    dfs = 15 if w >= 300 else 14 if w >= 210 else 13
    dlines = _wrap_px((detail or "").replace("\n", " "), w - 30, dfs)[:3]
    title_block = max(44, len(tlines) * 23)
    h = 14 + title_block + (6 + len(dlines) * 20 if dlines else 0) + 12
    return h, tlines, tfs, dlines, dfs

def node_box(p, x, y, w, title, detail, fill, stroke, icon=True, db=False):
    h, tlines, tfs, dlines, dfs = _measure(title, detail, w, icon)
    parts = []
    if db:
        parts.append(f'<g filter="url(#rough-{p})"><path d="M{x},{y+12} a{w/2:.0f},11 0 0,1 {w},0 a{w/2:.0f},11 0 0,1 -{w},0" fill="{fill}" stroke="{stroke}" stroke-width="2.3"/></g>')
        parts.append(f'<g filter="url(#rough-{p})"><rect x="{x}" y="{y+12}" width="{w}" height="{h-12}" fill="{fill}" stroke="{stroke}" stroke-width="2.3"/></g>')
        parts.append(f'<g filter="url(#rough-{p})"><path d="M{x},{y+h-2} a{w/2:.0f},11 0 0,0 {w},0" fill="none" stroke="{stroke}" stroke-width="2.3"/></g>')
    else:
        parts.append(f'<g filter="url(#rough-{p})"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{fill}" stroke="{stroke}" stroke-width="2.3"/></g>')
    tx = x + 16
    if icon:
        parts.append(f'<g filter="url(#rough-{p})"><rect x="{x+12}" y="{y+12}" width="38" height="38" rx="10" fill="#101014" stroke="{stroke}" stroke-width="1.9"/></g>')
        parts.append(icon_glyph(icon_for(title + " " + (detail or "")), x+19, y+19, 24, stroke, p))
        tx = x + 62
    for i, ln in enumerate(tlines):
        parts.append(f'<text x="{tx}" y="{y+33+i*23}" font-family="Comic Sans MS, Comic Neue, cursive" font-size="{tfs}" font-weight="700" fill="#eceef2">{e(ln)}</text>')
    dy = y + 14 + max(44, len(tlines)*23) + 20
    for i, ln in enumerate(dlines):
        parts.append(f'<text x="{x+16}" y="{dy+i*20}" font-family="Comic Sans MS, Comic Neue, cursive" font-size="{dfs}" fill="#a8adb3">{e(ln)}</text>')
    return "".join(parts), h

def _bp_node(p, x, y, w, title, detail, fill, stroke, kind="box"):
    svg, h = node_box(p, x, y, w, title, detail, fill, stroke, icon=(kind != "db"), db=(kind == "db"))
    return svg, y + h

def _bp_arrow(p, x1, y1, x2, y2, label="", dashed=False, both=False, color="#9aa0a8"):
    mx, my = (x1+x2)/2, (y1+y2)/2
    dash = ' stroke-dasharray="7 5"' if dashed else ""
    me = f' marker-end="url(#arr-{p})"'
    ms = f' marker-start="url(#arr-{p})"' if both else ""
    lab = ""
    if label:
        lab = (f'<text x="{mx:.0f}" y="{my-7:.0f}" text-anchor="middle" font-family="Comic Sans MS, Comic Neue, cursive" '
               f'font-size="15" fill="#d2d2d9" style="paint-order:stroke" stroke="#151517" stroke-width="4">{e(label)}</text>')
    return (f'<path d="M{x1:.0f},{y1:.0f} L{mx:.0f},{y1:.0f} L{mx:.0f},{y2:.0f} L{x2:.0f},{y2:.0f}" fill="none" '
            f'stroke="{color}" stroke-width="2.1"{dash}{me}{ms} filter="url(#rough-{p})"/>{lab}')

def _badge(p, x, y, n):
    return (f'<g filter="url(#rough-{p})"><circle cx="{x:.0f}" cy="{y:.0f}" r="13" fill="#26262b" stroke="#a1a1aa" stroke-width="2.2"/></g>'
            f'<text x="{x:.0f}" y="{y+5:.0f}" text-anchor="middle" font-family="Comic Sans MS, Comic Neue, cursive" font-size="13" font-weight="700" fill="#e3e3e8">{n}</text>')

def _arrow_icon(p, x, y, ic):
    return (f'<g filter="url(#rough-{p})"><circle cx="{x:.0f}" cy="{y:.0f}" r="13" fill="#26262b" stroke="#868e96" stroke-width="1.8"/></g>'
            + icon_glyph(ic, x-8, y-8, 16, "#a1a1aa", p))

def _container(p, x, y, w, h, label, stroke):
    parts = [f'<g filter="url(#rough-{p})"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="18" fill="none" stroke="{stroke}" stroke-width="2.2" stroke-dasharray="9 6"/></g>']
    tw = min(w - 24, len(label) * 9.2 + 34)
    tx = x + w/2 - tw/2
    parts.append(f'<g filter="url(#rough-{p})"><rect x="{tx:.0f}" y="{y-17}" width="{tw:.0f}" height="34" rx="10" fill="#151517" stroke="{stroke}" stroke-width="2"/></g>')
    parts.append(f'<text x="{x+w/2:.0f}" y="{y+5}" text-anchor="middle" font-family="Comic Sans MS, Comic Neue, cursive" font-size="17" font-weight="700" fill="{stroke}">{e(label)}</text>')
    return "".join(parts)

def _state_bus(p, cx, top_y, state, W):
    """Orthographic bus: vertical drop from container bottom, horizontal bus, drops to each store."""
    bus_y = top_y + 48
    parts = [f'<path d="M{cx},{top_y} L{cx},{bus_y}" stroke="#b197fc" stroke-width="2.1" stroke-dasharray="7 5" fill="none" marker-end="url(#arr-{p})" filter="url(#rough-{p})"/>']
    xs = []
    sw = (W - 48 - (len(state)-1)*18)/len(state)
    for i in range(len(state)):
        xs.append(24 + i*(sw+18) + sw/2)
    if xs:
        parts.append(f'<line x1="{xs[0]:.0f}" y1="{bus_y}" x2="{xs[-1]:.0f}" y2="{bus_y}" stroke="#b197fc" stroke-width="2.1" stroke-dasharray="7 5" filter="url(#rough-{p})"/>')
        for sx in xs:
            parts.append(f'<path d="M{sx:.0f},{bus_y} L{sx:.0f},{bus_y+26}" stroke="#b197fc" stroke-width="2.1" stroke-dasharray="7 5" fill="none" marker-end="url(#arr-{p})" filter="url(#rough-{p})"/>')
    return "".join(parts), bus_y + 26

def _dup(a, items):
    a = a.lower()
    for it in items:
        b = it["t"].lower()
        if a in b or b in a:
            return True
    return False

def _expanded(s, bp):
    core_extra = []
    for nd in s.get("signature", {}).get("nodes", []):
        if not _dup(nd["t"], bp["core"] + core_extra):
            core_extra.append({"t": nd["t"], "d": nd.get("d", "")})
    exec_extra = []
    for name, lvl, note in s.get("components", []):
        if lvl == 2 and not _dup(name, bp["exec"] + exec_extra):
            exec_extra.append({"t": name, "d": note})
    exec_extra1 = []
    for name, lvl, note in s.get("components", []):
        if lvl == 1 and not _dup(name, bp["exec"] + exec_extra + exec_extra1):
            exec_extra1.append({"t": name, "d": note})
    corpus = " ".join([s.get("patternDetail", "")] + [st.get("d", "") for st in s.get("steps", [])] + [c[2] for c in s.get("components", [])])
    state_extra = []
    for kw, label in [("trace", "Tracing"), ("snapshot", "Snapshots"), ("checkpoint", "Checkpoints"), ("metric", "Metrics"), ("heartbeat", "Heartbeats"), ("logs", "Logs")]:
        if kw in corpus.lower() and not _dup(label, bp["state"] + state_extra):
            i = corpus.lower().find(kw)
            frag = corpus[max(0, i-45):i+85].replace("\n", " ").strip()
            state_extra.append({"t": label, "d": frag})
    actor_extra = []
    if s.get("steps"):
        st0 = s["steps"][0]
        cand = {"t": st0.get("t", "Trigger")[:26], "d": (st0.get("d", "") or "")[:80]}
        if not _dup(cand["t"].rstrip(" …"), [{"t": x["t"].rstrip(" …")} for x in bp["entry"]]):
            actor_extra.append(cand)
    return core_extra[:4], exec_extra[:3], exec_extra1[:2], state_extra[:2], actor_extra[:1]

def _grid_measure(items, cell_w, cols, gap=14):
    hs = []
    for it in items:
        hh, *_ = _measure(it["t"], it.get("d", ""), cell_w, True)
        hs.append(hh)
    rows = (len(items) + cols - 1)//cols if items else 0
    row_hs = [max(hs[r*cols:(r+1)*cols]) for r in range(rows)]
    total = sum(row_hs) + (rows-1)*gap if rows else 0
    return hs, row_hs, total

def _draw_grid(p, items, x0, y0, cell_w, cols, row_hs, fills, gap=14):
    out = []
    yy = y0
    centres = []
    for r, rh in enumerate(row_hs):
        for c in range(cols):
            i = r*cols + c
            if i >= len(items):
                break
            it = items[i]
            x = x0 + c*(cell_w+gap)
            fill, stroke = fills[i % len(fills)]
            svg, h = node_box(p, x, yy, cell_w, it["t"], it.get("d", ""), fill, stroke)
            out.append(svg)
            centres.append((x+cell_w/2, yy+h/2, yy, yy+h, x, yy))
        yy += rh + gap
    return "".join(out), centres

def blueprint_diagram(s, p="bp"):
    bp = s["blueprint"]
    core_extra, exec_extra, exec_extra1, state_extra, actor_extra = _expanded(s, bp)
    entry = (bp["entry"] + actor_extra)[:3]
    core_items = (bp["core"] + core_extra)[:10]
    exec_items = (bp["exec"] + exec_extra + exec_extra1)[:8]
    state = (bp["state"] + state_extra)[:5]
    W = 1360
    EX, EW = 24, 192
    CX0, CW0 = 262, 548
    XX0, XW0 = 854, 482
    top = 114
    core_cell_w = 244
    exec_cell_w = 210
    _, core_row_hs, core_grid_h = _grid_measure(core_items, core_cell_w, 2, 16)
    _, exec_row_hs, exec_grid_h = _grid_measure(exec_items, exec_cell_w, 2, 14)
    def stack_h(items, w):
        h = 0
        for it in items:
            hh, *_ = _measure(it["t"], it.get("d", ""), w, True)
            h += hh + 18
        return h - 18 if items else 0
    entry_h = stack_h(entry, EW)
    cont_top = top - 22
    core_cont_h = core_grid_h + 62
    exec_cont_h = exec_grid_h + 62
    cont_bot = cont_top + max(core_cont_h, exec_cont_h)
    state_title_y = cont_bot + 32
    bus, stores_y = _state_bus(p, CX0 + CW0//2, cont_bot, state, W)
    H = stores_y + 118 + 44
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Detailed architecture blueprint for {e(s["title"])}">{sketch_defs(p)}']
    for x, t in [(EX+EW/2, "Humans & entry points"), (CX0+CW0/2, bp.get("coreTitle", "Harness core")), (XX0+XW0/2, "Execution plane")]:
        out.append(f'<text x="{x:.0f}" y="42" text-anchor="middle" font-family="Comic Sans MS, Comic Neue, cursive" font-size="27" font-weight="700" fill="#e3e3e8">{e(t)}</text>')
    sub = bp.get("coreSub", "")
    if sub:
        out.append(f'<text x="{CX0+CW0/2:.0f}" y="64" text-anchor="middle" font-family="Comic Sans MS, Comic Neue, cursive" font-size="13" fill="#a1a1aa">{e(sub[:90])}</text>')
    out.append(_container(p, CX0, cont_top, CW0, core_cont_h, bp.get("boundary", "harness boundary"), "#4dabf7"))
    out.append(_container(p, XX0, cont_top, XW0, exec_cont_h, bp.get("execBoundary", "execution boundary"), "#69db7c"))
    # entry stack
    y = top; ec = []
    for it in entry:
        svg, h = node_box(p, EX, y, EW, it["t"], it.get("d", ""), "#3a2410", "#ffa94d")
        out.append(svg); ec.append((EX+EW, y+h/2)); y += h + 18
    fills_c = [("#13293d", "#4dabf7"), ("#0d2b26", "#63e6be"), ("#251539", "#b197fc"), ("#381418", "#ff8787")]
    fills_x = [("#122e1c", "#69db7c"), ("#332b12", "#ffd43b"), ("#26262b", "#a1a1aa")]
    gsvg, cc = _draw_grid(p, core_items, CX0+24, cont_top+26, core_cell_w, 2, core_row_hs, fills_c, 16)
    out.append(gsvg)
    esvg, xc = _draw_grid(p, exec_items, XX0+24, cont_top+26, exec_cell_w, 2, exec_row_hs, fills_x, 14)
    out.append(esvg)
    # entry -> core container border
    for i, (ax, ay) in enumerate(ec):
        by = cont_top + 44 + i*40
        out.append(_bp_arrow(p, ax+3, ay, CX0+3, by))
    if ec:
        out.append(_badge(p, (EX+EW+CX0)//2, ec[0][1], 1))
    # internal down arrows per core column
    for cidx in range(2):
        col = [cc[i] for i in range(len(cc)) if i % 2 == cidx]
        for j in range(len(col)-1):
            cxm = col[j][0]
            out.append(f'<path d="M{cxm:.0f},{col[j][3]+2} L{cxm:.0f},{col[j+1][2]-2}" stroke="#9aa0a8" stroke-width="2.1" fill="none" marker-end="url(#arr-{p})" filter="url(#rough-{p})"/>')
    if len(cc) > 2:
        out.append(_badge(p, cc[0][0]+52, (cc[0][3]+cc[2][2])/2, 2))
    # core container -> exec container, one pair per exec row
    erows = (len(exec_items)+1)//2
    for r in range(erows):
        ry = xc[r*2][1] if r*2 < len(xc) else cont_top + 60 + r*80
        out.append(_bp_arrow(p, CX0+CW0+3, ry-8, XX0+3, ry-8))
        out.append(_bp_arrow(p, XX0+3, ry+9, CX0+CW0+3, ry+9, color="#868e96"))
        out.append(_arrow_icon(p, (CX0+CW0+XX0)//2, ry-8, icon_for(exec_items[r*2]["t"] if r*2 < len(exec_items) else "")))
    out.append(_badge(p, (CX0+CW0+XX0)//2 - 36, (xc[0][1]-8) if xc else cont_top+60, 3))
    out.append(f'<text x="{EX}" y="{state_title_y}" font-family="Comic Sans MS, Comic Neue, cursive" font-size="25" font-weight="700" fill="#e3e3e8">State · memory · observability</text>')
    out.append(bus)
    sw = (W - 48 - (len(state)-1)*18)/len(state)
    for i, it in enumerate(state):
        x = EX + i*(sw+18)
        svg, _h = node_box(p, x, stores_y, sw, it["t"], it.get("d", ""), "#251539", "#b197fc", icon=False, db=True)
        out.append(svg)
    ly = H - 18
    out.append(f'<text x="{EX}" y="{ly}" font-family="Comic Sans MS, Comic Neue, cursive" font-size="14" fill="#a1a1aa">Solid = sync flow · grey = results return · dashed purple bus = state read/write · circled icons = protocol on that hop</text>')
    out.append("</svg>")
    return "".join(out)


ICONS = {
"user": "M12 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8z M4 21c0-4 3.6-6 8-6s8 2 8 6",
"users": "M9 11a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7z M2.5 20c0-3.3 2.9-5 6.5-5s6.5 1.7 6.5 5 M16 4.2a3.5 3.5 0 0 1 0 6.6 M17.5 15.3c2.3.6 4 2.1 4 4.7",
"terminal": "M4 5h16v14H4z M7 9.5l3 2.5-3 2.5 M13 15h4",
"globe": "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18z M3.5 12h17 M12 3a14 14 0 0 1 0 18 M12 3a14 14 0 0 0 0 18",
"database": "M4 5c0-1.7 3.6-3 8-3s8 1.3 8 3v14c0 1.7-3.6 3-8 3s-8-1.3-8-3z M4 5c0 1.7 3.6 3 8 3s8-1.3 8-3 M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3",
"server": "M4 4h16v7H4z M4 13h16v7H4z M7 7.5h.01 M7 16.5h.01",
"cloud": "M7 18.5h9.5a4 4 0 0 0 .6-7.95A6 6 0 0 0 5.8 12 3.6 3.6 0 0 0 7 18.5z",
"shield": "M12 3l7 2.8V11c0 4.8-3 7.8-7 9.8C8 18.8 5 15.8 5 11V5.8z M9 11.5l2.2 2.2L15.5 9.5",
"lock": "M6 11h12v9.5H6z M9 11V8a3 3 0 0 1 6 0v3 M12 14.5v2",
"cpu": "M7 7h10v10H7z M9.5 7V3 M14.5 7V3 M9.5 21v-4 M14.5 21v-4 M7 9.5H3 M7 14.5H3 M21 9.5h-4 M21 14.5h-4 M10.5 10.5h3v3h-3z",
"file": "M7 3h6.5L18 7.5V21H7z M13.5 3v4.5H18 M9.5 12h5 M9.5 15.5h5",
"message": "M4 5h16v11.5H10.5L5 20v-3.5H4z",
"clock": "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18z M12 7v5.2l3.2 2",
"check": "M4 12.5l5 5L20 6.5",
"alert": "M12 3.5L21 20H3z M12 10v4.5 M12 17.2h.01",
"branch": "M7 5a2 2 0 1 1-.01 4A2 2 0 0 1 7 5z M17 7a2 2 0 1 1-.01 4A2 2 0 0 1 17 7z M17 15a2 2 0 1 1-.01 4A2 2 0 0 1 17 15z M7 9v4.5c0 3.5 4.5 3 8 3.8",
"list": "M8.5 6h11.5 M8.5 12h11.5 M8.5 18h11.5 M4 6h.01 M4 12h.01 M4 18h.01",
"eye": "M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6z",
"zap": "M13 2.5L4.5 13.5H11L9.8 21.5l8.7-11H12z",
"layers": "M12 3l9 4.8-9 4.8-9-4.8z M3.8 12.8l8.2 4.4 8.2-4.4 M3.8 17l8.2 4.4L20.2 17",
"box": "M12 3l8 4.5v9L12 21l-8-4.5v-9z M4.2 7.6L12 12l7.8-4.4 M12 12v9",
"link": "M9 7.5V3 M15 7.5V3 M6.5 7.5h11v3.5a5.5 5.5 0 0 1-11 0z M12 16.5V21",
"search": "M10.8 4.2a6.6 6.6 0 1 0 0 13.2 6.6 6.6 0 0 0 0-13.2z M20 20l-4.2-4.2",
"tool": "M14.5 4a4.2 4.2 0 0 0-4.3 5.2L3.6 15.8a2.1 2.1 0 1 0 3 3l6.6-6.6A4.2 4.2 0 0 0 18.4 8.3L15.2 11l-2.9-.9-.9-2.9z",
"queue": "M4 5h16 M4 5v3 M4 8h16 M4 12h16 M4 12v3 M4 15h16 M4 19h16 M4 19v-3 M4 16h16",
"cache": "M12 3v3 M12 18v3 M3 12h3 M18 12h3 M5.6 5.6l2.1 2.1 M16.3 16.3l2.1 2.1 M18.4 5.6l-2.1 2.1 M7.7 16.3l-2.1 2.1 M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8z",
}

def icon_for(text):
    t = (text or "").lower()
    rules = [
        (("shield","sandbox","permission","approval","security","guard","gate","firewall","pair","lock","risk","auth"), "shield"),
        (("database","sqlite","store","memory","state","log","checkpoint","snapshot","session","cache"), "database"),
        (("terminal","shell","exec","bash","command","pty","headless"), "terminal"),
        (("browser","web","http","url","fetch"), "globe"),
        (("file","edit","write","read","patch","diff","commit"), "file"),
        (("git","branch","repo","pull request"), "branch"),
        (("cloud","vm","orb","remote","container"), "cloud"),
        (("server","gateway","daemon","runner","runtime","host","queue"), "server"),
        (("mcp","api","websocket","protocol","json-rpc","acp","connector","plug","link"), "link"),
        (("model","llm","claude","gpt","gemini","brain","reasoning","cpu"), "cpu"),
        (("subagent","swarm","crew","team","manager","coordinator"), "users"),
        (("message","chat","channel","slack","telegram","whatsapp","bot"), "message"),
        (("task","todo","plan","list","cron","schedule","step","priorit"), "list"),
        (("clock","time","daily","dream","cron"), "clock"),
        (("search","explore","find","discover","index","research"), "search"),
        (("reflect","verif","critic","evaluat","review","test","qa"), "eye"),
        (("user","human","developer","goal","ticket","prompt","task giver"), "user"),
        (("tool","wrench"), "tool"),
    ]
    for keys, ic in rules:
        if any(k in t for k in keys):
            return ic
    if "agent" in t or "cli" in t or "tui" in t:
        return "terminal"
    return "box"

FILLED = {
"user": "M12 2.2a4.6 4.6 0 1 1 0 9.2 4.6 4.6 0 0 1 0-9.2z M3.8 21.2c0-4 3.7-6.2 8.2-6.2s8.2 2.2 8.2 6.2z",
"users": "M9 3.4a3.9 3.9 0 1 1 0 7.8 3.9 3.9 0 0 1 0-7.8z M2 20.4c0-3.5 3.1-5.4 7-5.4s7 1.9 7 5.4z M16.2 3.9a3.9 3.9 0 0 1 0 6.9 5.4 5.4 0 0 0 .9-3.4 5.4 5.4 0 0 0-.9-3.5z M18.4 15.3c2.4.7 3.8 2.4 3.8 5.1h-6.4c0-2.9 1-4.4 2.6-5.1z",
"terminal": "M5 3h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z",
"globe": "M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20z",
"database": "M12 2.2c5 0 8.2 1.4 8.2 3.1v13.4c0 1.7-3.2 3.1-8.2 3.1s-8.2-1.4-8.2-3.1V5.3c0-1.7 3.2-3.1 8.2-3.1z",
"server": "M4 3.5h16a1.5 1.5 0 0 1 1.5 1.5v4A1.5 1.5 0 0 1 20 10.5H4A1.5 1.5 0 0 1 2.5 9V5A1.5 1.5 0 0 1 4 3.5z M4 13h16a1.5 1.5 0 0 1 1.5 1.5v4A1.5 1.5 0 0 1 20 20H4a1.5 1.5 0 0 1-1.5-1.5v-4A1.5 1.5 0 0 1 4 13z",
"cloud": "M7.2 19h9.6a4.8 4.8 0 0 0 .7-9.55A6.2 6.2 0 0 0 5.6 11 4.2 4.2 0 0 0 7.2 19z",
"shield": "M12 2.6l7.4 2.9v5.6c0 5-3.2 8.3-7.4 10.3-4.2-2-7.4-5.3-7.4-10.3V5.5z",
"lock": "M6 10.5h12a1.5 1.5 0 0 1 1.5 1.5v8a1.5 1.5 0 0 1-1.5 1.5H6A1.5 1.5 0 0 1 4.5 20v-8A1.5 1.5 0 0 1 6 10.5z",
"cpu": "M7 6.5h10A1.5 1.5 0 0 1 18.5 8v8A1.5 1.5 0 0 1 17 17.5H7A1.5 1.5 0 0 1 5.5 16V8A1.5 1.5 0 0 1 7 6.5z M10 2v3 M14 2v3 M10 19v3 M14 19v3 M2 10h3 M2 14h3 M19 10h3 M19 14h3",
"file": "M7 2.5h6.8L19 7.7v13.3a1.5 1.5 0 0 1-1.5 1.5h-10A1.5 1.5 0 0 1 6 21V4A1.5 1.5 0 0 1 7 2.5z M13.8 2.8v5h5z",
"message": "M4 3.5h16a1.5 1.5 0 0 1 1.5 1.5v10a1.5 1.5 0 0 1-1.5 1.5h-8.4L5 21.5v-5H4A1.5 1.5 0 0 1 2.5 15V5A1.5 1.5 0 0 1 4 3.5z",
"clock": "M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20z",
"check": "M4.2 12.9l4.3 4.5L19.8 5.6l1.9 2L8.6 20.4 2.4 14.2z",
"alert": "M12 3.2L22 20.5H2z",
"branch": "M7 2.8a2.4 2.4 0 1 1 0 4.8 2.4 2.4 0 0 1 0-4.8z M17 4.8a2.4 2.4 0 1 1 0 4.8 2.4 2.4 0 0 1 0-4.8z M17 14.4a2.4 2.4 0 1 1 0 4.8 2.4 2.4 0 0 1 0-4.8z",
"list": "M8 5h12.5v2.4H8z M8 10.8h12.5v2.4H8z M8 16.6h12.5V19H8z M4 5h2v2.4H4z M4 10.8h2v2.4H4z M4 16.6h2V19H4z",
"eye": "M12 4.8C6.4 4.8 2.8 12 2.8 12S6.4 19.2 12 19.2 21.2 12 21.2 12 17.6 4.8 12 4.8z",
"zap": "M13 2.2L4.2 13.8H11L9.7 21.8l8.5-11.6H12z",
"layers": "M12 3l9.5 5L12 13 2.5 8z M2.9 12.6l9.1 4.8 9.1-4.8 1.2 2.2L12 20.4 1.7 14.8z",
"box": "M12 2.8l8.2 4.6v9.2L12 21.2l-8.2-4.6V7.4z",
"link": "M9.5 7.5V3h2.4v3.1l3.1 3.1 1.7-1.7a4.4 4.4 0 1 1 6.2 6.2l-3.4 3.4-1.7-1.7 3.4-3.4a2 2 0 1 0-2.8-2.8l-1.7 1.7-7.2-3.4z M14.5 16.5V21h-2.4v-3.1l-3.1-3.1-1.7 1.7a4.4 4.4 0 1 1-6.2-6.2l3.4-3.4 1.7 1.7-3.4 3.4a2 2 0 1 0 2.8 2.8l1.7-1.7 7.2 3.4z",
"search": "M10.8 3.5a7.3 7.3 0 1 0 4.9 12.6l5 5 1.8-1.8-5-5a7.3 7.3 0 0 0-6.7-10.8z",
"tool": "M15.2 2.8a5.2 5.2 0 0 0-6.3 6.4L2.8 15.3a2.5 2.5 0 1 0 3.5 3.5l6.1-6.1a5.2 5.2 0 0 0 6.4-6.3l-3.6 3.6-3.5-1-1-3.5z",
"queue": "M3 4h18v2.6H3z M3 10.7h18v2.6H3z M3 17.4h18V20H3z",
"cache": "M13 1.8L5 12.8h5.4L9.3 22.2l8-11h-5.4z",
}
DETAIL = {
"terminal": "M7.5 9.2l3 2.8-3 2.8 M12.8 15.2h4.2",
"globe": "M3.8 12h16.4 M12 2.6c2.8 3.4 2.8 15.4 0 18.8 M12 2.6c-2.8 3.4-2.8 15.4 0 18.8",
"database": "M4.2 5.4c0 1.6 3.5 2.8 7.8 2.8s7.8-1.2 7.8-2.8 M4.2 12.2c0 1.7 3.5 3 7.8 3s7.8-1.3 7.8-3",
"server": "M6 7.2h.01 M6 16.7h.01",
"shield": "M8.8 12l2.3 2.3 4.3-4.1",
"lock": "M11 15.2a1.3 1.3 0 1 1 2 0 M12 16.2v2.3",
"cpu": "M9.8 9.8h4.4v4.4H9.8z",
"file": "M9.3 12.2h5.4 M9.3 15.4h5.4",
"message": "M7.5 10.2h.01 M12 10.2h.01 M16.5 10.2h.01",
"clock": "M12 7v5.4l3.4 2.1",
"alert": "M12 10v4.6 M12 17.3h.01",
"eye": "M12 14.6a2.6 2.6 0 1 0 0-5.2 2.6 2.6 0 0 0 0 5.2z",
"box": "M3.9 7.6L12 12l8.1-4.4 M12 12v8.8",
}
DETAIL_COLOR = {"branch", "link", "alert"}
def icon_glyph(name, x, y, size, color, p="ic"):
    s = size/24.0
    base = f'<g transform="translate({x:.0f},{y:.0f}) scale({s:.3f})" filter="url(#rough-{p})">'
    if name in FILLED:
        out = base + f'<path d="{FILLED[name]}" fill="{color}"/></g>'
        if name in DETAIL:
            dc = color if name in DETAIL_COLOR else "#ffffff"
            wdt = 3.2 if name in DETAIL_COLOR else 2.0
            if name in ("server", "message"):
                wdt = 2.6
            out += (f'<g transform="translate({x:.0f},{y:.0f}) scale({s:.3f})" fill="none" stroke="{dc}" '
                    f'stroke-width="{wdt}" stroke-linecap="round" stroke-linejoin="round" filter="url(#rough-{p})">'
                    f'<path d="{DETAIL[name]}"/></g>')
        if name == "branch":
            out += (f'<g transform="translate({x:.0f},{y:.0f}) scale({s:.3f})" fill="none" stroke="{color}" '
                    f'stroke-width="2.4" filter="url(#rough-{p})"><path d="M7 7.6v5c0 3.4 4.4 3 7.8 3.7"/></g>')
        if name == "lock":
            out += (f'<g transform="translate({x:.0f},{y:.0f}) scale({s:.3f})" fill="none" stroke="{color}" '
                    f'stroke-width="2.6" filter="url(#rough-{p})"><path d="M9 10.8V8a3 3 0 0 1 6 0v2.8"/></g>')
        return out
    return (f'<g transform="translate({x:.0f},{y:.0f}) scale({s:.3f})" fill="none" stroke="{color}" '
            f'stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" filter="url(#rough-{p})">'
            f'<path d="{ICONS.get(name, ICONS["box"])}"/></g>')


def _rich_node(p, x, y, w, title, detail, fill, stroke, txt=""):
    svg, h = node_box(p, x, y, w, title, detail, fill, stroke)
    return svg, y + h

def _deployment_label(s, bp):
    corpus = " ".join([s.get("patternDetail", ""), bp.get("execBoundary", ""), bp.get("boundary", "")] +
                      [st.get("d", "") for st in s.get("steps", [])] +
                      [it["t"] + " " + it.get("d", "") for it in bp.get("exec", [])]).lower()
    if "per-task" in corpus or "vm per" in corpus or "cloud vm" in corpus:
        return "Isolated cloud VM per task"
    if "orb" in corpus and "cloud" in corpus:
        return "Local / runner / cloud VM (Orb)"
    if "your machine" in corpus or "on your" in corpus or "local host" in corpus:
        return "Runs on your machine"
    if "cloud" in corpus:
        return "Cloud-hosted execution"
    if "sandbox" in corpus:
        return "Sandboxed execution"
    return "Local + external services"

def overview_diagram(s, p="ov", thumb=False):
    """C4 context/container view (Fig.1): actors <-> system-as-one-container <-> externals.
    Deliberately NOT component detail — that is Fig.2 (blueprint_diagram)."""
    bp = s.get("blueprint")
    if not bp:
        return diagram(s)
    core_extra, exec_extra, exec_extra1, state_extra, actor_extra = _expanded(s, bp)
    entry_all = (bp["entry"] + actor_extra)[:3]
    core_items = (bp["core"] + core_extra)
    exec_items = (bp["exec"] + exec_extra + exec_extra1)
    state_items = (bp["state"] + state_extra)[:5]
    entry = entry_all[:2] if thumb else entry_all
    exec_show = exec_items[:3] if thumb else exec_items[:4]
    W = 1360
    AX, AW = 24, 206
    CX0, CW0 = 282, 560
    XX, XW = 984, 352
    top = 114
    cont_top = 92
    sys_y, sys_h = cont_top + 30, 118
    zone_y, zone_h = sys_y + sys_h + 24, 158
    dep_y, dep_h = zone_y + zone_h + 20, 66
    cont_bot = dep_y + dep_h + 22
    state_title_y = cont_bot + 32
    bus, stores_y = _state_bus(p, CX0 + CW0//2, cont_bot, state_items, W)
    H = stores_y + 118 + 44
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Context overview diagram for {e(s["title"])}">{sketch_defs(p)}']
    for x, t in [(AX+AW/2, "Actors"), (CX0+CW0/2, "System context"), (XX+XW/2, "External systems")]:
        out.append(f'<text x="{x:.0f}" y="42" text-anchor="middle" font-family="Comic Sans MS, Comic Neue, cursive" font-size="27" font-weight="700" fill="#e3e3e8">{e(t)}</text>')
    out.append(_container(p, CX0, cont_top, CW0, cont_bot-cont_top, bp.get("boundary", "system boundary"), "#4dabf7"))
    # actors (left)
    def stack_h(items, w):
        h = 0
        for it in items:
            hh, *_ = _measure(it["t"], it.get("d", ""), w, True)
            h += hh + 18
        return h - 18 if items else 0
    y = top; ec = []
    for it in entry:
        svg, h = node_box(p, AX, y, AW, it["t"], it.get("d", ""), "#3a2410", "#ffa94d")
        out.append(svg); ec.append((AX+AW, y+h/2)); y += h + 18
    # system box (centre top)
    sbx, sbw = CX0+24, CW0-48
    out.append(f'<g filter="url(#rough-{p})"><rect x="{sbx}" y="{sys_y}" width="{sbw}" height="{sys_h}" rx="16" fill="#13293d" stroke="#4dabf7" stroke-width="2.6"/></g>')
    out.append(icon_glyph("cpu", sbx+20, sys_y+18, 34, "#74c0fc", p))
    out.append(f'<text x="{sbx+sbw/2+24:.0f}" y="{sys_y+44}" text-anchor="middle" font-family="Comic Sans MS, Comic Neue, cursive" font-size="27" font-weight="700" fill="#eceef2">{e(s["title"])}</text>')
    out.append(f'<text x="{sbx+sbw/2:.0f}" y="{sys_y+72}" text-anchor="middle" font-family="Comic Sans MS, Comic Neue, cursive" font-size="15" fill="#a8adb3">{e(s["pattern"])}</text>')
    out.append(f'<text x="{sbx+sbw/2:.0f}" y="{sys_y+96}" text-anchor="middle" font-family="Comic Sans MS, Comic Neue, cursive" font-size="13" fill="#868e96">{e(s["org"][:52])} · {s["year"]} · {e(s.get("licence",""))}</text>')
    # three zones (group summaries, NOT component detail)
    zones = [
        ("cpu", "Harness core", len(core_items), core_items, "#13293d", "#4dabf7"),
        ("cloud", "Execution", len(exec_items), exec_items, "#122e1c", "#69db7c"),
        ("database", "State & memory", len(state_items), state_items, "#251539", "#b197fc"),
    ]
    zw = (sbw - 32)//3
    for i, (ic, label, count, items_, fill, stroke) in enumerate(zones):
        zx = sbx + 16 + i*(zw+16)
        out.append(f'<g filter="url(#rough-{p})"><rect x="{zx}" y="{zone_y}" width="{zw}" height="{zone_h}" rx="14" fill="{fill}" stroke="{stroke}" stroke-width="2.2"/></g>')
        out.append(icon_glyph(ic, zx+zw/2-17, zone_y+14, 34, stroke, p))
        out.append(f'<text x="{zx+zw/2:.0f}" y="{zone_y+72}" text-anchor="middle" font-family="Comic Sans MS, Comic Neue, cursive" font-size="17" font-weight="700" fill="#eceef2">{e(label)}</text>')
        out.append(f'<text x="{zx+zw/2:.0f}" y="{zone_y+96}" text-anchor="middle" font-family="Comic Sans MS, Comic Neue, cursive" font-size="14" fill="{stroke}">{count} modules</text>')
        titles = " · ".join(it["t"] for it in items_[:3])
        for j, ln in enumerate(_wrap_px(titles, zw-20, 12)[:3]):
            out.append(f'<text x="{zx+zw/2:.0f}" y="{zone_y+118+j*16}" text-anchor="middle" font-family="Comic Sans MS, Comic Neue, cursive" font-size="12" fill="#a8adb3">{e(ln)}</text>')
    # deployment strip
    out.append(f'<g filter="url(#rough-{p})"><rect x="{sbx}" y="{dep_y}" width="{sbw}" height="{dep_h}" rx="13" fill="#26262b" stroke="#a1a1aa" stroke-width="2"/></g>')
    out.append(icon_glyph("globe", sbx+16, dep_y+18, 30, "#a1a1aa", p))
    dep = _deployment_label(s, bp)
    out.append(f'<text x="{sbx+60}" y="{dep_y+28}" font-family="Comic Sans MS, Comic Neue, cursive" font-size="15" font-weight="700" fill="#e3e3e8">{e(dep)}</text>')
    out.append(f'<text x="{sbx+60}" y="{dep_y+50}" font-family="Comic Sans MS, Comic Neue, cursive" font-size="12" fill="#a8adb3">{e(bp.get("boundary","")[:74])}</text>')
    # externals (right)
    y = top; xc = []
    for it in exec_show:
        svg, h = node_box(p, XX, y, XW, it["t"], it.get("d", ""), "#122e1c", "#69db7c")
        out.append(svg); xc.append((XX, y+h/2)); y += h + 18
    # arrows: actors -> system box; system box -> externals
    for i, (ax, ay) in enumerate(ec):
        out.append(_bp_arrow(p, ax+3, ay, sbx+3, sys_y + 34 + i*26))
    for i, (xx, xy) in enumerate(xc):
        ay = sys_y + 34 + (i % 3)*26
        out.append(_bp_arrow(p, sbx+sbw+3, ay, xx-3, xy-7))
        out.append(_bp_arrow(p, xx-3, xy+8, sbx+sbw+3, ay+8, color="#868e96"))
        out.append(_arrow_icon(p, (sbx+sbw+xx)//2, xy-7, icon_for(exec_show[i]["t"])))
    out.append(f'<text x="{AX}" y="{state_title_y}" font-family="Comic Sans MS, Comic Neue, cursive" font-size="25" font-weight="700" fill="#e3e3e8">Persistent stores</text>')
    out.append(bus)
    sw = (W - 48 - (len(state_items)-1)*18)/len(state_items)
    for i, it in enumerate(state_items):
        x = AX + i*(sw+18)
        svg, _h = node_box(p, x, stores_y, sw, it["t"], it.get("d", ""), "#251539", "#b197fc", icon=False, db=True)
        out.append(svg)
    ly = H - 18
    out.append(f'<text x="{AX}" y="{ly}" font-family="Comic Sans MS, Comic Neue, cursive" font-size="14" fill="#a1a1aa">C4 context view — who talks to the system and where it runs · internal components are decomposed in Fig. 2</text>')
    out.append("</svg>")
    return "".join(out)


def flow_diagram(s, p="fl"):
    steps = s.get("steps", [])
    lanes = [("User / trigger", "#ffa94d"), ("Harness core", "#4dabf7"), ("Model · tools · world", "#69db7c"), ("State / stores", "#b197fc")]
    W = 1360
    lane_x = [175, 505, 835, 1165]
    top = 172
    row_h = 196
    n = max(len(steps), 1)
    H = top + (n-1)*row_h + 215
    pairs = [(0,1),(1,1),(1,2),(1,2),(2,1),(1,3),(1,0)]
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Detailed sequence flow for {e(s["title"])}">{sketch_defs(p)}']
    out.append(f'<text x="{W/2:.0f}" y="36" text-anchor="middle" font-family="Comic Sans MS, Comic Neue, cursive" font-size="28" font-weight="700" fill="#e3e3e8">One request, lane by lane</text>')
    out.append(f'<text x="{W/2:.0f}" y="60" text-anchor="middle" font-family="Comic Sans MS, Comic Neue, cursive" font-size="14" fill="#a1a1aa">Lifelines = participants · solid = synchronous call · dashed red = retry loop · ◆ = decision</text>')
    for i,(name,col) in enumerate(lanes):
        x = lane_x[i]
        out.append(f'<g filter="url(#rough-{p})"><rect x="{x-128}" y="78" width="256" height="38" rx="11" fill="#1e1e24" stroke="{col}" stroke-width="2.2"/></g>')
        out.append(icon_glyph(icon_for(name), x-112, 85, 24, col, p))
        out.append(f'<text x="{x+14}" y="103" text-anchor="middle" font-family="Comic Sans MS, Comic Neue, cursive" font-size="15" font-weight="700" fill="#e3e3e8">{e(name)}</text>')
        out.append(f'<line x1="{x}" y1="118" x2="{x}" y2="{H-92}" stroke="{col}" stroke-width="1.8" stroke-dasharray="6 6" opacity="0.6"/>')
    out.append(f'<path d="M42,{top-16} L42,{H-92}" stroke="#a1a1aa" stroke-width="2" marker-end="url(#arr-{p})" fill="none"/>')
    out.append(f'<text x="48" y="{H-100}" font-family="Comic Sans MS, Comic Neue, cursive" font-size="17" fill="#a1a1aa">time</text>')
    for i, st in enumerate(steps):
        y = top + i*row_h
        a, b = pairs[i % len(pairs)]
        xa, xb = lane_x[a], lane_x[b]
        out.append(f'<g filter="url(#rough-{p})"><rect x="{lane_x[b]-8}" y="{y-18}" width="16" height="64" rx="5" fill="{lanes[b][1]}" opacity="0.8"/></g>')
        if a == b:
            out.append(f'<path d="M{xa+8},{y} h72 v28 h-64" fill="none" stroke="#9aa0a8" stroke-width="2.1" marker-end="url(#arr-{p})" filter="url(#rough-{p})"/>')
            tx = xa + 96
        else:
            out.append(_bp_arrow(p, xa + (12 if xb>xa else -12), y, xb + (-12 if xb>xa else 12), y, ""))
            tx = (xa+xb)/2
        out.append(_badge(p, xa + (30 if xb>=xa else -30), y-20, i+1))
        tlines = _wrap_px(st["t"], 300, 18)[:2]
        for j, ln in enumerate(tlines):
            anchor = "start" if a==b else "middle"
            posx = tx if a!=b else tx+4
            out.append(f'<text x="{posx:.0f}" y="{y-16+j*22}" text-anchor="{anchor}" font-family="Comic Sans MS, Comic Neue, cursive" font-size="18" font-weight="700" fill="#e3e3e8">{e(ln)}</text>')
        dlines = _wrap_px(st.get("d",""), 310 if a!=b else 235, 14)[:3]
        dy = y + 28 + max(0, len(tlines)-1)*22
        for j, ln in enumerate(dlines):
            anchor = "start" if a==b else "middle"
            posx = tx if a!=b else tx+4
            out.append(f'<text x="{posx:.0f}" y="{dy+j*20}" text-anchor="{anchor}" font-family="Comic Sans MS, Comic Neue, cursive" font-size="14" fill="#a8abb3">{e(ln)}</text>')
        if i != 3:
            pill = {(0,1): "payload: prompt + context", (1,1): "internal: state + plan", (1,2): "call: model msg / tool args", (2,1): "result: observation", (1,3): "write: state delta", (1,0): "answer + artifacts"}.get((a, b), "")
            if pill:
                pw = len(pill)*8.2 + 30
                py = dy + len(dlines)*20 + 8
                pcx = tx if a != b else xa + 150
                out.append(f'<g filter="url(#rough-{p})"><rect x="{pcx-pw/2:.0f}" y="{py}" width="{pw:.0f}" height="27" rx="13" fill="#1e1e24" stroke="{lanes[b][1]}" stroke-width="1.8"/></g>')
                out.append(f'<text x="{pcx:.0f}" y="{py+19}" text-anchor="middle" font-family="Comic Sans MS, Comic Neue, cursive" font-size="13" fill="#d4d4d8">{e(pill)}</text>')
        if i == 3 and n > 4:
            dx, dy2 = lane_x[1], y + 122
            out.append(f'<g filter="url(#rough-{p})"><polygon points="{dx},{dy2-26} {dx+66},{dy2} {dx},{dy2+26} {dx-66},{dy2}" fill="#3a2410" stroke="#ffa94d" stroke-width="2.2"/></g>')
            out.append(f'<text x="{dx}" y="{dy2+5}" text-anchor="middle" font-family="Comic Sans MS, Comic Neue, cursive" font-size="13" font-weight="700" fill="#ffe8cc">passed?</text>')
            out.append(f'<text x="{dx+80}" y="{dy2+5}" font-family="Comic Sans MS, Comic Neue, cursive" font-size="13" fill="#69db7c">yes → continue ↓</text>')
            out.append(f'<text x="{dx-80}" y="{dy2-34}" text-anchor="end" font-family="Comic Sans MS, Comic Neue, cursive" font-size="13" fill="#ff8787">no → revise ↺</text>')
            ly = top + 1*row_h
            out.append(f'<path d="M64,{dy2} L64,{ly+6}" stroke="#ff8787" stroke-width="2" stroke-dasharray="7 5" fill="none" marker-end="url(#arr-{p})" filter="url(#rough-{p})"/>')
            out.append(f'<path d="M{dx-66},{dy2} L64,{dy2}" stroke="#ff8787" stroke-width="2" stroke-dasharray="7 5" fill="none"/>')
            note = (s.get("limits") or ["failure: revise and retry"])[0]
            nlines = _wrap_px(note, 360, 13)[:3]
            out.append(f'<g filter="url(#rough-{p})"><rect x="900" y="{dy2-38}" width="420" height="76" rx="12" fill="#381418" stroke="#ff8787" stroke-width="2"/></g>')
            out.append(icon_glyph("alert", 916, dy2-22, 24, "#ff8787", p))
            out.append(f'<text x="950" y="{dy2-20}" font-family="Comic Sans MS, Comic Neue, cursive" font-size="13" font-weight="700" fill="#ff8787">common failure path</text>')
            for j, ln in enumerate(nlines):
                out.append(f'<text x="950" y="{dy2+2+j*17}" font-family="Comic Sans MS, Comic Neue, cursive" font-size="13" fill="#a1a1aa">{e(ln)}</text>')
    out.append(f'<text x="{W/2:.0f}" y="{H-28}" text-anchor="middle" font-family="Comic Sans MS, Comic Neue, cursive" font-size="14" fill="#a1a1aa">Coloured bars = active participant · red dashed channel on the left = retry/revise loop-back</text>')
    out.append("</svg>")
    return "".join(out)

def signature_diagram(s, p="sg"):
    sig = s.get("signature")
    if not sig:
        return overview_diagram(s, p)
    nodes = list(sig["nodes"])
    bp = s.get("blueprint", {})
    for name, lvl, note in s.get("components", []):
        if len(nodes) >= 8:
            break
        if lvl == 2 and not _dup(name, nodes):
            nodes.append({"t": name, "d": note, "link": "core", "dir": "in"})
    W, H = 1360, 1060
    nw = 244
    left = nodes[:4]; right = nodes[4:8]
    cx, cy = 680, 492
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Signature mechanism diagram for {e(s["title"])}">{sketch_defs(p)}']
    out.append(f'<text x="24" y="46" font-family="Comic Sans MS, Comic Neue, cursive" font-size="30" font-weight="700" fill="#e3e3e8">{e(sig["title"])}</text>')
    for i, st in enumerate(sig.get("stats", [])):
        tw = 205
        x = W - 24 - (len(sig["stats"])-i)*(tw+12)
        out.append(f'<g filter="url(#rough-{p})"><rect x="{x}" y="16" width="{tw}" height="54" rx="12" fill="#332b12" stroke="#ffd43b" stroke-width="2.1"/></g>')
        for j, ln in enumerate(_wrap_px(st["k"], tw-16, 15)[:1]):
            out.append(f'<text x="{x+tw/2:.0f}" y="40" text-anchor="middle" font-family="Comic Sans MS, Comic Neue, cursive" font-size="15" font-weight="700" fill="#ffe8a3">{e(ln)}</text>')
        out.append(f'<text x="{x+tw/2:.0f}" y="60" text-anchor="middle" font-family="Comic Sans MS, Comic Neue, cursive" font-size="13" fill="#d9b45b">{e(st["v"][:34])}</text>')
    fills = [("#13293d", "#4dabf7"), ("#122e1c", "#69db7c"), ("#251539", "#b197fc"), ("#3a2410", "#ffa94d"), ("#381418", "#ff8787"), ("#0d2b26", "#63e6be")]
    positions = []
    ly = [104, 312, 520, 728]
    for i, nd in enumerate(left):
        positions.append((24, ly[i], nd, fills[i % len(fills)]))
    for i, nd in enumerate(right):
        positions.append((W-24-nw, ly[i], nd, fills[(i+3) % len(fills)]))
    for (x, y, nd, (fill, stroke)) in positions:
        hh, *_ = _measure(nd["t"], nd.get("d", ""), nw, True)
        ny = y + hh/2
        if x < W/2:
            out.append(_bp_arrow(p, x+nw+3, ny, cx-192, cy, nd.get("link", "")))
        else:
            out.append(_bp_arrow(p, cx+192, cy, x-3, ny, nd.get("link", "")))
    for (x, y, nd, (fill, stroke)) in positions:
        svg, _h = node_box(p, x, y, nw, nd["t"], nd.get("d", ""), fill, stroke)
        out.append(svg)
    cen = sig["center"]
    cw2, ch2 = 380, 230
    out.append(f'<g filter="url(#rough-{p})"><rect x="{cx-cw2//2}" y="{cy-ch2//2}" width="{cw2}" height="{ch2}" rx="20" fill="#2e2e34" stroke="#71717a" stroke-width="2.6"/></g>')
    out.append(icon_glyph("zap", cx-cw2//2+22, cy-ch2//2+22, 36, "#b8f169", p))
    tlines = _wrap_px(cen["t"], cw2-110, 21)[:2]
    for j, ln in enumerate(tlines):
        out.append(f'<text x="{cx+28}" y="{cy-62+j*26}" text-anchor="middle" font-family="Comic Sans MS, Comic Neue, cursive" font-size="23" font-weight="700" fill="#ffffff">{e(ln)}</text>')
    dlines = _wrap_px(cen.get("d", "").replace("\n", " "), cw2-44, 15)[:4]
    for j, ln in enumerate(dlines):
        out.append(f'<text x="{cx}" y="{cy-6+j*23}" text-anchor="middle" font-family="Comic Sans MS, Comic Neue, cursive" font-size="15" fill="#ced4da">{e(ln)}</text>')
    cy2 = 982
    comp = sig["compare"]
    bw2 = (W - 48 - 16)//2
    out.append(f'<g filter="url(#rough-{p})"><rect x="24" y="{cy2-52}" width="{bw2}" height="100" rx="14" fill="#381418" stroke="#ff8787" stroke-width="2.2"/></g>')
    out.append(icon_glyph("alert", 42, cy2-36, 26, "#ff8787", p))
    out.append(f'<text x="80" y="{cy2-18}" font-family="Comic Sans MS, Comic Neue, cursive" font-size="15" font-weight="700" fill="#ffd9d9">Typical approach</text>')
    for j, ln in enumerate(_wrap_px(comp["others"].replace("\n", " "), bw2-110, 14)[:3]):
        out.append(f'<text x="80" y="{cy2+6+j*20}" font-family="Comic Sans MS, Comic Neue, cursive" font-size="14" fill="#a1a1aa">{e(ln)}</text>')
    x2 = 24 + bw2 + 16
    out.append(f'<g filter="url(#rough-{p})"><rect x="{x2}" y="{cy2-52}" width="{bw2}" height="100" rx="14" fill="#122e1c" stroke="#69db7c" stroke-width="2.4"/></g>')
    out.append(icon_glyph("check", x2+18, cy2-36, 26, "#69db7c", p))
    out.append(f'<text x="{x2+56}" y="{cy2-18}" font-family="Comic Sans MS, Comic Neue, cursive" font-size="15" font-weight="700" fill="#d3f9d8">{e("Instead, " + s["title"] + "…")}</text>')
    for j, ln in enumerate(_wrap_px(comp["this"].replace("\n", " "), bw2-110, 14)[:3]):
        out.append(f'<text x="{x2+56}" y="{cy2+6+j*20}" font-family="Comic Sans MS, Comic Neue, cursive" font-size="14" fill="#d3f9d8">{e(ln)}</text>')
    out.append("</svg>")
    return "".join(out)


def diagram(s):
    mode = s.get("diagram", "loop")
    if mode == "pipeline":
        return diagram_pipeline(s)
    if mode == "swarm":
        return diagram_swarm(s)
    return diagram_loop(s)

def mini_sketch(s, p):
    """Thumbnail = a smaller rendering of the Fig.1 overview diagram."""
    svg = overview_diagram(s, p, thumb=True)
    svg = svg.replace(f'filter="url(#rough-{p})"', "")
    return svg

def caps_chart(components):
    """Horizontal bar chart (SVG) of the 8 canonical harness components, scored 0-2."""
    W = 860
    row_h, pad = 44, 16
    H = len(components)*row_h + 70
    x0, x1 = 270, 800
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Capability chart">{sketch_defs("cap")}']
    out.append(f'<text x="{x0}" y="26" font-family="Comic Sans MS, Comic Neue, cursive" font-size="20" fill="#a1a1aa">absent</text>')
    out.append(f'<text x="{x1}" y="26" text-anchor="end" font-family="Comic Sans MS, Comic Neue, cursive" font-size="20" fill="#a1a1aa">core strength →</text>')
    for lvl in (0, 1):
        gx = x0 + (x1-x0)*lvl/2
        out.append(f'<line x1="{gx:.0f}" y1="38" x2="{gx:.0f}" y2="{H-44}" stroke="#333338" stroke-width="2"/>')
    for i, (name, lvl, _note) in enumerate(components):
        y = 48 + i*row_h
        w = (x1-x0) * lvl/2
        fill, stroke = PALETTE[i % len(PALETTE)]
        label = ["— absent", "◐ present", "● core"][lvl]
        out.append(f'<text x="{x0-14}" y="{y+20}" text-anchor="end" font-family="Comic Sans MS, Comic Neue, cursive" font-size="14.5" font-weight="600" fill="#e3e3e8">{e(name)}</text>')
        if w > 0:
            out.append(f'<g filter="url(#rough-cap)"><rect x="{x0}" y="{y}" width="{max(w,4):.0f}" height="26" rx="7" fill="{fill}" stroke="{stroke}" stroke-width="2"/></g>')
        else:
            out.append(f'<line x1="{x0}" y1="{y+13}" x2="{x0+46}" y2="{y+13}" stroke="#ced4da" stroke-width="3" stroke-linecap="round"/>')
        out.append(f'<text x="{x0+w+12:.0f}" y="{y+19}" font-family="Comic Sans MS, Comic Neue, cursive" font-size="12.5" fill="#a8abb3">{label}</text>')
    out.append("</svg>")
    return "".join(out)

COMPONENT_NAMES = ["Reasoning / planning", "Memory & state", "Tool use", "Code execution",
                   "Multi-agent / swarm", "Reflection & feedback", "Human-in-the-loop", "Sandboxing & safety"]

def timeline_svg(all_systems, highlight=None):
    years = sorted({s["year"] for s in all_systems})
    ymin, ymax = min(years)-0.4, max(years)+0.6
    W, row_h = 1240, 34
    H = len(all_systems)*row_h + 90
    x0, x1 = 360, 1180
    def X(y): return x0 + (x1-x0)*(y-ymin)/(ymax-ymin)
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Timeline of agent systems">{sketch_defs("tl")}']
    for y in range(int(math.ceil(ymin)), int(ymax)+1):
        out.append(f'<line x1="{X(y):.0f}" y1="44" x2="{X(y):.0f}" y2="{H-40}" stroke="#333338" stroke-width="2"/>')
        out.append(f'<text x="{X(y):.0f}" y="{H-14}" text-anchor="middle" font-family="Comic Sans MS, Comic Neue, cursive" font-size="13" fill="#a1a1aa">{y}</text>')
    ordered = sorted(all_systems, key=lambda s: (s["year"], s["slug"]))
    for i, s in enumerate(ordered):
        y = 58 + i*row_h
        hl = highlight and s["slug"] == highlight
        col = "#ff6b6b" if hl else "#d2d2d9"
        r = 9 if hl else 6.5
        out.append(f'<text x="{x0-16}" y="{y+5}" text-anchor="end" font-family="Comic Sans MS, Comic Neue, cursive" font-size="14" font-weight="{800 if hl else 600}" fill="{col}">{e(s["title"])}</text>')
        out.append(f'<g filter="url(#rough-tl)"><circle cx="{X(s["year"]):.0f}" cy="{y}" r="{r}" fill="{PALETTE[i%8][0]}" stroke="{PALETTE[i%8][1]}" stroke-width="2.2"/></g>')
        out.append(f'<text x="{X(s["year"])+16:.0f}" y="{y+5}" font-family="Comic Sans MS, Comic Neue, cursive" font-size="12.5" fill="#a1a1aa">{s["year"]}</text>')
    out.append("</svg>")
    return "".join(out)

def head(title, desc):
    return f'''<!doctype html>
<html lang="en" data-type="software">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta name="page-type" content="software">
<meta name="site-kind" content="software">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:type" content="website">
<meta name="theme-color" content="#fbfbf9">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><rect width='100' height='100' rx='20' fill='%23171717'/><text x='50' y='68' font-size='50' text-anchor='middle' fill='%23ffffff' font-family='cursive'>a</text></svg>">
<link rel="stylesheet" href="{e(ASSET_PREFIX)}assets/research.css">
</head>'''

ASSET_PREFIX = "../"

def topbar(prefix):
    return f'''<a class="skip" href="#main">Skip to content</a>
<header class="topbar"><div class="wrap topbar-in">
<a class="logo" href="{prefix}index.html"><span class="logo-mark">a</span>agent&nbsp;<small>research atlas</small></a>
<nav class="topnav" aria-label="Main">
<a href="{prefix}index.html">All systems</a>
<a href="{prefix}catalogue.html">Catalogue</a>
<a href="{prefix}index.html#compare">Comparison table</a>
<a href="/index.html">OpenCode explainer</a>
<a class="btn btn-primary btn-sm" href="https://github.com/anomalyco/opencode" target="_blank" rel="noopener">OpenCode on GitHub ↗</a>
</nav></div></header>'''

def footer():
    return '''<footer class="site"><div class="wrap">
<div class="foot">
<div><a class="logo" href="index.html"><span class="logo-mark">a</span>agent&nbsp;<small>research atlas</small></a>
<p>Agent, swarm and harness systems documented as research-style pages. Facts checked against primary sources (papers, official docs, repos) in December 2026; every claim links to its source below each system. Built with shadcn/ui design tokens &amp; components; diagrams drawn in an Excalidraw-style sketch aesthetic.</p></div>
<div><p style="margin-top:0"><strong style="color:var(--foreground)">Series</strong><br>
<a href="../index.html">How OpenCode works (flagship page)</a><br>
<a href="index.html">Research atlas — the full collection</a></p></div>
</div>
<div class="foot-note"><span>Sources verified Dec 2026 · scores are the author's coding of public docs (0 absent · 1 present · 2 core)</span><span>shadcn/ui tokens · Excalidraw-style diagrams</span></div>
</div></footer>'''

def type_badge(t):
    cls = {"Paper": "badge-paper-type", "Framework": "badge-framework", "Product": "badge-product",
           "Product / SDK": "badge-product", "SDK": "badge-product"}.get(t, "badge-outline")
    if "Paper" in t and "Framework" in t: cls = "badge-framework"
    return f'<span class="badge {cls}">{e(t)}</span>'

def dots(level):
    return '<span class="dots" aria-hidden="true">' + "".join(
        f'<i class="{"on" if i < level else ""}"></i>' for i in range(2)) + '</span>'

def page_for(s, idx, all_systems):
    comps = s["components"]  # list of [name, level, note] canonical 8
    assert [c[0] for c in comps] == COMPONENT_NAMES, s["slug"]
    score = sum(c[1] for c in comps)
    refs = "".join(
        f'<li><span class="tag">{e(r.get("kind","link"))}</span>{e(r["label"])} — <a href="{e(r["url"])}" target="_blank" rel="noopener">{e(r["url"])}</a></li>'
        for r in s["references"])
    spec_rows = [
        ("Authors / org", s["org"]),
        ("First released", str(s["year"])),
        ("Kind", s["type"]),
        ("Licence", s.get("licence", "—")),
        ("Multi-agent pattern", s["pattern"]),
        ("Harness score", f'{score} / 16 (author coding, see Fig. 5)'),
        ("Status (2026)", s["status"]),
    ]
    if s.get("repo"):
        spec_rows.append(("Repository", f'<a href="{e(s["repo"])}" target="_blank" rel="noopener">{e(s["repo"])}</a>'))
    if s.get("paper"):
        spec_rows.append(("Paper", f'<a href="{e(s["paper"])}" target="_blank" rel="noopener">{e(s["paper"])}</a>'))
    spec = "".join(f'<tr><th scope="row" style="width:210px">{e(k)}</th><td>{v}</td></tr>' for k, v in spec_rows)
    comp_rows = "".join(
        f'<tr><td><strong>{e(n)}</strong></td><td>{dots(l)}<span class="lvl-lab">{["absent","present","core"][l]}</span></td><td>{e(note)}</td></tr>'
        for n, l, note in comps)
    steps = "".join(f'<li><div><b>{e(st["t"])}</b><p>{e(st["d"])}</p></div></li>' for st in s["steps"])
    kw = "".join(f'<span class="badge badge-outline">{e(k)}</span>' for k in s.get("keywords", []))
    strengths = "".join(f'<li>{e(x)}</li>' for x in s["strengths"])
    limits = "".join(f'<li>{e(x)}</li>' for x in s["limits"])
    prev = all_systems[idx-1] if idx > 0 else None
    nxt = all_systems[idx+1] if idx < len(all_systems)-1 else None
    pager = ""
    if prev or nxt:
        pager = '<nav class="pager" aria-label="Previous and next system">'
        pager += (f'<a href="{e(prev["slug"])}.html"><small>← Previous · {prev["year"]}</small><strong>{e(prev["title"])}</strong></a>' if prev else '<span></span>')
        pager += (f'<a class="next" href="{e(nxt["slug"])}.html"><small>Next · {nxt["year"]} →</small><strong>{e(nxt["title"])}</strong></a>' if nxt else '<span></span>')
        pager += "</nav>"
    results = s.get("results") or "No single headline benchmark is claimed for this system — its contribution is architectural, evaluated qualitatively or on task suites in its paper/repo (see References). Numbers that could not be traced to a primary source are deliberately omitted here."
    fig = blueprint_diagram(s) if s.get("blueprint") else diagram(s)
    fig_ov = overview_diagram(s) if s.get("blueprint") else fig
    fig_flow = flow_diagram(s)
    fig_sig = signature_diagram(s)
    sig_title = e(s.get("signature", {}).get("title", s["title"]))
    fig_no = "Fig. 1 (detailed blueprint)" if s.get("blueprint") else "Fig. 1"
    body = f'''{head(s["title"] + " — research atlas", s["abstract"][:150])}
<body>
{topbar("../")}
<main id="main" class="paper">
<div class="wrap">
<div class="paper-head">
<p class="crumb"><a href="../index.html">research atlas</a> / Nº {idx+1:02d} / {e(s["slug"])}</p>
<div style="display:flex;gap:.5rem;flex-wrap:wrap;margin-bottom:1.1rem">{type_badge(s["type"])}<span class="badge">{s["year"]}</span><span class="badge badge-outline">{e(s.get("licence",""))}</span><span class="badge badge-outline">{e(s["pattern"])}</span></div>
<h1>{e(s["title"])}</h1>
<p class="authors">{e(s["org"])} · first released {s["year"]} · harness score <strong>{score}/16</strong></p>
<div class="abstract"><p class="lab">Abstract</p><p>{e(s["abstract"])}</p>
<div class="kw">{kw}</div></div>
<div class="tbl-wrap"><table class="tbl"><caption>At a glance</caption><tbody>{spec}</tbody></table></div>
</div>

<section class="block">
<h2 class="sec"><span class="no">Fig. 1</span> Overview — containers, actors &amp; stores</h2>
<figure class="figure" style="margin:0">{fig_ov}
<figcaption><b>Figure 1 —</b> C4 context view of {e(s["title"])} ({e(s["pattern"])}): actors at left, the system as ONE container in the middle (its three zones — harness core, execution, state &amp; memory — summarised by module count, plus a deployment/trust strip), external systems at right, persistent stores along the bottom. This figure answers <i>who talks to the system and where it runs</i>; the internal components are decomposed in Fig. 2.</figcaption></figcaption></figure>
</section>

<section class="block">
<h2 class="sec"><span class="no">Fig. 2</span> Architecture blueprint, in detail</h2>
<figure class="figure" style="margin:0">{fig}
<figcaption><b>Figure 2 —</b> {e(s["caption"])}</figcaption></figure>
</section>

<section class="block">
<h2 class="sec"><span class="no">1</span> How it works</h2>
<ol class="steps">{steps}</ol>
<p class="body">{e(s.get("patternDetail",""))}</p>
<h3 style="font-size:1.15rem;margin:2rem 0 .8rem">Detailed flow — one request, lane by lane</h3>
<figure class="figure" style="margin:0">{fig_flow}
<figcaption><b>Figure 3 —</b> Sequence view of the flow in §1: lifelines are participants (user/trigger, harness core, model·tools·world, state/stores), numbered messages are the steps above, bars mark active participants, and the ◆ decision branches into the retry/revise loop (dashed red) that real runs take on failure, denial or low confidence.</figcaption></figure>
</section>

<section class="block">
<h2 class="sec"><span class="no">2</span> Harness components</h2>
<div class="tbl-wrap"><table class="tbl"><caption>Table 1 — Harness anatomy of {e(s["title"])} (0 absent · 1 present · 2 core mechanism)</caption>
<thead><tr><th>Component</th><th>Level</th><th>Evidence in this system</th></tr></thead><tbody>{comp_rows}</tbody></table></div>
</section>

<section class="block">
<h2 class="sec"><span class="no">Fig. 5</span> Capability profile</h2>
<figure class="figure" style="margin:0">{caps_chart(comps)}
<figcaption><b>Figure 5 —</b> Author-coded capability levels from public docs/papers (Dec 2026). 2 = the mechanism is a defining feature of the system; 1 = present but peripheral; 0 = not part of the design. Total: <b>{score}/16</b>.</figcaption></figure>
</section>

<section class="block">
<h2 class="sec"><span class="no">Fig. 4</span> What only {e(s["title"])} does</h2>
<figure class="figure" style="margin:0">{fig_sig}
<figcaption><b>Figure 4 —</b> <b>{sig_title}.</b> The signature mechanism that distinguishes {e(s["title"])} from the other systems in this atlas — centre: the mechanism; around it: its moving parts; bottom strip: the conventional approach it replaces, and what it does instead. Stats are from primary sources (see References).</figcaption></figure>
</section>

<section class="block">
<h2 class="sec"><span class="no">4</span> Verified results</h2>
<div class="card card-pad"><p style="margin:0;color:var(--ink-soft)">{e(results)}</p></div>
<div class="duo" style="margin-top:1rem">
<div class="card card-pad good"><h3>Strengths</h3><ul>{strengths}</ul></div>
<div class="card card-pad bad"><h3>Limitations</h3><ul>{limits}</ul></div>
</div>
</section>

<section class="block">
<h2 class="sec"><span class="no">5</span> Place in the timeline</h2>
<figure class="figure" style="margin:0">{timeline_svg(all_systems, highlight=s["slug"])}
<figcaption><b>Figure 6 —</b> All systems in this atlas by first release (highlighted: this system). The field moves from single-agent loops (2022–23) to SDKs and production harnesses (2025–26).</figcaption></figure>
</section>

<section class="block">
<h2 class="sec"><span class="no">Refs</span> References</h2>
<ol class="refs">{refs}</ol>
{pager}
</div>
</main>
{footer().replace('href="index.html"', 'href="../index.html"').replace('href="../index.html">How OpenCode', 'href="/index.html">How OpenCode')}
<script>
document.querySelectorAll('a[href^="http"]').forEach(function(a){{a.setAttribute('target','_blank');a.setAttribute('rel','noopener');}});
</script>
</body>
</html>'''
    return body

def hub(all_systems):
    cards = []
    for i, s in enumerate(all_systems):
        score = sum(c[1] for c in s["components"])
        cards.append(f'''<a class="sys-card" href="pages/{e(s["slug"])}.html" data-type="{e(s["type"])}" data-search="{e((s["title"]+" "+s["org"]+" "+s["pattern"]+" "+" ".join(s.get("keywords",[]))).lower())}">
<div class="meta"><span class="no">Nº {i+1:02d}</span>{type_badge(s["type"])}<span class="badge badge-outline">{s["year"]}</span></div>
<div class="mini-sketch">{mini_sketch(s, f"h{i}")}</div>
<h3>{e(s["title"])}</h3>
<p>{e(s.get("tagline", s["abstract"][:140]))}</p>
<div class="meta"><span class="badge badge-outline">{e(s["pattern"])}</span><span class="badge">{score}/16 harness</span></div>
</a>''')
    rows = []
    for i, s in enumerate(all_systems):
        score = sum(c[1] for c in s["components"])
        rows.append(f'<tr><td class="num">{i+1:02d}</td><td><a href="pages/{e(s["slug"])}.html"><strong>{e(s["title"])}</strong></a></td><td>{s["year"]}</td><td>{e(s["type"])}</td><td>{e(s["pattern"])}</td><td>{e(s.get("licence","—"))}</td><td>{dots(min(2, score//6))}<span class="lvl-lab">{score}/16</span></td></tr>')
    body = f'''{head("Agent Research Atlas — swarm, harness & agentic systems", "{len(all_systems)} agent systems — AutoGPT to Antigravity — documented as research pages with Excalidraw-style diagrams, charts and verified sources.")}
<body>
{topbar("")}
<main id="main" class="paper">
<div class="wrap">
<div class="paper-head">
<p class="crumb">research atlas · December 2026 · primary-source verified</p>
<div style="display:flex;gap:.5rem;flex-wrap:wrap;margin-bottom:1.1rem"><span class="badge badge-solid">{len(all_systems)} systems</span><span class="badge badge-framework">Papers</span><span class="badge badge-framework">Frameworks</span><span class="badge badge-product">Products &amp; SDKs</span><span class="badge badge-outline">shadcn/ui · Excalidraw-style</span></div>
<h1>Agent swarms, harnesses<br>&amp; agentic systems</h1>
<p class="authors">A field guide to how AI agents are actually built — {len(all_systems)} landmark systems, each with a detailed sketched blueprint, a harness-anatomy table, a capability chart, and linked primary sources. Start with the 2022–23 papers that invented the loop; end with the production harnesses and flagship agent products of 2025–26.</p>
<div class="abstract"><p class="lab">How to read this atlas</p><p>Every page uses the same eight-component harness anatomy — reasoning, memory, tools, code execution, multi-agent structure, reflection, human-in-the-loop, sandboxing — scored 0 (absent), 1 (present) or 2 (core). Scores are the author's coding of public documentation, shown transparently in each Fig. 5 so you can disagree productively. Benchmark numbers appear only when traced to a primary source.</p></div>
</div>

<section class="block" style="padding-top:0">
<h2 class="sec"><span class="no">Fig. 0</span> The field on one timeline</h2>
<figure class="figure" style="margin:0">{timeline_svg(all_systems)}
<figcaption><b>Figure 0 —</b> First release of every system in this atlas. Notice the wave: reasoning tricks (ReAct, ToT) → autonomous loops (AutoGPT) → societies of role-playing agents (CAMEL, MetaGPT) → graphs, workflows and production SDKs.</figcaption></figure>
</section>

<section class="block">
<h2 class="sec"><span class="no">§</span> Browse the collection</h2>
<div class="filters">
<div class="searchbox"><input class="input" id="q" type="search" placeholder="Search systems, orgs, patterns…" aria-label="Search systems"></div>
<button type="button" class="chip" data-filter="all" aria-pressed="true">All</button>
<button type="button" class="chip" data-filter="Paper" aria-pressed="false">Papers</button>
<button type="button" class="chip" data-filter="Framework" aria-pressed="false">Frameworks</button>
<button type="button" class="chip" data-filter="Product" aria-pressed="false">Products / SDKs</button>
<span class="count-lab" id="count" role="status"></span>
</div>
<div class="sys-grid" id="grid">{''.join(cards)}</div>
</section>

<section class="block" id="compare">
<h2 class="sec"><span class="no">Tab.</span> All systems, compared</h2>
<div class="tbl-wrap"><table class="tbl"><caption>Table 1 — The atlas at a glance. Click any title for its full research page.</caption>
<thead><tr><th>Nº</th><th>System</th><th>Year</th><th>Kind</th><th>Pattern</th><th>Licence</th><th>Harness breadth</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></div>
<p class="body" style="margin-top:1rem">Harness breadth sums the eight coded components (max 16) from each page's Fig. 5. It measures <em>documented surface area</em>, not quality — <a href="pages/react.html">ReAct</a> scores low and changed everything anyway.</p>
</section>

<section class="block">
<h2 class="sec"><span class="no">→</span> Where OpenCode fits</h2>
<div class="card card-pad" style="display:flex;justify-content:space-between;gap:1.5rem;align-items:center;flex-wrap:wrap">
<div style="max-width:62ch"><h3 style="font-size:1.25rem">The flagship explainer that started this series</h3>
<p style="color:var(--ink-soft);margin:.5rem 0 0">How a production coding-agent harness is wired: client–server design, the permission-gated tool loop, and the full file structure — <a href="/index.html">read it here</a>. Then come back and see its cousins.</p></div>
<a class="btn btn-primary btn-lg" href="/index.html">Open the OpenCode explainer →</a>
</div>
</section>
</div>
</main>
{footer()}
<script>
var q=document.getElementById('q'), chips=[].slice.call(document.querySelectorAll('.chip')), cards=[].slice.call(document.querySelectorAll('.sys-card')), count=document.getElementById('count');
var active='all';
function apply(){{
  var needle=q.value.trim().toLowerCase(), shown=0;
  cards.forEach(function(c){{
    var okType = active==='all' || c.getAttribute('data-type').toLowerCase().indexOf(active.toLowerCase())>-1;
    var okText = !needle || c.getAttribute('data-search').indexOf(needle)>-1;
    var show = okType && okText;
    c.style.display = show ? '' : 'none';
    if(show) shown++;
  }});
  count.textContent = shown + ' of ' + cards.length + ' systems';
}}
q.addEventListener('input', apply);
chips.forEach(function(ch){{ ch.addEventListener('click', function(){{
  chips.forEach(function(c){{c.setAttribute('aria-pressed','false')}});
  ch.setAttribute('aria-pressed','true'); active=ch.getAttribute('data-filter'); apply();
}});}});
apply();
</script>
</body>
</html>'''
    return body


def catalogue_page(all_systems):
    cat_path = os.path.join(HERE, "catalogue.json")
    tier2, excluded = [], []
    if os.path.exists(cat_path):
        with open(cat_path, encoding="utf-8") as f:
            _cat = json.load(f)
        tier2, excluded = _cat.get("tier2", []), _cat.get("excluded", [])
    inc_rows = ""
    for i, s in enumerate(all_systems):
        score = sum(c[1] for c in s["components"])
        inc_rows += f'<tr><td class="num">{i+1:02d}</td><td><a href="pages/{e(s["slug"])}.html"><strong>{e(s["title"])}</strong></a></td><td>{s["year"]}</td><td>{e(s["type"])}</td><td>{e(s["pattern"])}</td><td>{e(s.get("licence","—"))}</td><td>{score}/16</td></tr>'
    t2_rows = ""
    for x in tier2:
        t2_rows += f'<tr><td><a href="{e(x["url"])}" target="_blank" rel="noopener"><strong>{e(x["name"])}</strong></a></td><td>{e(x["org"])} · {e(x["year"])}</td><td>{e(x["type"])}</td><td>{e(x["licence"])}</td><td>{e(x["note"])}</td></tr>'
    ex_rows = ""
    for x in excluded:
        ex_rows += f'<tr><td><strong>{e(x["name"])}</strong></td><td>{e(x["reason"])}</td></tr>'
    body = f'''{head("Complete Catalogue — every notable agent harness found", "The full audited list: " + str(len(all_systems)) + " systems with full research pages, plus every Tier-2 system found and why the rest were excluded.")}
<body>
{topbar("")}
<main id="main" class="paper">
<div class="wrap">
<div class="paper-head">
<p class="crumb">research atlas / complete catalogue · audited Dec 2026</p>
<div style="display:flex;gap:.5rem;flex-wrap:wrap;margin-bottom:1.1rem"><span class="badge badge-solid">{len(all_systems)} full pages</span><span class="badge badge-framework">{len(tier2)} catalogue-only</span><span class="badge badge-product">{len(excluded)} excluded (with reasons)</span><span class="badge badge-outline">primary sources only</span></div>
<h1>Complete catalogue</h1>
<p class="authors">Every notable agent, swarm, harness and agentic system found by three independent research sweeps (coding harnesses · general/browser agents · frameworks &amp; model-native stacks), cross-checked against primary sources in December 2026. <strong>DeepSeek Harness</strong> and the Meta Muse stack were verified directly at source after sweeps disagreed — see their pages for the verification notes.</p>
<div class="abstract"><p class="lab">How to read this list</p><p><strong>Full pages</strong> below each have the same six figures (overview, blueprint, detailed flow, signature mechanism, capability chart, timeline) built only from primary-source facts. <strong>Catalogue-only</strong> systems are real and notable but narrower, duplicative, enterprise-bound, or too thinly documented for a full page — listed with reasons, not silently dropped. <strong>Excluded</strong> systems were checked and rejected for stated reasons (defunct, unverified, wrong category). Star counts are as fetched in Dec 2026 and never extrapolated; vendor claims are labelled vendor claims.</p></div>
</div>
<section class="block" style="padding-top:0">
<h2 class="sec"><span class="no">A</span> Full research pages — {len(all_systems)} systems</h2>
<div class="tbl-wrap"><table class="tbl"><caption>Table A — Systems with complete research pages in this atlas</caption>
<thead><tr><th>Nº</th><th>System</th><th>Year</th><th>Kind</th><th>Pattern</th><th>Licence</th><th>Harness breadth</th></tr></thead><tbody>{inc_rows}</tbody></table></div>
</section>
<section class="block">
<h2 class="sec"><span class="no">B</span> Catalogue-only — {len(tier2)} systems</h2>
<p class="body">Real, verified systems that don't get full pages here: narrower scope, duplicative of a catalogued system, enterprise-bound platforms, or evidence too thin for six figures. Each links to its official source.</p>
<div class="tbl-wrap"><table class="tbl"><caption>Table B — Notable systems catalogued without full pages (with reasons in the notes)</caption>
<thead><tr><th>System</th><th>Org · Year</th><th>Type</th><th>Licence</th><th>Why catalogue-only / status</th></tr></thead><tbody>{t2_rows}</tbody></table></div>
</section>
<section class="block">
<h2 class="sec"><span class="no">C</span> Excluded — checked and rejected</h2>
<div class="tbl-wrap"><table class="tbl"><caption>Table C — Candidates checked and excluded, with reasons (nothing silently dropped)</caption>
<thead><tr><th>Candidate</th><th>Reason</th></tr></thead><tbody>{ex_rows}</tbody></table></div>
</section>
<section class="block">
<h2 class="sec"><span class="no">§</span> Methodology &amp; traps</h2>
<div class="duo">
<div class="card card-pad good"><h3>Licence traps (read before adopting)</h3><ul>
<li><strong>n8n</strong> = Sustainable Use (source-available, not OSI); <strong>Dify</strong> = Apache-2.0 + conditions (no multi-tenant hosting, logo retention).</li>
<li><strong>Rasa</strong> OSS is frozen (3.6.x, Jan 2025); current product is licence-keyed Rasa Pro. <strong>Botpress</strong> MIT covers SDK/CLI only.</li>
<li><strong>Mastra / Agno</strong>: enterprise directories/features are commercially licensed beyond the Apache-2.0 core.</li>
<li><strong>LangChain</strong> is catalogued (Tier-2) rather than paged to avoid duplicating the LangGraph full page.</li>
</ul></div>
<div class="card card-pad bad"><h3>Name collisions &amp; 2026 status flips</h3><ul>
<li><strong>Muse</strong> = model family ≠ Muse Code (coding harness) ≠ Muse (personal agent). <strong>AutoGen</strong> (maintenance) ≠ <strong>AG2</strong> (fork) ≠ <strong>MAF</strong> (successor). <strong>AgentScope</strong> (general) ≠ <strong>Qwen-Agent</strong> (Qwen-specific).</li>
<li><strong>Cursor → Grok Build</strong> (Nov 2026); <strong>Windsurf → Devin Desktop</strong>; <strong>Continue → acquired by Cursor</strong> (read-only); <strong>Roo Code shut down</strong> (May 2026 → ZooCode/Roomote).</li>
<li><strong>Jules closing</strong> 31 Dec 2026 → Antigravity; <strong>Gemini CLI narrowed</strong> to Enterprise (Jun 2026 → Antigravity CLI); <strong>Flowise EOL</strong> Aug 2026; <strong>Daytona</strong> repo archived Jun 2026; <strong>Mariner discontinued</strong> May 2026; <strong>Atlas deprecated</strong> → ChatGPT Work.</li>
<li>Star counts can be anomalous (MAF, DeepSeek Harness velocity) — flagged on their pages, never used as sole notability evidence.</li>
</ul></div>
</div>
</section>
</div>
</main>
{footer()}
</body>
</html>'''
    return body

def main():
    global ASSET_PREFIX
    with open(DATA, encoding="utf-8") as f:
        systems = json.load(f)
    bp_path = os.path.join(HERE, "blueprints.json")
    if os.path.exists(bp_path):
        with open(bp_path, encoding="utf-8") as f:
            blueprints = json.load(f)
        for s in systems:
            if s["slug"] in blueprints:
                s["blueprint"] = blueprints[s["slug"]]
    sig_path = os.path.join(HERE, "signatures.json")
    if os.path.exists(sig_path):
        with open(sig_path, encoding="utf-8") as f:
            signatures = json.load(f)
        for s in systems:
            if s["slug"] in signatures:
                s["signature"] = signatures[s["slug"]]
    assert len(systems) >= 20, f"expected >=20 systems, got {len(systems)}"
    os.makedirs(PAGES, exist_ok=True)
    ASSET_PREFIX = "../"
    for i, s in enumerate(systems):
        html_doc = page_for(s, i, systems)
        with open(os.path.join(PAGES, s["slug"] + ".html"), "w", encoding="utf-8") as f:
            f.write(html_doc)
        print("page:", s["slug"])
    ASSET_PREFIX = ""
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as f:
        f.write(hub(systems))
    with open(os.path.join(OUT, "catalogue.html"), "w", encoding="utf-8") as f:
        f.write(catalogue_page(systems))
    print("hub: index.html")

if __name__ == "__main__":
    main()
