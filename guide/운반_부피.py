"""아이메이커 8장 출력물 운반 부피 한 장: 판 8장 위에서 본 그림 + 상자 크기 비교."""
import csv, struct, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from cad.build import read_stl
from raster import font

D = HERE.parent / "plates" / "imaker_prusaxl" / "PrusaXL_8plates"
ROWS = {r[1]: r for r in csv.reader(open(HERE.parent / "plates" / "imaker_prusaxl" / "plates.csv", encoding="utf-8-sig")) if r and r[1].endswith(".stl")}
TMP = Path(tempfile.mkdtemp())


def wstl(path, t):
    with open(path, "wb") as fh:
        fh.write(b"\0" * 80 + struct.pack("<I", len(t)))
        for f3 in t.astype("<f4"): fh.write(b"\0" * 12 + f3.tobytes() + b"\0\0")


def comps(tri):
    _, inv = np.unique(tri.reshape(-1, 3), axis=0, return_inverse=True)
    inv = inv.ravel(); idx = inv.reshape(-1, 3); n = inv.max() + 1
    r = np.concatenate([idx[:, 0], idx[:, 0]]); c = np.concatenate([idx[:, 1], idx[:, 2]])
    _, lab = connected_components(coo_matrix((np.ones(len(r)), (r, c)), shape=(n, n)), directed=False)
    fl = lab[idx[:, 0]]
    return [tri[fl == u] for u in np.unique(fl)]


def scad_png(scad, w, h, cam):
    (TMP / "s.scad").write_text(scad)
    subprocess.run(["openscad", "-o", str(TMP / "o.png"), "--imgsize", f"{w * 2},{h * 2}", "--camera", cam,
                    "--projection", "o", "--colorscheme", "Tomorrow", "--viewall", "--autocenter", str(TMP / "s.scad")],
                   check=True, capture_output=True)
    return Image.open(TMP / "o.png").convert("RGB").resize((w, h), Image.LANCZOS)


# ---- 1) 판 8장 (위에서 본 그림) ----
TW, TH = 420, 380
thumbs, big = [], []
for i, f in enumerate(sorted(D.glob("*.stl")), 1):
    t = read_stl(f)
    for c in comps(t):
        p = c.reshape(-1, 3); d = p.max(0) - p.min(0)
        big.append((d.max(), d, c - p.min(0)))
    wstl(TMP / f"p{i}.stl", t)
    img = scad_png(f'color("#e4e1d8") translate([0,0,-1]) cube([360,360,1]);\ncolor("#5b84b1") import("p{i}.stl");\n',
                   TW, TH, "0,0,0,0,0,0,0")
    r = ROWS[f.name]
    pnl = Image.new("RGB", (TW, TH + 70), (250, 250, 248)); pnl.paste(img, (0, 70)); d = ImageDraw.Draw(pnl)
    d.text((14, 6), f"봉지 {i}", font=font(30, True), fill=(20, 20, 20))
    d.text((14, 42), f"부품 {r[6]}개 · {r[4]} g", font=font(20), fill=(90, 90, 90))
    thumbs.append(pnl)
big.sort(key=lambda x: -x[0])

# ---- 2) 상자 30x25x20 cm 안에 가장 큰 부품 3개 + 500 mL 생수병 ----
a, b, c3 = big[0][2], big[1][2], None
for _, dd, cc in big:      # 가장 두꺼운 부품 (117x96x76)
    if dd[2] > 70: c3 = cc; break
wstl(TMP / "a.stl", a); wstl(TMP / "b.stl", b); wstl(TMP / "c.stl", c3)
da, db = big[0][1], big[1][1]
def flat(name, d, x, y, z):   # 가장 긴 변을 x, 다음을 y 로 눕힘
    o = np.argsort(d)[::-1]
    rot = "" if d[0] >= d[1] else "translate([%f,0,0]) rotate([0,0,90])" % d[1]
    return f'translate([{x},{y},{z}]) {rot} import("{name}");'
scad = f'''
module edge(a, b) hull() {{ translate(a) cube(3, center=true); translate(b) cube(3, center=true); }}
module box() {{ color("#e2cfa8") translate([0,0,-3]) cube([300,250,3]);
  color("#8a6a3a") for (e = [[[0,0,0],[300,0,0]],[[0,250,0],[300,250,0]],[[0,0,0],[0,250,0]],[[300,0,0],[300,250,0]],
    [[0,0,200],[300,0,200]],[[0,250,200],[300,250,200]],[[0,0,200],[0,250,200]],[[300,0,200],[300,250,200]],
    [[0,0,0],[0,0,200]],[[300,0,0],[300,0,200]],[[0,250,0],[0,250,200]],[[300,250,0],[300,250,200]]]) edge(e[0], e[1]); }}
box();
color("#5b84b1") {flat("a.stl", da, 20, 10, 0)}
color("#4e9a6a") {flat("b.stl", db, 20, 125, 0)}
color("#d9822b") translate([170,20,{da[2] + 1}]) import("c.stl");
color("#7fb3d5", 0.8) translate([380,125,0]) cylinder(d=65, h=210, $fn=48);
color("#e8e8e8") translate([380,125,210]) cylinder(d=30, h=15, $fn=32);
'''
box = scad_png(scad, 1000, 600, "0,0,0,58,0,325,0")
bp = Image.new("RGB", (1000, 860), (250, 250, 248)); bp.paste(box, (0, 80)); d = ImageDraw.Draw(bp)
d.text((20, 10), "상자 30 x 25 x 20 cm (갈색 테두리) 하나면 충분", font=font(38, True), fill=(20, 20, 20))
for j, (t, col) in enumerate([(f"파랑·초록 = 가장 큰 덮개 2개 (약 24 x 11 cm, 21 x 12 cm, 두께 1.1 cm)", (60, 60, 60)),
                              ("주황 = 가장 두꺼운 부품 (12 x 10 x 8 cm)", (60, 60, 60)),
                              ("오른쪽 하늘색 = 500 mL 생수병 (크기 비교)", (60, 60, 60)),
                              ("나머지 770여 개는 지퍼백에 담아 이 위에 쌓으면 상자 절반 정도", (214, 39, 40))]):
    d.text((24, 690 + j * 40), t, font=font(24, j == 3), fill=col)

# ---- 합치기 ----
W = max(1000 + 4 * TW, 2700)
head = 150
out = Image.new("RGB", (1000 + 4 * TW + 40, head + max(860, 2 * (TH + 70)) + 120), (250, 250, 248)); d = ImageDraw.Draw(out)
d.text((30, 20), "가져올 출력물 — 판 8장 (아이메이커 Prusa XL)", font=font(46, True), fill=(20, 20, 20))
d.text((30, 85), "무게 약 2.1 kg   ·   부품 778개   ·   빈틈없이 쌓으면 약 7 L, 느슨하게 담으면 약 15 L   ·   가장 긴 부품 23.5 cm",
       font=font(28), fill=(60, 60, 60))
out.paste(bp, (20, head))
for i, p in enumerate(thumbs):
    out.paste(p, (1040 + (i % 4) * TW, head + (i // 4) * (TH + 70)))
y = head + max(860, 2 * (TH + 70)) + 10
d.text((1040, head + 2 * (TH + 70) + 10), "판 1장 = 지퍼백 1개, 봉지에 번호 쓰기 (회색 = 36 x 36 cm 출력판)", font=font(26, True), fill=(20, 20, 20))
d.text((30, y + 40), "챙길 것: 지퍼백 8장 + 네임펜 + 백팩이나 장바구니.  끼워 출력된 부품의 가는 연결 탭은 끊지 말고, 얇은 원판·덮개는 맨 위에.",
       font=font(26), fill=(214, 39, 40))
out.save(HERE / "운반_부피.png")
print(out.size)
