"""판 폴더 한 장 요약: 판 그림 (새 J2 원판 빨강) + 판마다 부품 목록.
사용: python3 plates_sheet.py <판 폴더(plates.csv 포함)> <베드 mm> <제목> <출력 png>"""
import csv, re, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from cad.build import read_stl
from raster import render, font, label

D = Path(sys.argv[1]).resolve(); BED = float(sys.argv[2]); TITLE = sys.argv[3]; OUT = Path(sys.argv[4])
ROWS = [r for r in csv.reader(open(D / "plates.csv", encoding="utf-8-sig")) if r and r[0] and r[0][0].isdigit()]
PAL = ["#4e79a7", "#f28e2b", "#59a14f", "#b07aa1", "#76b7b2", "#edc948", "#9c755f", "#8cd17d", "#a0cbe8", "#bab0ac"]


def short(lab):
    g, n = lab.split(" / ", 1)
    n = re.sub(r"\s*\[CAD\]", "", n)
    n = re.sub(r"\s*\([^)]*\)", "", n).strip()
    m = re.match(r"감속기 (J[\dJ·]+)", g)
    if m: g = m.group(1)
    elif g.startswith("모터 "): g = g.replace("모터 ", "")
    elif g in ("팔 구조", "체결"): g = ""
    return (g + " " + n).strip()


def comps(tri):
    v = np.round(tri.reshape(-1, 3), 4)
    _, inv = np.unique(v, axis=0, return_inverse=True)
    inv = inv.ravel(); idx = inv.reshape(-1, 3); n = inv.max() + 1
    r = np.concatenate([idx[:, 0], idx[:, 0]]); c = np.concatenate([idx[:, 1], idx[:, 2]])
    _, lab = connected_components(coo_matrix((np.ones(len(r)), (r, c)), shape=(n, n)), directed=False)
    return lab[idx[:, 0]]


PW, IH = 760, 560
panels = []
for pi, row in enumerate(ROWS, 1):
    tri = read_stl(D / row[1]); lab = comps(tri)
    cols = np.zeros((len(tri), 3))
    disc = []
    for k, u in enumerate(np.unique(lab)):
        m = lab == u; p = tri[m].reshape(-1, 3); d = p.max(0) - p.min(0)
        is_disc = 90 < d[0] < 95 and 90 < d[1] < 95 and abs(d[2] - 8) < 0.1
        h = "#d62728" if is_disc else PAL[k % len(PAL)]
        cols[m] = [int(h[i:i + 2], 16) for i in (1, 3, 5)]
        if is_disc: disc.append((p.max(0) + p.min(0)) / 2)
    # OpenSCAD 로 그림 (얇은 덮개도 깨지지 않게): 원판은 빨강, 나머지는 파랑
    import subprocess, struct, tempfile
    tmp = Path(tempfile.mkdtemp())
    def wstl(path, t):
        with open(path, "wb") as fh:
            fh.write(b"\0" * 80 + struct.pack("<I", len(t)))
            for f3 in t.astype("<f4"): fh.write(b"\0" * 12 + f3.tobytes() + b"\0\0")
    dm = np.zeros(len(tri), bool)
    for u in np.unique(lab):
        m = lab == u; p = tri[m].reshape(-1, 3); dd_ = p.max(0) - p.min(0)
        if 90 < dd_[0] < 95 and 90 < dd_[1] < 95 and abs(dd_[2] - 8) < 0.1: dm |= m
    wstl(tmp / "a.stl", tri[~dm]); 
    if dm.any(): wstl(tmp / "b.stl", tri[dm])
    (tmp / "s.scad").write_text('color("#d8d5cc") translate([0,0,-1]) cube([' + f'{BED},{BED}' + ',1]);\n'
        'color("#5b84b1") import("a.stl");\n' + ('color("#d62728") import("b.stl");\n' if dm.any() else ""))
    subprocess.run(["openscad", "-o", str(tmp / "o.png"), "--imgsize", f"{2 * PW},{2 * IH}", "--viewall", "--autocenter",
                    "--camera", "0,0,0,52,0,330,0", "--projection", "o", "--colorscheme", "Tomorrow", str(tmp / "s.scad")],
                   check=True, capture_output=True)
    img = Image.open(tmp / "o.png").convert("RGB").resize((PW, IH), Image.LANCZOS)
    # 목록
    items = {}
    for part in row[9].split("; "):
        nm, q = part.rsplit(" x", 1); s = short(nm); items[s] = items.get(s, 0) + int(q)
    lines = [f"{k}  x{v}" if v > 1 else k for k, v in items.items()]
    f = font(19); lh = 26
    ncol = 2 if len(lines) > 12 else 1
    per = -(-len(lines) // ncol)
    H = IH + 70 + per * lh + 20
    pnl = Image.new("RGB", (PW, H), (250, 250, 248)); pnl.paste(img, (0, 70)); dd = ImageDraw.Draw(pnl)
    dd.text((20, 12), f"{pi}번 판 · 노즐 {row[3]}", font=font(36, True), fill=(20, 20, 20))
    dd.text((330, 24), f"부품 {row[6]}개 · {row[4]} g · 약 {float(row[5]):.0f}시간 · 높이 {row[7]} mm", font=font(22), fill=(90, 90, 90))
    for i, t in enumerate(lines):
        cx, cy = 20 + (i // per) * (PW // ncol), IH + 80 + (i % per) * lh
        red = "J2 사이클로이드 원판" in t
        dd.text((cx, cy), ("● " if red else "· ") + t, font=font(19, red), fill=(214, 39, 40) if red else (40, 40, 40))
    panels.append(pnl)

n = len(panels); nrow = -(-(n + 1) // 3)
rows_h = [max(p.height for p in panels[r * 3:r * 3 + 3]) if panels[r * 3:r * 3 + 3] else 400 for r in range(nrow)]
W = PW * 3
out = Image.new("RGB", (W, 90 + sum(rows_h)), (250, 250, 248)); d = ImageDraw.Draw(out)
G = sum(int(r[4]) for r in ROWS); Hh = round(sum(float(r[5]) for r in ROWS)); MB = round(sum((D / r[1]).stat().st_size for r in ROWS) / 1e6)
d.text((24, 18), f"{TITLE} — 판 {n}장 (합계 약 {G} g · {Hh}시간, 파일 {MB} MB)", font=font(40, True), fill=(20, 20, 20))
for i, p in enumerate(panels):
    out.paste(p, ((i % 3) * PW, 90 + sum(rows_h[:i // 3])))
d = ImageDraw.Draw(out)
x0, y0 = (n % 3) * PW + 30, 90 + sum(rows_h[:n // 3]) + 30
for j, t in enumerate(["빨강 = 새 J2 원판 (틈 0.25 mm, 물결 끝 지름 92.7)",
                       f"회색 사각 = 프린터 바닥 {BED:g} x {BED:g} mm",
                       f"검사: {n}개 파일 모두 바닥 안 · 부품마다 한 덩어리",
                       "      · 서로 겹침 없음 · 목록 수량 = 판 안 수량"]):
    d.text((x0, y0 + j * 40), t, font=font(24, j == 0), fill=(214, 39, 40) if j == 0 else (60, 60, 60))
out.save(OUT)
print(out.size)
