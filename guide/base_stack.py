import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "cad"))
from build import read_stl
from raster import render, font, arrow, badge, label
P = {n: read_stl(HERE / f"base_{n}.stl") for n in ("skirt", "deck", "j1fixed", "j1out", "turret")}
def up(t, dz): t = t.copy(); t[..., 2] += dz; return t
ORDER = [("skirt", 0, "#59a14f", "베이스 스커트", "2번 판"), ("deck", 45, "#4e79a7", "베이스 상판", "3번 판"),
         ("j1fixed", 95, "#7f8c99", "J1 하우징 (+ 덮개·외륜)", "4·5번 판"), ("j1out", 175, "#e8a33d", "J1 출력 플랜지", "4번 판"),
         ("turret", 245, "#f28e2b", "어깨 터렛", "4번 판")]
PW, PH = 1000, 1150
img, scr = render([(up(P[n], dz), c) for n, dz, c, _, _ in ORDER], (PW, PH), az=-35, el=62, margin=50, max_edge=8)
d = ImageDraw.Draw(img)
for k, (n, dz, c, nm, pl) in enumerate(ORDER):
    p = P[n].reshape(-1, 3); zc = (p[:, 2].min() + p[:, 2].max()) / 2 + dz
    x, y = scr([p[:, 0].max() * 0.75, -p[:, 1].max() * 0.75, zc])
    badge(d, x + 40, y, str(k + 1))
    label(d, (x + 72, y - 22), f"{nm}  ({pl})", font(28, True))
for k in range(len(ORDER) - 1):
    a = ORDER[k + 1]; b = ORDER[k]
    za = P[a[0]].reshape(-1, 3)[:, 2].min() + a[1] - 4; zb = P[b[0]].reshape(-1, 3)[:, 2].max() + b[1] + 4
    if za - zb > 12: arrow(d, scr([-120, -120, za]), scr([-120, -120, zb]), width=5, head=16)
img2, scr2 = render([(P[n], c) for n, _, c, _, _ in ORDER], (760, PH), az=-35, el=62, margin=80, max_edge=8)
out = Image.new("RGB", (PW + 760, PH + 260), (250, 250, 248)); od = ImageDraw.Draw(out)
od.text((30, 24), "베이스 가조립 (볼트 없이 올려 보기) — 1회차 부품", font=font(44, True), fill=(20, 20, 20))
out.paste(img, (0, 100)); out.paste(img2, (PW, 100))
od.text((40, 110), "아래에서부터 1 → 5 순서로 올린다", font=font(30, True), fill=(30, 30, 30))
od.text((PW + 30, 110), "다 올린 모습", font=font(30, True), fill=(30, 30, 30))
od.line([(PW, 100), (PW, 100 + PH)], fill=(220, 220, 215), width=2)
notes = ["· 각 층의 볼트 구멍 8개가 위아래로 맞는지 돌려 가며 맞춰 본다 (상판 ↔ 스커트, J1 하우징 ↔ 상판, 플랜지 ↔ 터렛)",
         "· 볼트·너트, J1 속 원판·롤러는 2회차에 온다 — 지금은 올려만 보고 조이지 않는다",
         "· J1 출력 플랜지는 가운데 베어링을 손으로 몇 바퀴 돌려 풀어 둔 뒤 올린다"]
for i, t in enumerate(notes):
    od.text((40, PH + 120 + i * 44), t, font=font(28), fill=(40, 40, 40))
out.save(HERE / "베이스_가조립.png"); print(out.size)
