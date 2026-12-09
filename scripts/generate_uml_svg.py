#!/usr/bin/env python3
"""Draws the use case diagram and the class diagrams as clean SVG and renders them to PNG.
Class members come from the COMPILED classes (javap), so the class diagrams always match the code.
Usage: python3 scripts/generate_uml_svg.py [classes-dir] [output-dir]   (needs a JDK, Pillow, Playwright)"""
import math, os, re, subprocess, sys
from PIL import ImageFont
from sequence_calls import parse_calls

classes_dir = sys.argv[1] if len(sys.argv) > 1 else "out"
out_dir = sys.argv[2] if len(sys.argv) > 2 else "docs/uml"
env = {k: v for k, v in os.environ.items() if k not in ("JAVA_TOOL_OPTIONS", "_JAVA_OPTIONS")}
# private methods are normally left out, but those the sequence diagrams call are shown, so both views agree
USED = {}
for _f, _line, _cls, _names in parse_calls(out_dir):
    USED.setdefault(_cls, set()).update(_names)
FONT = "Liberation Sans, Arial, Helvetica, sans-serif"
FD = "/usr/share/fonts/truetype/liberation/"
_fonts = {}

def tw(text, size, bold=False, italic=False):
    key = (size, bold, italic)
    if key not in _fonts:
        name = "LiberationSans-" + ("BoldItalic" if bold and italic else "Bold" if bold else "Italic" if italic else "Regular") + ".ttf"
        _fonts[key] = ImageFont.truetype(FD + name, size)
    return _fonts[key].getlength(text)

def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

LINE = "#2b2b2b"
class Svg:
    def __init__(self, w, h):
        self.w, self.h, self.parts = w, h, []
    def add(self, s):
        self.parts.append(s)
    def text(self, x, y, s, size=14, bold=False, italic=False, anchor="start", fill="#111", underline=False):
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" fill="{fill}"'
                 + (' font-weight="bold"' if bold else "") + (' font-style="italic"' if italic else "")
                 + (' text-decoration="underline"' if underline else "") + f'>{esc(s)}</text>')
    def line(self, x1, y1, x2, y2, dash=False, w=1.4):
        self.add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{LINE}" stroke-width="{w}"'
                 + (' stroke-dasharray="7 5"' if dash else "") + "/>")
    def poly(self, pts, dash=False):
        self.add('<polyline fill="none" stroke="%s" stroke-width="1.4"%s points="%s"/>' % (
            LINE, ' stroke-dasharray="7 5"' if dash else "", " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)))
    def header(self, title, subtitle):
        self.text(40, 46, title, 26, bold=True)
        self.text(40, 72, subtitle, 14, fill="#555")
        self.line(40, 84, self.w - 40, 84, w=1.2)
    def save(self, name):
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}" '
               f'font-family="{FONT}"><rect width="100%" height="100%" fill="white"/>' + "".join(self.parts) + "</svg>")
        open(f"{out_dir}/{name}.svg", "w").write(svg)
        return svg

def arrowhead(s, tip, frm, kind):
    """kind: open (>), tri (hollow triangle), diamond (hollow)"""
    dx, dy = tip[0] - frm[0], tip[1] - frm[1]
    d = math.hypot(dx, dy) or 1
    ux, uy = dx / d, dy / d
    px, py = -uy, ux
    if kind == "open":
        a = (tip[0] - 12 * ux + 6 * px, tip[1] - 12 * uy + 6 * py)
        b = (tip[0] - 12 * ux - 6 * px, tip[1] - 12 * uy - 6 * py)
        s.add(f'<polyline fill="none" stroke="{LINE}" stroke-width="1.4" points="{a[0]:.1f},{a[1]:.1f} {tip[0]:.1f},{tip[1]:.1f} {b[0]:.1f},{b[1]:.1f}"/>')
    elif kind == "tri":
        a = (tip[0] - 16 * ux + 9 * px, tip[1] - 16 * uy + 9 * py)
        b = (tip[0] - 16 * ux - 9 * px, tip[1] - 16 * uy - 9 * py)
        s.add(f'<polygon fill="white" stroke="{LINE}" stroke-width="1.4" points="{tip[0]:.1f},{tip[1]:.1f} {a[0]:.1f},{a[1]:.1f} {b[0]:.1f},{b[1]:.1f}"/>')
    elif kind == "diamond":
        m = (tip[0] - 9 * ux, tip[1] - 9 * uy)
        a = (m[0] + 6 * px, m[1] + 6 * py)
        b = (m[0] - 6 * px, m[1] - 6 * py)
        e = (tip[0] - 18 * ux, tip[1] - 18 * uy)
        s.add(f'<polygon fill="white" stroke="{LINE}" stroke-width="1.4" points="{tip[0]:.1f},{tip[1]:.1f} {a[0]:.1f},{a[1]:.1f} {e[0]:.1f},{e[1]:.1f} {b[0]:.1f},{b[1]:.1f}"/>')

def edge(s, pts, kind="assoc", label=None, lpos=None, m_start=None, m_end=None):
    """kind: assoc (solid open arrow), dep (dashed open arrow), gen (solid + hollow triangle),
    real (dashed + hollow triangle), agg (solid, diamond at the first point), plain (no head)."""
    dashed = kind in ("dep", "real")
    pts = list(pts)
    shorten = {"tri": 16}
    if kind in ("gen", "real"):
        a, b = pts[-2], pts[-1]
        d = math.hypot(b[0] - a[0], b[1] - a[1]) or 1
        s.poly(pts[:-1] + [(b[0] - (b[0] - a[0]) / d * 16, b[1] - (b[1] - a[1]) / d * 16)], dashed)
        arrowhead(s, pts[-1], pts[-2], "tri")
    elif kind == "agg":
        a, b = pts[0], pts[1]
        d = math.hypot(b[0] - a[0], b[1] - a[1]) or 1
        s.poly([(a[0] + (b[0] - a[0]) / d * 18, a[1] + (b[1] - a[1]) / d * 18)] + pts[1:])
        arrowhead(s, pts[0], pts[1], "diamond")
    else:
        s.poly(pts, dashed)
        if kind in ("assoc", "dep"):
            arrowhead(s, pts[-1], pts[-2], "open")
    if label:
        s.text(lpos[0], lpos[1], label, 12, italic=True, anchor="middle", fill="#333")
    if m_start:
        s.text(m_start[0], m_start[1], m_start[2], 12, anchor=m_start[3] if len(m_start) > 3 else "start", fill="#333")
    if m_end:
        s.text(m_end[0], m_end[1], m_end[2], 12, anchor=m_end[3] if len(m_end) > 3 else "start", fill="#333")

# ------------------------------------------------------------------ class boxes (from the compiled code)
PACKAGES = {
    "model": ["Person", "Guest", "Staff", "UserAccount", "Room", "Reservation", "Role", "RoomType", "RoomStatus", "ReservationStatus"],
    "service": ["AuthenticationManager", "GuestManager", "RoomManager", "ReservationManager"],
    "storage": ["DataStore", "FileDataStore"],
    "util": ["Validator", "IdGenerator"],
    "exception": ["ValidationException", "RoomNotAvailableException", "ReservationNotFoundException"],
    "ui": ["MenuUI"],
}
pkg_of = {c: p for p, cs in PACKAGES.items() for c in cs}
pkg_of["Main"] = ""
pkg_of["Snapshot"] = "storage"

def fqcn(n):
    if n == "Snapshot":
        return "hotel.storage.FileDataStore$Snapshot"
    return f"hotel.{pkg_of[n]}.{n}" if pkg_of[n] else f"hotel.{n}"

def simple(t):
    return re.sub(r"(?:[a-z_][a-z0-9_]*\.)+([A-Z])", r"\1", t).replace("hotel.", "")

def describe(name):
    out = subprocess.run(["javap", "-p", "-cp", classes_dir, fqcn(name)], capture_output=True, text=True, check=True, env=env).stdout
    lines = [l for l in out.splitlines() if l.strip() and not l.startswith("Compiled")]
    header, body = lines[0], lines[1:-1]
    kind = ("enum" if "extends java.lang.Enum" in header else "interface" if " interface " in header
            else "abstract" if "abstract class" in header else "class")
    attrs, methods, consts = [], [], []
    for line in body:
        d = line.strip().rstrip(";")
        if d.startswith("static {}") or "serialVersionUID" in d or "$" in d.split("(")[0]:
            continue
        static = " static " in f" {d} "
        vis = "+" if d.startswith("public") else "-" if d.startswith("private") else "#" if d.startswith("protected") else "~"
        d = re.sub(r"\b(public|private|protected|static|final|abstract|default|synchronized|transient|native)\b ?", "", d).strip()
        d = re.sub(r" throws .*$", "", d)
        if kind == "enum":
            if "(" not in d and simple(d.rsplit(" ", 1)[0]) == name:
                consts.append((d.rsplit(" ", 1)[1], False))
            continue
        if "(" in d:
            head, rest = d.split("(", 1)
            params = simple(rest.rsplit(")", 1)[0])
            toks = head.split()
            member, ret = simple(toks[-1]), simple(" ".join(toks[:-1]))
            if member == name:                       # constructor
                ret = ""
            methods.append((f"{vis} {member}({params})" + (f": {ret}" if ret else ""), static))
        else:
            typ, member = simple(d).rsplit(" ", 1)
            attrs.append((f"{vis} {member}: {typ}", static))
    return kind, attrs, methods, consts

STEREO = {"enum": "«enumeration»", "interface": "«interface»", "abstract": "«abstract»"}
FS, ROW, HDR_PAD = 13, 19, 8

class Box:
    def __init__(self, name, compact=False, stereotype=None):
        self.name, self.compact = name, compact
        if name == "Exception":
            self.kind, self.attrs, self.methods, self.consts = "class", [], [], []
        else:
            self.kind, self.attrs, self.methods, self.consts = describe(name)
        if self.kind == "enum":
            self.attrs = [(c, False) for c, _ in self.consts]
            self.methods = []
        self.stereo = stereotype or STEREO.get(self.kind)
        title_w = tw(name, 15, bold=True, italic=self.kind in ("abstract", "interface"))
        rows = [] if compact else [t for t, _ in self.attrs + self.methods]
        self.w = int(max([title_w] + [tw(t, FS) for t in rows] + ([tw(self.stereo, 12)] if self.stereo else [])) + 28)
        self.w = max(self.w, 120)
        self.hh = 24 + (16 if self.stereo else 0)
        self.ha = 0 if compact else (max(len(self.attrs), 0) * ROW + 10 if self.attrs else 10)
        self.hm = 0 if compact or self.kind == "enum" else (len(self.methods) * ROW + 10 if self.methods else 10)
        self.h = self.hh + self.ha + self.hm
        self.x = self.y = 0
    def at(self, x, y):
        self.x, self.y = x, y
        return self
    # anchors
    def top(self, f=0.5): return (self.x + self.w * f, self.y)
    def bottom(self, f=0.5): return (self.x + self.w * f, self.y + self.h)
    def left(self, f=0.5): return (self.x, self.y + self.h * f)
    def right(self, f=0.5): return (self.x + self.w, self.y + self.h * f)
    def left_at(self, dy): return (self.x, self.y + dy)
    def right_at(self, dy): return (self.x + self.w, self.y + dy)
    def draw(self, s):
        x, y, w = self.x, self.y, self.w
        s.add(f'<rect x="{x}" y="{y}" width="{w}" height="{self.h}" fill="white" stroke="{LINE}" stroke-width="1.4"/>')
        s.add(f'<rect x="{x}" y="{y}" width="{w}" height="{self.hh}" fill="#e6e6e6" stroke="{LINE}" stroke-width="1.4"/>')
        ty = y + 18
        if self.stereo:
            s.text(x + w / 2, ty, self.stereo, 12, anchor="middle", fill="#444")
            ty += 16
        s.text(x + w / 2, ty, self.name, 15, bold=True, italic=self.kind in ("abstract", "interface"), anchor="middle")
        if self.compact:
            return
        cy = y + self.hh
        for t, st in self.attrs:
            s.text(x + 10, cy + 5 + 14, t, FS, underline=st); cy += ROW
        cy = y + self.hh + self.ha
        if self.kind != "enum":
            s.line(x, cy, x + w, cy, w=1.2)
            for t, st in self.methods:
                s.text(x + 10, cy + 5 + 14, t, FS, underline=st); cy += ROW

def place_row(boxes, y, x0, gap):
    x = x0
    for b in boxes:
        b.at(x, y); x += b.w + gap
    return x - gap

SUB = "Hotel Reservation System  |  Java 17, command-line interface"

# ------------------------------------------------------------------ Class diagram A: domain model
def domain():
    B = {n: Box(n) for n in ["Person", "Staff", "Guest", "UserAccount", "Role", "Reservation", "ReservationStatus", "Room", "RoomType", "RoomStatus"]}
    P, St, G, U, Ro, R, RS, Rm, RT, RSt = (B[k] for k in ["Person", "Staff", "Guest", "UserAccount", "Role", "Reservation", "ReservationStatus", "Room", "RoomType", "RoomStatus"])
    top = 130
    gy = top + P.h + 100
    St.at(60, gy)
    G.at(St.x + St.w + 110, gy)
    P.at((St.x + G.x + G.w) / 2 - P.w / 2, top)
    U.at(60, gy + max(St.h, G.h) + 90)
    Ro.at(G.x + 0, U.y)
    R.at(G.x + G.w + 190, gy)
    RS.at(R.x + R.w + 150, gy)
    Rm.at(R.x, R.y + R.h + 90)
    RT.at(RS.x, Rm.y)
    RSt.at(RS.x, Rm.y + RT.h + 40)
    W = int(RS.x + RS.w + 60)
    H = int(max(Rm.y + Rm.h, RSt.y + RSt.h, U.y + U.h, Ro.y + Ro.h) + 60)
    s = Svg(W, H)
    s.header("1. Domain model: class diagram", SUB)
    # edges
    bus = P.bottom()[1] + 45
    s.poly([P.bottom(), (P.bottom()[0], bus)])
    s.poly([(St.top()[0], bus), (G.top()[0], bus)])
    for b in (St, G):
        s.poly([(b.top()[0], bus), b.top()])
    arrowhead(s, P.bottom(), (P.bottom()[0], bus), "tri")
    s.add(f'<polygon fill="none" points="0,0"/>')
    edge(s, [U.right(0.5), (Ro.x, U.y + U.h / 2)], "assoc", "role", ((U.x + U.w + Ro.x) / 2, U.y + U.h / 2 - 8))
    gx = U.x + U.w + 22
    edge(s, [(U.x + U.w, U.y + 14), (gx, U.y + 14), (gx, G.y + G.h / 2), (G.x, G.y + G.h / 2)], "dep")
    s.text(gx - 8, (U.y + G.y + G.h) / 2, "guestId", 12, italic=True, anchor="end", fill="#333")
    s.text(gx - 8, (U.y + G.y + G.h) / 2 + 15, "(GUEST accounts only)", 11, italic=True, anchor="end", fill="#333")
    edge(s, [R.left(0.2), (G.x + G.w, R.y + R.h * 0.2)], "assoc", "guest", ((G.x + G.w + R.x) / 2, R.y + R.h * 0.2 - 8),
         m_start=(R.x - 6, R.y + R.h * 0.2 + 16, "0..*", "end"), m_end=(G.x + G.w + 6, R.y + R.h * 0.2 + 16, "1"))
    edge(s, [R.right(0.2), (RS.x, R.y + R.h * 0.2)], "assoc", "status", ((R.x + R.w + RS.x) / 2, R.y + R.h * 0.2 - 8))
    cxm = Rm.x + Rm.w / 2
    edge(s, [(cxm, R.y + R.h), Rm.top()], "assoc", "room", (cxm + 28, (R.y + R.h + Rm.y) / 2 + 4),
         m_start=(cxm + 8, R.y + R.h + 16, "0..*"), m_end=(cxm + 8, Rm.y - 8, "1"))
    edge(s, [Rm.right(0.2), (RT.x, Rm.y + Rm.h * 0.2)], "assoc", "type", ((Rm.x + Rm.w + RT.x) / 2, Rm.y + Rm.h * 0.2 - 8))
    ys = Rm.y + Rm.h * 0.8
    edge(s, [Rm.right(0.8), (RSt.x - 40, ys), (RSt.x - 40, RSt.y + RSt.h / 2), (RSt.x, RSt.y + RSt.h / 2)], "assoc", "status",
         (RSt.x - 62, (ys + RSt.y + RSt.h / 2) / 2))
    for b in B.values():
        b.draw(s)
    return s.save("10_class_domain"), W, H

# ------------------------------------------------------------------ Class diagram B: the four managers
def services():
    A, Gm, Rv, Rm = (Box(n) for n in ["AuthenticationManager", "GuestManager", "ReservationManager", "RoomManager"])
    ds = Box("DataStore", compact=True)
    top, rail = 130, 30
    xl = 70
    xr = xl + max(A.w, Gm.w) + 150
    A.at(xl, top); Gm.at(xl, top + A.h + 70)
    Rv.at(xr, top); Rm.at(xr, top + Rv.h + 70)
    W = int(max(Rv.x + Rv.w, Rm.x + Rm.w) + 70)
    bottom = max(Gm.y + Gm.h, Rm.y + Rm.h)
    bus = bottom + 50
    ds.at(W / 2 - ds.w / 2, bus + 55)
    H = int(ds.y + ds.h + 90)
    s = Svg(W, H)
    s.header("2. The four managers: class diagram", SUB)
    # ReservationManager -> RoomManager
    edge(s, [Rv.bottom(0.5), Rm.top(0.5)], "assoc", "rooms", (Rv.x + Rv.w / 2 + 36, Rv.y + Rv.h + 40))
    # all managers -> DataStore through a bus; the upper boxes use the outer rails
    s.poly([(rail, A.y + A.h / 2), (A.x, A.y + A.h / 2)])
    s.poly([(rail, A.y + A.h / 2), (rail, bus)])
    s.poly([(Rv.x + Rv.w, Rv.y + Rv.h / 2), (W - rail, Rv.y + Rv.h / 2)])
    s.poly([(W - rail, Rv.y + Rv.h / 2), (W - rail, bus)])
    s.poly([Gm.bottom(), (Gm.bottom()[0], bus)])
    s.poly([Rm.bottom(), (Rm.bottom()[0], bus)])
    s.poly([(rail, bus), (W - rail, bus)])
    edge(s, [(ds.top()[0], bus), ds.top()], "assoc")
    s.text(ds.top()[0] + 10, bus + 24, "store", 12, italic=True, fill="#333")
    s.text(40, H - 30, "GuestManager, RoomManager and ReservationManager call Validator.requireRole; AuthenticationManager uses only its input rules (see diagram 4).", 13, italic=True, fill="#444")
    for q in (A, Gm, Rv, Rm, ds):
        q.draw(s)
    return s.save("11_class_services"), W, H

# ------------------------------------------------------------------ Class diagram B2: the user interface
def ui():
    M = Box("MenuUI")
    mg = [Box(n, compact=True) for n in ["AuthenticationManager", "GuestManager", "ReservationManager", "RoomManager"]]
    side = [(Box("UserAccount", compact=True), "user", "assoc"), (Box("Guest", compact=True), "creates", "dep"),
            (Box("Room", compact=True), "creates", "dep"), (Box("IdGenerator", compact=True), "newId", "dep")]
    top = 130
    x1 = place_row(mg, top + M.h + 110, 50, 30)
    mx = (50 + x1) / 2 - M.w / 2
    M.at(mx, top)
    colx = M.x + M.w + 95
    for i, (bx, _, _) in enumerate(side):
        bx.at(colx, top + 60 + i * 80)
    W = int(max(x1 + 50, colx + max(bx.w for bx, _, _ in side) + 40))
    H = int(mg[0].y + mg[0].h + 60)
    s = Svg(W, H)
    s.header("3. User interface: class diagram", SUB)
    bus = M.bottom()[1] + 50
    s.poly([M.bottom(), (M.bottom()[0], bus)])
    s.poly([(mg[0].top()[0], bus), (mg[-1].top()[0], bus)])
    for b in mg:
        edge(s, [(b.top()[0], bus), b.top()], "assoc")
    s.text(M.bottom()[0] + 10, bus - 8, "uses", 12, italic=True, fill="#333")
    for bx, label, kind in side:
        y = bx.y + bx.h / 2
        edge(s, [(M.x + M.w, y), (bx.x, y)], kind, label, ((M.x + M.w + bx.x) / 2, y - 8))
    for q in [M] + mg + [bx for bx, _, _ in side]:
        q.draw(s)
    return s.save("13_class_ui"), W, H

# ------------------------------------------------------------------ Class diagram C: storage, utilities, exceptions, Main
def support():
    Mn = Box("Main")
    ds, fs, snap = Box("DataStore"), Box("FileDataStore"), Box("Snapshot", stereotype="«record»")
    val, idg = Box("Validator"), Box("IdGenerator")
    ex = Box("Exception", compact=True)
    ve, re_, rn = Box("ValidationException", compact=True), Box("RoomNotAvailableException", compact=True), Box("ReservationNotFoundException", compact=True)
    row = [Box(n, compact=True) for n in ["MenuUI", "AuthenticationManager", "GuestManager", "RoomManager", "ReservationManager"]]
    menu, auth, gm, rmg, rsv = row
    resv = Box("Reservation", compact=True)
    top = 160
    Mn.at(60, top)
    x = Mn.x + Mn.w + 90
    for b in row:
        b.at(x, top + (Mn.h - b.h) / 2); x += b.w + 40
    resv.at(x + 30, top + (Mn.h - resv.h) / 2)
    low = top + Mn.h + 150
    fs.at(60, low)
    ds.at(fs.x + fs.w + 150, low)
    val.at(ds.x + ds.w + 150, low)
    idg.at(val.x + val.w + 110, low)
    snap.at(fs.x, fs.y + fs.h + 80)
    exy = max(ds.y + ds.h, val.y + val.h) + 110
    ex.at(val.x + val.w / 2 - ex.w / 2, exy)
    total = ve.w + re_.w + rn.w + 80
    start = ex.x + ex.w / 2 - total / 2
    ve.at(start, exy + ex.h + 90); re_.at(ve.x + ve.w + 40, ve.y); rn.at(re_.x + re_.w + 40, ve.y)
    W = int(max(idg.x + idg.w, resv.x + resv.w, rn.x + rn.w) + 60)
    H = int(max(ve.y + ve.h, snap.y + snap.h) + 60)
    s = Svg(W, H)
    s.header("4. Storage, utilities, exceptions and Main: class diagram", SUB)
    # Main creates the data store, the user interface and the four managers
    edge(s, [Mn.bottom(0.3), fs.top(0.3)], "dep", "creates", (Mn.x + Mn.w * 0.3 + 44, (Mn.y + Mn.h + fs.y) / 2 + 4))
    bus = top - 45
    s.poly([Mn.top(), (Mn.top()[0], bus)])
    s.poly([(Mn.top()[0], bus), (row[-1].top()[0], bus)])
    for b in row:
        edge(s, [(b.top()[0], bus), b.top()], "dep")
    s.text(Mn.top()[0] + 14, bus - 8, "creates", 12, italic=True, fill="#333")
    # IdGenerator is called by MenuUI, AuthenticationManager and Reservation
    bus2 = top + Mn.h / 2 + 50
    for b in (menu, auth, resv):
        s.poly([b.bottom(), (b.bottom()[0], bus2)])
    s.poly([(menu.bottom()[0], bus2), (idg.top()[0], bus2)])
    s.poly([(resv.bottom()[0], bus2), (idg.top()[0], bus2)])
    edge(s, [(idg.top()[0], bus2), idg.top()], "dep", "newId", (idg.top()[0] + 34, (bus2 + idg.y) / 2))
    edge(s, [fs.right(0.12), (ds.x, fs.y + fs.h * 0.12)], "real", "implements", ((fs.x + fs.w + ds.x) / 2, fs.y + fs.h * 0.12 - 8))
    edge(s, [fs.bottom(0.5), snap.top(0.5)], "dep", "creates on save", (fs.x + fs.w / 2 + 70, (fs.y + fs.h + snap.y) / 2 + 4))
    edge(s, [val.left(0.12), (ds.x + ds.w, val.y + val.h * 0.12)], "dep", "requireRole", ((ds.x + ds.w + val.x) / 2, val.y + val.h * 0.12 - 8))
    gb = ex.bottom()[1] + 45
    s.poly([ex.bottom(), (ex.bottom()[0], gb)])
    s.poly([(ve.top()[0], gb), (rn.top()[0], gb)])
    for b in (ve, re_, rn):
        s.poly([(b.top()[0], gb), b.top()])
    arrowhead(s, ex.bottom(), (ex.bottom()[0], gb), "tri")
    s.text(ex.x + ex.w + 20, ex.y + 18, "Thrown by Validator and the managers", 12, italic=True, fill="#444")
    s.text(snap.x, snap.y + snap.h + 24, "Snapshot is a private nested record of FileDataStore.", 12, italic=True, fill="#444")
    for b in [Mn, fs, ds, val, idg, snap, ex, ve, re_, rn, resv] + row:
        b.draw(s)
    return s.save("12_class_support"), W, H

# ------------------------------------------------------------------ Use case diagram
def use_cases():
    W, H = 1570, 1090
    s = Svg(W, H)
    s.header("Hotel Reservation System  |  Use Case Diagram", "Actors: Guest, Staff, Administrator  |  UC-10 is abstract; UC-11 to UC-14 specialize it")
    s.add(f'<rect x="155" y="105" width="1290" height="945" fill="white" stroke="{LINE}" stroke-width="1.6"/>')
    s.text(170, 132, "Hotel Reservation System", 15, bold=True)
    cx, rx, ry = 480, 150, 30
    ys = [200, 295, 390, 490, 590, 690, 790, 890, 985]
    names = ["UC-01  Log In", "UC-02  Register Account", "UC-03  Search Available Rooms", "UC-04  Make Reservation", "UC-05  Cancel Reservation",
             "UC-06  Check In Guest", "UC-07  Check Out Guest", "UC-08  View Reservation History", "UC-09  Manage Guest Information"]
    E = {i + 1: (cx, ys[i], rx, ry, names[i]) for i in range(9)}
    # Manage Rooms hierarchy
    mr = (1050, 740, 150, 30, "UC-10  Manage Rooms")
    kids = [(11, "UC-11  Add Room", 790), (12, "UC-12  Edit Room", 975), (13, "UC-13  Remove Room", 1160), (14, "UC-14  Change Room Status", 1345)]
    ky = 985
    E[10] = mr
    actors = {"Guest": (62, 400, [1, 2, 3, 4, 5, 8]),
              "Staff": (62, 880, [1, 3, 4, 5, 6, 7, 8, 9]),
              "Administrator": (1497, 380, [1, 5, 8, 10])}
    for nm, (ax, ay, ucs) in actors.items():
        side = -1 if ax < 700 else 1
        for u in ucs:
            e = E[u]
            if u == 10:
                tx, ty = e[0] + 118, e[1] - 18
            else:
                tx, ty = e[0] + side * e[2], e[1]
            s.line(ax, ay + 6, tx, ty, w=1.3)
    # extend: UC-04 -> UC-03
    s.add(f'<line x1="{cx}" y1="{ys[3]-ry}" x2="{cx}" y2="{ys[2]+ry+2}" stroke="{LINE}" stroke-width="1.4" stroke-dasharray="7 5"/>')
    arrowhead(s, (cx, ys[2] + ry), (cx, ys[3] - ry), "open")
    s.text(cx + 10, (ys[2] + ry + ys[3] - ry) / 2 + 5, "«extend»", 13, italic=True)
    # generalisation: kids -> UC-10 through a bus
    mid = (mr[1] + mr[3] + ky - ry) / 2 + 12
    tip = (mr[0], mr[1] + mr[3])
    s.poly([(tip[0], tip[1] + 16), (tip[0], mid)])
    s.poly([(kids[0][2], mid), (kids[-1][2], mid)])
    for _, _, kx in kids:
        s.poly([(kx, mid), (kx, ky - ry)])
    arrowhead(s, tip, (tip[0], mid), "tri")
    # ellipses on top of the lines
    def ellipse(c, italic=False):
        x, y, a, b, label = c
        s.add(f'<ellipse cx="{x}" cy="{y}" rx="{a}" ry="{b}" fill="white" stroke="{LINE}" stroke-width="1.5"/>')
        s.text(x, y + 5, label, 14.5, italic=italic, anchor="middle")
    for k, c in E.items():
        ellipse(c, italic=(k == 10))
    for n, label, kx in kids:
        ellipse((kx, ky, 82, 34, label.replace("  ", "\n")[:0] or label), False) if False else None
    # children ellipses are narrower: wrap the label in two lines
    for n, label, kx in kids:
        s.add(f'<ellipse cx="{kx}" cy="{ky}" rx="84" ry="36" fill="white" stroke="{LINE}" stroke-width="1.5"/>')
        code, rest = label.split("  ")
        if n == 14:
            s.text(kx, ky - 6, code, 14, anchor="middle"); s.text(kx, ky + 14, rest, 14, anchor="middle")
        else:
            s.text(kx, ky - 6, code, 14, anchor="middle"); s.text(kx, ky + 14, rest, 14, anchor="middle")
    # actors (stick figures)
    for nm, (ax, ay, _) in actors.items():
        s.add(f'<circle cx="{ax}" cy="{ay-30}" r="12" fill="white" stroke="{LINE}" stroke-width="1.6"/>')
        s.line(ax, ay - 18, ax, ay + 22, w=1.6); s.line(ax - 24, ay - 6, ax + 24, ay - 6, w=1.6)
        s.line(ax, ay + 22, ax - 20, ay + 52, w=1.6); s.line(ax, ay + 22, ax + 20, ay + 52, w=1.6)
        s.text(ax, ay + 76, nm, 15, bold=True, anchor="middle")
    return s.save("01_use_case_diagram"), W, H

def render(items):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        for name, (svg, w, h) in items.items():
            pg = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=2)
            pg.set_content(f'<html><body style="margin:0">{svg}</body></html>')
            pg.screenshot(path=f"{out_dir}/{name}.png", clip={"x": 0, "y": 0, "width": w, "height": h})
            pg.close()
        b.close()

if __name__ == "__main__":
    res = {"01_use_case_diagram": use_cases(), "10_class_domain": domain(), "11_class_services": services(), "13_class_ui": ui(), "12_class_support": support()}
    render(res)
    print({k: (v[1], v[2]) for k, v in res.items()})
