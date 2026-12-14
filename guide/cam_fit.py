import math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "cad"))
from build import read_stl
from raster import render, font, arrow, label, arc_arrow
L = lambda n: read_stl(HERE / f"{n}.stl")
body, ring, cam = L("j2_discbody"), L("j2_ring"), L("j2_cam")
sh, sd, sr, sc = L("sec_housing"), L("sec_disc"), L("sec_ring"), L("sec_cam")
CB, CR, CC, CH = "#e8a33d", "#b07aa1", "#4e79a7", "#9aa5b1"
RED, GRN = (214, 39, 40), (46, 120, 60)
def up(t, dz): t = t.copy(); t[..., 2] += dz; return t
def lead(d, a, b, txt, f, fill=(30, 30, 30)):
    d.line([tuple(a), tuple(b)], fill=(90, 90, 90), width=2); d.ellipse([a[0] - 5, a[1] - 5, a[0] + 5, a[1] + 5], fill=(60, 60, 60))
    label(d, (b[0] + 6, b[1] - 16), txt, f, fill)
PW, PH = 760, 700
f = font(23, True)
panels = []
# 1 원판 A = 몸체 + 가운데 고리
img, scr = render([(body, CB), (ring, CR)], (PW, PH), az=180, el=0, margin=110, max_edge=4); d = ImageDraw.Draw(img)
lead(d, scr([0.6 + 20, 0, 11.5]), (440, 40), "가운데 고리 — 원판과 따로 돈다", f, (120, 60, 120))
lead(d, scr([0.6, 11.55, 11.5]), (20, 40), "고리 구멍의 평평한 면 (D자)", f, (40, 90, 160))
lead(d, scr([0.6 + 40, -10, 11.5]), (420, 640), "원판 몸체 (물결 테두리)", f)
label(d, (20, PH - 120), "출력 직후 고리가 몸체에 붙어 있을 수 있다\n→ 고리를 손으로 몇 바퀴 돌려 풀어 둔다", font(22, True), RED)
panels.append(("1. 원판 A는 두 조각이 한 번에 출력됨 (위에서)", img))
# 2 넣는 방향
img, scr = render([(body, CB), (ring, CR), (up(cam, 34), CC)], (PW, PH), az=150, el=58, margin=80, max_edge=5); d = ImageDraw.Draw(img)
arrow(d, scr([-30, 0, 48]), scr([-30, 0, 22]), width=5, head=16)
lead(d, scr([0, -8, 35.5]), (20, 470), "슬리브 (가는 쪽) 가 아래", f)
lead(d, scr([0, 14.2, 46]), (430, 60), "칼라 — 원판 위에 얹힐 때까지 넣음", f)
lead(d, scr([0.6, 11.45, 41]), (470, 200), "캠 로브 평평한 면", f, (40, 90, 160))
lead(d, scr([0.6, 11.55, 11.5]), (470, 560), "고리 평평한 면 — 둘을 맞춘다", f, (40, 90, 160))
panels.append(("2. 출력된 방향 그대로 위에서 고리에 꽂는다", img))
# 3 진짜 단면 (y=0 에서 자른 2D, cycloid_j2.scad projection(cut=true))
import re
from PIL import ImageChops
def svg_polys(name):
    txt = (HERE / f"sec2d_{name}.svg").read_text()
    polys = []
    for sub in re.findall(r"M([^z]*)z", txt):
        pts = [tuple(map(float, q.split(","))) for q in re.findall(r"-?[\d.]+,-?[\d.]+", sub)]
        polys.append([(x, -y) for x, y in pts])      # svg y = -z
    return polys
S = 7.4; X0, Z0 = -50, 33        # 화면 왼쪽 위 = (x -50, z 33)
def to_px(x, z): return ((x - X0) * S + 10, (Z0 - z) * S + 150)
img = Image.new("RGB", (PW, PH), (250, 250, 248)); d = ImageDraw.Draw(img)
for name, col in (("housing", CH), ("body", CB), ("ring", CR), ("cam", CC)):
    mask = Image.new("1", img.size, 0)
    for poly in svg_polys(name):
        m = Image.new("1", img.size, 0); ImageDraw.Draw(m).polygon([to_px(*q) for q in poly], fill=1)
        mask = ImageChops.logical_xor(mask, m)
    img.paste(Image.new("RGB", img.size, tuple(int(col[i:i + 2], 16) for i in (1, 3, 5))), (0, 0), mask)
    for poly in svg_polys(name):
        d.line([to_px(*q) for q in poly] + [to_px(*poly[0])], fill=(60, 60, 60), width=1)
d = ImageDraw.Draw(img)
d.rectangle([0, 0, PW, 140], fill=(250, 250, 248)); d.rectangle([0, PH - 150, PW, PH], fill=(250, 250, 248))
fs = font(21, True)
lead(d, to_px(12.3, 8), (430, 30), "캠 ↔ 고리: 틈 0.1 mm\n살짝 밀면 들어가는 꼭 맞음", fs, GRN)
lead(d, to_px(-10.8, 1.5), (20, PH - 130), "캠 ↔ 하우징 바닥 구멍: 틈 5.5 mm\n원래 헐거움 (2회차 모터 축·출력 플랜지가 잡아 줌)", fs, RED)
lead(d, to_px(-32, 7.5), (20, 30), "원판 A 몸체 — 하우징 톱니와 맞물림", fs)
lead(d, to_px(-14.0, 12), (20, 95), "칼라 (고리 위에 얹힘)", fs)
lead(d, to_px(-11, 7.5), (380, PH - 70), "가운데 고리 (원판 안에서 돈다)", fs, (120, 60, 120))
lead(d, to_px(0, 22), (430, 105), "캠", fs)
lead(d, to_px(-46, 20), (20, PH - 60), "하우징 (톱니 벽)", fs)
panels.append(("3. 가운데를 자른 단면 — 어디가 꼭 맞고 어디가 헐거운지", img))
W = PW * 3; out = Image.new("RGB", (W, PH + 120 + 330), (250, 250, 248)); od = ImageDraw.Draw(out)
od.text((30, 22), "캠은 원판 A 가운데 고리에 끼운다 — 하우징 안에서 헐거운 것은 정상", font=font(42, True), fill=(20, 20, 20))
for i, (t, im) in enumerate(panels):
    x = i * PW; od.text((x + 24, 92), t, font=font(26, True), fill=(30, 30, 30)); out.paste(im, (x, 130))
    if i: od.line([(x, 92), (x, 130 + PH)], fill=(220, 220, 215), width=2)
y = PH + 150
od.text((30, y), "끼운 뒤 확인", font=font(30, True), fill=(30, 30, 30)); y += 52
rows = [(GRN, "정상", "캠을 돌리면 고리도 같이 돌고, 고리는 원판 몸체 안에서 돈다. 원판은 톱니를 따라 굴러간다"),
        (GRN, "정상", "하우징 안에서 캠이 옆으로 흔들린다 (바닥 구멍이 넉넉함) — 손으로 가운데 잡고 돌리면 됨"),
        (RED, "이상", "캠만 고리 안에서 헛돈다 → 평평한 면이 안 맞았거나 반대로 꽂음 (가는 쪽이 아래인지 확인)"),
        (RED, "이상", "캠이 고리에 안 들어간다 / 원판이 하우징에서 전혀 안 움직인다 → 사진 보내 주기")]
for c, a, b in rows:
    od.rounded_rectangle([30, y, 130, y + 44], 10, fill=c); ff = font(24, True)
    od.text((80 - od.textlength(a, font=ff) / 2, y + 7), a, font=ff, fill=(255, 255, 255))
    od.text((150, y + 6), b, font=font(25), fill=(30, 30, 30)); y += 60
out.save(HERE / "J2_캠_끼우기.png"); print(out.size)
