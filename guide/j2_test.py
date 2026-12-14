import math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "cad"))
from build import read_stl
from raster import render, font, arrow, arc_arrow, badge, label
hous = read_stl(HERE / "j2_housing.stl"); disc = read_stl(HERE / "j2_disc.stl"); cam = read_stl(HERE / "j2_cam.stl")
CH, CD, CC = "#7f8c99", "#e8a33d", "#4e79a7"
RED = (214, 39, 40)
def up(t, dz): t = t.copy(); t[..., 2] += dz; return t
PW, PH = 760, 760
panels = []
# 1) 분해: 아래부터 하우징 -> 원판 A -> 캠 (옆에 가깝게 봐서 층이 갈라져 보이게)
img, scr = render([(hous, CH), (up(disc, 95), CD), (up(cam, 185), CC)], (PW, PH), az=-30, el=62, margin=60, max_edge=6)
d = ImageDraw.Draw(img)
for z0, z1 in ((180, 120), (92, 52)):
    arrow(d, scr([-80, 0, z0]), scr([-80, 0, z1]))
for txt, p in (("캠 (1번 판)", [20, 0, 200]), ("원판 A (2번 판)", [50, 0, 103]), ("하우징 (3번 판)", [66, 0, 23])):
    x, y = scr(p); d.text((x + 8, y - 18), txt, font=font(28, True), fill=(30, 30, 30))
panels.append(("1. 하우징 톱니를 위로, 원판 A -> 캠 순서로 넣기", img))
# 2) 조립된 모습 + 캠 돌리기 (위에서 비스듬히 — 하우징 안이 보이게)
img, scr = render([(hous, CH), (disc, CD), (cam, CC)], (PW, PH), az=-30, el=30, margin=60, max_edge=5)
d = ImageDraw.Draw(img)
th = np.radians(np.linspace(200, 470, 40)); r = 26
arc_arrow(d, [scr([r * math.cos(t), r * math.sin(t), 28]) for t in th])
label(d, (40, 72), "캠 가운데를 손가락으로 잡고\n하우징 중심에 맞춘 채 돌린다", font(28, True), fill=RED)
panels.append(("2. 캠을 돌린다 (원판 B·플랜지 없이 한쪽만)", img))
# 3) 바로 위에서: 원판에 점, 캠 10바퀴 -> 원판 반대로 약 60°
img, scr = render([(hous, CH), (disc, CD), (cam, CC)], (PW, PH), az=0, el=0, margin=60, max_edge=5)
d = ImageDraw.Draw(img)
rd = 40
p0 = scr([rd, 0, 12]); d.ellipse([p0[0] - 11, p0[1] - 11, p0[0] + 11, p0[1] + 11], fill=(20, 20, 20))
p1 = scr([rd * math.cos(math.radians(60)), rd * math.sin(math.radians(60)), 12]); d.ellipse([p1[0] - 11, p1[1] - 11, p1[0] + 11, p1[1] + 11], outline=(20, 20, 20), width=4)
arc_arrow(d, [scr([rd * math.cos(t), rd * math.sin(t), 12]) for t in np.radians(np.linspace(8, 52, 20))], color=(30, 30, 30))
arc_arrow(d, [scr([20 * math.cos(t), 20 * math.sin(t), 30]) for t in np.radians(np.linspace(100, -200, 40))], color=RED)
label(d, (p0[0] - 60, p0[1] + 22), "펜으로 점", font(26, True), fill=(20, 20, 20))
label(d, (p1[0] - 30, p1[1] - 62), "약 60°", font(28, True), fill=(20, 20, 20))
label(d, (30, PH - 92), "캠(빨강) 10바퀴  →  원판 점(검정)은 반대로 약 60°\n(1:60 — 캠 1바퀴에 원판 6°)", font(26, True))
panels.append(("3. 캠 10바퀴에 원판이 반대로 약 60° 돌면 정상", img))

W = PW * 3; out = Image.new("RGB", (W, PH + 120 + 260), (250, 250, 248)); d = ImageDraw.Draw(out)
d.text((30, 24), "J2 맞물림 시험 — 1회차 부품 3개만 사용", font=font(44, True), fill=(20, 20, 20))
for i, (t, im) in enumerate(panels):
    out.paste(im, (i * PW, 110)); d.text((i * PW + 30, 120), t, font=font(28, True), fill=(30, 30, 30))
    if i: d.line([(i * PW, 110), (i * PW, 110 + PH)], fill=(220, 220, 215), width=2)
y0 = PH + 130
rows = [((46, 140, 70), "정상", "한 바퀴 내내 일정하게 굴러감, 약간 유격 있음  →  2회차 그대로 신청"),
        ((214, 120, 0), "빡빡함", "어느 각도에서 걸리거나 힘이 확 들어감  →  걸리는 위치 알려 주기 (공차 수정)"),
        ((214, 39, 40), "헐거움", "덜컥거림, 톱니가 건너뜀, 원판이 안 돌고 헛돎  →  알려 주기 (공차 수정)")]
for k, (c, a, b) in enumerate(rows):
    y = y0 + k * 70
    d.rounded_rectangle([30, y, 190, y + 54], 12, fill=c); f = font(30, True)
    d.text((110 - d.textlength(a, font=f) / 2, y + 8), a, font=f, fill=(255, 255, 255))
    d.text((215, y + 10), b, font=font(30), fill=(30, 30, 30))
out.save(HERE / "J2_시험.png"); print(out.size)
