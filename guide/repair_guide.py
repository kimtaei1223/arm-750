import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "cad"))
from build import read_stl
from raster import render, font, arrow, label, rgb
L = lambda n: read_stl(HERE / f"rp_{n}.stl")
def up(t, dz): t = t.copy(); t[..., 2] += dz; return t
CH, CB, CI, CC, CF = "#9aa5b1", "#e8a33d", "#d62728", "#4e79a7", "#8a96a3"
RED, GRN = (214, 39, 40), (46, 120, 60)
def lead(d, a, b, txt, f=None, fill=(30, 30, 30)):
    f = f or font(22, True)
    d.line([tuple(a), tuple(b)], fill=(90, 90, 90), width=2); d.ellipse([a[0] - 5, a[1] - 5, a[0] + 5, a[1] + 5], fill=(60, 60, 60))
    label(d, (b[0] + 6, b[1] - 16), txt, f, fill)
PW, PH = 700, 560
P = []
# A1 가지고 있는 고리: V띠(빨강)를 갈아내면 새 고리와 같은 모양
ring = L("j2_ring"); c = ring.mean(1); r = np.hypot(c[:, 0] - 0.6, c[:, 1])
col = np.where((r > 15.25)[:, None], rgb("#d62728")[None], rgb("#b07aa1")[None])
img, scr = render([(ring, col)], (PW, PH), az=-30, el=68, margin=90, max_edge=None); d = ImageDraw.Draw(img)
lead(d, scr([16.4 + 0.6, 0, 7.5]), (330, 40), "V자 띠 (빨강) — 줄·사포로 갈아낸다", fill=RED)
lead(d, scr([0.6, -12.5, 11.5]), (20, 470), "D자 구멍은 그대로 둔다", fill=(40, 90, 160))
label(d, (300, PH - 50), "목표: 바깥 지름 30.4 mm (원판 구멍 31.1 mm)", font(22, True))
P.append(("A1. 지금 가진 J2 고리 — V띠만 갈아내면 바로 사용", img))
# A2 분해: 하우징 -> 원판 A -> 고리 -> 캠
img, scr = render([(L("j2_h"), CH), (up(L("j2_db"), 30), CB), (up(L("j2_ins"), 60), CI), (up(L("j2_cam"), 95), CC)],
                  (PW, PH), az=-30, el=62, margin=50, max_edge=6); d = ImageDraw.Draw(img)
for z0, z1 in ((118, 98), (88, 68), (58, 40)): arrow(d, scr([-75, 0, z0]), scr([-75, 0, z1]), width=5, head=15)
lead(d, scr([16, 0, 64]), (470, 210), "고리 (갈아낸 것 / 새것)", fill=RED)
lead(d, scr([14, 0, 110]), (470, 70), "캠 (가는 쪽 아래)")
lead(d, scr([47, 0, 35]), (470, 330), "원판 A 몸체")
lead(d, scr([60, 0, 20]), (470, 460), "하우징")
P.append(("A2. 하우징 -> 원판 A -> 고리 -> 캠 순서로 위에서", img))
# A3 단면
img, scr = render([(L("j2_h_h"), CH), (L("j2_db_h"), CB), (L("j2_ins_h"), CI), (L("j2_cam_h"), CC)], (PW, PH), az=180, el=70,
                  margin=40, max_edge=4, light=[0.3, 0.8, 0.5], extra_pts=[[-40, 0, 0], [40, 0, 30]]); d = ImageDraw.Draw(img)
lead(d, scr([-14.6, 0, 3.0]), (20, 470), "아래: 하우징 바닥이 받친다", fill=GRN)
lead(d, scr([-13.8, 0, 11.5]), (20, 60), "위: 캠 칼라가 누른다", fill=GRN)
lead(d, scr([14.5, 0, 7.5]), (430, 140), "고리 — 원판 구멍 안에서 돈다", fill=RED)
P.append(("A3. 끼운 단면 — 위아래가 막혀 빠지지 않음", img))
# B1 캠 저널에 새 조각 접착
cam3, ins3 = L("j3_cam"), L("j3_ins")
img, scr = render([(cam3, CC), (up(ins3, 22), CI)], (PW, PH), az=-30, el=60, margin=90, max_edge=3); d = ImageDraw.Draw(img)
arrow(d, scr([-12, 0, 42]), scr([-12, 0, 25]), width=5, head=15)
lead(d, scr([5.8, 0, 42]), (430, 60), "새 가운데 조각 (2회차)", fill=RED)
lead(d, scr([3.5, -2, 21]), (430, 250), "캠 맨 위 기둥 (저널)\n→ 순간접착제 한두 방울", fill=RED)
lead(d, scr([6, 0, 16.5]), (430, 430), "로브 2 윗면에 닿을 때까지")
label(d, (20, 30), "평평한 면(D자)끼리 맞춰 끼운다", font(22, True), (40, 90, 160))
P.append(("B1. J1·J3·J4·J5: 새 조각을 캠 저널에 끼우고 접착", img))
# B2 단면: 플랜지 + 조각 + 캠
img, scr = render([(L("j3_fb_h"), CF), (L("j3_ins_h"), CI), (L("j3_cam_h"), CC)], (PW, PH), az=180, el=72, margin=40,
                  max_edge=3, light=[0.3, 0.8, 0.5], extra_pts=[[-26, 0, 12], [26, 0, 35]]); d = ImageDraw.Draw(img)
lead(d, scr([-5.8, 0, 20]), (20, 120), "조각 — 플랜지 구멍 안에서 돈다", fill=RED)
lead(d, scr([-4, 0, 16.6]), (20, 470), "로브 2 윗면에 얹힘", fill=GRN)
lead(d, scr([5, 0, 30]), (420, 60), "플랜지 구멍은 위로 뚫려 있음\n→ 그래서 접착이 필요", fill=(30, 30, 30))
P.append(("B2. 끼운 단면 (J3 예) — 캠과 한 몸으로 돈다", img))
# B3 글
img = Image.new("RGB", (PW, PH), (250, 250, 248)); d = ImageDraw.Draw(img); y = 30
for t, c, f in [("지금 할 것 (J2 시험)", (30, 30, 30), font(28, True)),
                ("1. 따로 나온 J2 고리의 V띠를 갈아낸다", (40, 40, 40), font(23)),
                ("   (지름 33 → 30.4 mm, 원판 구멍에 쑥 들어가면 됨)", (90, 90, 90), font(21)),
                ("2. A2 순서대로 넣고 J2 시험 진행", (40, 40, 40), font(23)),
                ("   갈다 망가져도 괜찮음 — 2회차에 새 고리가 옴", (90, 90, 90), font(21)),
                ("", None, font(10)),
                ("2회차 받은 뒤", (30, 30, 30), font(28, True)),
                ("3. 새 가운데 조각 4개를 각 캠 저널에 접착", (40, 40, 40), font(23)),
                ("   J1 1개 (Ø18.8), J3 1개, J4·J5 2개 (Ø11.6)", (90, 90, 90), font(21)),
                ("4. 접착이 굳은 뒤 캠을 감속기에 넣는다", (40, 40, 40), font(23)),
                ("", None, font(10)),
                ("따로 나온 플랜지 조각 4개는 쓰지 않는다", RED, font(23, True))]:
    if c: d.text((30, y), t, font=f, fill=c)
    y += 46 if c else 18
P.append(("B3. 순서", img))
out = Image.new("RGB", (PW * 3, 100 + 2 * (PH + 56)), (250, 250, 248)); od = ImageDraw.Draw(out)
od.text((30, 22), "분리돼 나온 가운데 조각 해결 — 띠 없는 고리로 바꿔 끼운다", font=font(40, True), fill=(20, 20, 20))
for i, (t, im) in enumerate(P):
    x, y = (i % 3) * PW, 90 + (i // 3) * (PH + 56)
    od.text((x + 20, y), t, font=font(24, True), fill=(30, 30, 30)); out.paste(im, (x, y + 44))
    if i % 3: od.line([(x, y), (x, y + PH + 44)], fill=(220, 220, 215), width=2)
out.save(HERE / "가운데조각_해결.png"); print(out.size)
