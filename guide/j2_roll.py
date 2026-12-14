import math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "cad"))
from build import read_stl
from raster import render, font, arrow, arc_arrow, label
hous = read_stl(HERE / "j2_housing.stl"); disc = read_stl(HERE / "j2_discbody.stl")
def up(t, dz): t = t.copy(); t[..., 2] += dz; return t
CH, CD = "#7f8c99", "#e8a33d"; RED = (214, 39, 40)
PW, PH = 760, 700; P = []
img, scr = render([(hous, CH), (up(disc, 75), CD)], (PW, PH), az=-30, el=62, margin=70, max_edge=6); d = ImageDraw.Draw(img)
arrow(d, scr([-80, 0, 85]), scr([-80, 0, 35]))
label(d, (30, 75), "원판 A만 하우징에 넣는다\n(고리·캠 없이)", font(26, True))
P.append(("1. 원판 A를 하우징에 넣기", img))
img, scr = render([(hous, CH), (disc, CD)], (PW, PH), az=0, el=0, margin=70, max_edge=5); d = ImageDraw.Draw(img)
arrow(d, scr([-20, 0, 12]), scr([25, 0, 12]), width=8, head=24)
label(d, (30, 75), "손가락으로 원판을 한쪽(→)으로 밀어\n톱니에 붙인다", font(26, True), RED)
label(d, (30, PH - 90), "반대쪽은 살짝 틈이 생기는 것이 정상\n(약 0.6 mm)", font(22, True))
P.append(("2. 한쪽 톱니에 밀어 붙이기 (위에서 본 모습)", img))
img, scr = render([(hous, CH), (disc, CD)], (PW, PH), az=0, el=0, margin=70, max_edge=5); d = ImageDraw.Draw(img)
arc_arrow(d, [scr([52 * math.cos(t), 52 * math.sin(t), 12]) for t in np.radians(np.linspace(-60, 200, 50))], color=RED, width=7)
arrow(d, scr([0, 0, 12]), scr([28, 0, 12]), color=(30, 30, 30), width=5, head=16)
label(d, (30, 75), "붙인 채로 미는 방향을 천천히 돌려\n원판이 톱니를 따라 한 바퀴 굴러가게", font(26, True), RED)
label(d, (30, PH - 90), "원판은 스스로 조금씩 반대로 돈다 — 정상", font(22, True))
P.append(("3. 붙인 채 한 바퀴 굴리기", img))
W = PW * 3; out = Image.new("RGB", (W, PH + 120 + 260), (250, 250, 248)); od = ImageDraw.Draw(out)
od.text((30, 24), "J2 맞물림 간단 확인 (방법 2) — 원판 A와 하우징만 사용", font=font(44, True), fill=(20, 20, 20))
for i, (t, im) in enumerate(P):
    out.paste(im, (i * PW, 110)); od.text((i * PW + 30, 120), t, font=font(28, True), fill=(30, 30, 30))
    if i: od.line([(i * PW, 110), (i * PW, 110 + PH)], fill=(220, 220, 215), width=2)
y0 = PH + 130
for k, (c, a, b) in enumerate([((46, 140, 70), "정상", "톱니를 따라 걸림 없이 한 바퀴 굴러감  →  2회차 그대로 신청"),
                               ((214, 120, 0), "빡빡함", "특정 위치에서 걸리거나, 밀어도 톱니에 안 들어감  →  걸리는 위치 알려 주기"),
                               ((214, 39, 40), "헐거움", "밀어 붙여도 톱니가 쉽게 건너뜀  →  알려 주기")]):
    y = y0 + k * 70
    od.rounded_rectangle([30, y, 190, y + 54], 12, fill=c); f = font(30, True)
    od.text((110 - od.textlength(a, font=f) / 2, y + 8), a, font=f, fill=(255, 255, 255))
    od.text((215, y + 10), b, font=font(30), fill=(30, 30, 30))
out.save(HERE / "J2_간단확인.png"); print(out.size)
