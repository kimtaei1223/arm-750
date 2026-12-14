"""J2 캠 정밀 그림: 출력된 방향 그대로 (바닥 = 프린터 베드). 높이대별 색, 여러 방향, 반 단면, 치수, 찌꺼기 구별."""
import math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "cad"))
from build import read_stl
from raster import render, font, label, rgb, subdivide
full = subdivide(read_stl(HERE / "cam_full.stl"), 1.5); half = subdivide(read_stl(HERE / "cam_half.stl"), 1.5)
BANDS = [(0, 3, "#9c755f", "① 아래 슬리브", "Ø16, 높이 3 — 바닥 테두리는 45° 비스듬"),
         (3, 11, "#e8a33d", "② 로브 1 (원판 A 자리)", "Ø24.9, 한쪽이 평평한 D자"),
         (11, 12, "#b07aa1", "③ 칼라 (가장 넓은 얇은 고리)", "Ø28.4, 두께 1 — 원판 A·B 사이"),
         (12, 20, "#59a14f", "④ 로브 2 (원판 B 자리)", "Ø24.9 D자, 로브 1과 반대쪽으로 치우침"),
         (20, 26.5, "#4e79a7", "⑤ 저널 (맨 위)", "Ø14, 한쪽 평평 — 출력 플랜지 베어링에 들어감")]
BORE = "#3a3a3a"; CUT = "#f3c4c4"
def colors(t, cut=False):
    c = t.mean(1); n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12
    z = c[:, 2] - 0.01 * np.sign(n[:, 2]) * (np.abs(n[:, 2]) > 0.5)
    out = np.zeros((len(t), 3))
    for z0, z1, col, *_ in BANDS:
        out[(z >= z0) & (z < z1 + 1e-6)] = rgb(col)
    r = np.hypot(c[:, 0], c[:, 1])
    out[(r < 4.6) & (c[:, 2] < 11.05) & (np.abs(n[:, 2]) < 0.5)] = rgb(BORE)     # 모터 축 구멍 벽
    out[(r < 4.3) & (np.abs(c[:, 2] - 11.0) < 0.05) & (n[:, 2] < -0.5)] = rgb(BORE)   # 구멍 천장
    if cut:
        out[(n[:, 1] > 0.99) & (np.abs(c[:, 1]) < 0.02)] = rgb(CUT)
    return out
cf, ch = colors(full), colors(half, True)
RED = (214, 39, 40)
def leader(d, a, b, text, f, fill=(30, 30, 30)):
    d.line([tuple(a), tuple(b)], fill=(90, 90, 90), width=2); d.ellipse([a[0] - 5, a[1] - 5, a[0] + 5, a[1] + 5], fill=(60, 60, 60))
    label(d, (b[0] + 6, b[1] - 16), text, f, fill)
def ring(d, p, rr=34, txt=None):
    for k in range(0, 360, 24):
        a0, a1 = math.radians(k), math.radians(k + 13)
        d.arc([p[0] - rr, p[1] - rr, p[0] + rr, p[1] + rr], k, k + 13, fill=RED, width=4)
    if txt: label(d, (p[0] + rr + 8, p[1] - 14), txt, font(22, True), RED)
PW, PH = 760, 640
panels = []
# A 위에서 비스듬히
img, scr = render([(full, cf)], (PW, PH), az=-40, el=55, margin=90); d = ImageDraw.Draw(img)
f = font(23, True)
leader(d, scr([0, -7, 26.5]), (560, 70), "⑤ 저널", f)
leader(d, scr([-12, -2, 16]), (40, 190), "④ 로브 2", f)
leader(d, scr([-14.2, 0, 11.5]), (40, 330), "③ 칼라", f)
leader(d, scr([10, -8, 7]), (560, 430), "② 로브 1", f)
leader(d, scr([0, -8, 1.5]), (470, 560), "① 슬리브", f)
leader(d, scr([0, 11.45, 16]), (500, 230), "D자 평면 (원래 모양)", f, (40, 90, 160))
panels.append(("A. 비스듬히 위에서 (출력된 그대로 세운 모습)", img))
# B 아래에서 비스듬히 — 모터 축 구멍
img, scr = render([(full, cf)], (PW, PH), az=-40, el=140, margin=90); d = ImageDraw.Draw(img)
leader(d, scr([0, 0, 0]), (300, 40), "⑥ 모터 축 D자 구멍 (8.2, 깊이 11, 막힘)", f)
leader(d, scr([-14.2, 0, 11]), (30, 520), "③ 칼라 아랫면 — 받침 없이 뜬 부분", f, RED)
ring(d, scr([-13.6, 0, 11]), 30)
leader(d, scr([8, 0, 0]), (480, 560), "바닥(베드에 닿았던 면)", f)
panels.append(("B. 아래에서 올려다봄", img))
# C 반 단면
img, scr = render([(half, ch)], (PW, PH), az=180, el=72, margin=90); d = ImageDraw.Draw(img)
leader(d, scr([0, 0, 11]), (290, 95), "구멍 천장 — 다리처럼 걸쳐 출력된 곳", f, RED)
ring(d, scr([0, 0, 10.6]), 34)
leader(d, scr([2, 0, 5]), (480, 420), "⑥ 모터 축 구멍 (깊이 11)", f)
leader(d, scr([13.6, 0, 11.3]), (20, 470), "칼라 아랫면", f, RED)
ring(d, scr([13.6, 0, 11]), 26)
leader(d, scr([9, 0, 23]), (330, 30), "자른 면 (분홍) = 속이 꽉 참", f)
panels.append(("C. 반으로 자른 모습 (속 구조)", img))
# D 옆에서 + 높이 치수
img, scr = render([(full, cf)], (PW, PH), az=0, el=90, margin=100); d = ImageDraw.Draw(img)
xr = scr([14.2, 0, 0])[0] + 30
for z, t in ((0, "0"), (3, "3"), (11, "11"), (12, "12"), (20, "20"), (26.5, "26.5 mm")):
    y = scr([0, 0, z])[1]; d.line([(scr([14.2, 0, z])[0] + 6, y), (xr + 20, y)], fill=(120, 120, 120), width=2)
    d.text((xr + 26, y - 14), t, font=font(22, True), fill=(40, 40, 40))
for z0, z1, col, nm, _ in BANDS:
    y = (scr([0, 0, z0])[1] + scr([0, 0, z1])[1]) / 2; d.text((30, y - 14), nm.split(" ")[0], font=font(26, True), fill=tuple(int(v) for v in rgb(col) * 0.8))
panels.append(("D. 옆에서 — 높이 (바닥 0)", img))
# E 바로 위
img, scr = render([(full, cf)], (PW, PH), az=0, el=0, margin=110); d = ImageDraw.Draw(img)
leader(d, scr([0, 6.2, 26.5]), (430, 60), "저널 D자 평면", f, (40, 90, 160))
leader(d, scr([-6, 11.45 - 0.0, 20]), (30, 60), "로브 2 D자 평면", f, (40, 90, 160))
leader(d, scr([0, -14.2, 12]), (420, 580), "③ 칼라 (Ø28.4)", f)
panels.append(("E. 바로 위에서", img))
# F 글: 찌꺼기 vs 원래 구조
img = Image.new("RGB", (PW, PH), (250, 250, 248)); d = ImageDraw.Draw(img)
y = 30
d.text((30, y), "원래 구조 — 떼면 안 됨", font=font(30, True), fill=(46, 120, 60)); y += 50
for t in ["· 칼라: 두께 1 mm 얇은 고리 (가장 넓은 테)", "· D자 평면 3곳 (로브 1·2, 저널) — 매끈한 평면",
          "· 층마다 동심원으로 계단진 모양", "· 아래 테두리의 비스듬한 면 (45°)"]:
    d.text((40, y), t, font=font(24), fill=(30, 30, 30)); y += 40
y += 20
d.text((30, y), "찌꺼기 — 떼어도 됨", font=font(30, True), fill=RED); y += 50
for t in ["· 머리카락처럼 가는 실, 거미줄 같은 막", "· 칼라 아랫면에 늘어진 실·얇은 처짐 (B·C 빨간 원)",
          "· 구멍 천장(입구에서 11 mm 안)에 처진 실 (C)", "· 바닥 둘레로 삐져나온 얇은 테 (첫 층 퍼짐)",
          "· 다른 부품 쪽으로 이어진 실"]:
    d.text((40, y), t, font=font(24), fill=(30, 30, 30)); y += 40
y += 16
d.text((30, y), "구별법: 원래 구조는 모두 둥글게 돌아가거나 평평하고\n두께 1 mm 이상. 찌꺼기는 0.5 mm 이하로 가늘고 제멋대로.", font=font(24, True), fill=(60, 60, 60), spacing=8)
panels.append(("F. 찌꺼기인지 구조인지", img))

out = Image.new("RGB", (PW * 3, 110 + 2 * (PH + 60) + 120), (250, 250, 248)); od = ImageDraw.Draw(out)
od.text((30, 22), "J2 캠 (1번 판) — 출력된 방향 그대로, 실제 크기 Ø28.4 x 높이 26.5 mm", font=font(42, True), fill=(20, 20, 20))
for i, (t, im) in enumerate(panels):
    x, y = (i % 3) * PW, 100 + (i // 3) * (PH + 60)
    od.text((x + 24, y), t, font=font(28, True), fill=(30, 30, 30)); out.paste(im, (x, y + 50))
    if i % 3: od.line([(x, y), (x, y + PH + 50)], fill=(220, 220, 215), width=2)
yb = 100 + 2 * (PH + 60) + 10
xs = 30
for z0, z1, col, nm, desc in BANDS:
    od.rounded_rectangle([xs, yb, xs + 26, yb + 26], 5, fill=col)
    od.text((xs + 34, yb - 4), nm, font=font(22, True), fill=(30, 30, 30)); od.text((xs + 34, yb + 26), desc, font=font(18), fill=(80, 80, 80))
    xs += 450
out.save(HERE / "J2_캠_정밀.png"); print(out.size)
