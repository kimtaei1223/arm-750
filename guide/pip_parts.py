"""끼워진 채 출력되는 부품 (1회차 4종): 가운데 조각을 빨강으로. 전체 / 반 단면 / 따로 떨어졌을 때."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "cad"))
from build import read_stl
from raster import render, font, label
def components(tri):
    v = np.round(tri.reshape(-1, 3), 3); _, inv = np.unique(v, axis=0, return_inverse=True); inv = inv.reshape(-1, 3)
    parent = np.arange(inv.max() + 1)
    def find(a):
        while parent[a] != a: parent[a] = parent[parent[a]]; a = parent[a]
        return a
    for a, b, c in inv:
        ra, rb, rc = find(a), find(b), find(c); parent[rb] = ra; parent[rc] = ra
    roots = np.array([find(a) for a in inv[:, 0]])
    return [tri[roots == r] for r in np.unique(roots)]
def split(t):
    cs = sorted(components(t), key=lambda c: -np.ptp(c.reshape(-1, 3)[:, 0]))
    return np.concatenate(cs[:-1]) if len(cs) > 2 else cs[0], cs[-1]
ROWS = [("j2", "J2 원판 A", "2번 판", "가운데 고리 Ø33", "캠 로브가 D자 구멍에 꽂힘", "#e8a33d"),
        ("j1", "J1 출력 플랜지", "4번 판", "가운데 조각 Ø21", "J1 캠 윗부분이 꽂힘", "#8a96a3"),
        ("j3", "J3 출력 플랜지", "5번 판", "가운데 조각 Ø13", "J3 캠 윗부분이 꽂힘", "#9c755f"),
        ("j45", "J4·J5 출력 플랜지 x2", "5번 판", "가운데 조각 Ø13", "J4·J5 캠 윗부분이 꽂힘", "#76b7b2")]
IN = "#d62728"
PW, PH = 560, 430
cols = ["출력된 그대로 (가운데 조각 = 빨강)", "반으로 자른 모습 — 홈에 걸려 빠지지 않음", "따로 떨어져 나왔다면 (= 이상)"]
out = Image.new("RGB", (330 + 3 * PW, 120 + len(ROWS) * (PH + 20) + 150), (250, 250, 248)); od = ImageDraw.Draw(out)
od.text((30, 22), "끼워진 채 출력되는 부품 — 가운데 조각이 몸체 안에 들어 있어야 정상", font=font(40, True), fill=(20, 20, 20))
for i, c in enumerate(cols):
    od.text((330 + i * PW + 20, 80), c, font=font(24, True), fill=(214, 39, 40) if i == 2 else (30, 30, 30))
for r, (key, nm, plate, inner, use, col) in enumerate(ROWS):
    y = 120 + r * (PH + 20)
    body, ring = split(read_stl(HERE / f"pip_{key}_full.stl"))
    hb, hr = split(read_stl(HERE / f"pip_{key}_half.stl"))
    od.rounded_rectangle([20, y + 10, 310, y + PH - 10], 14, fill=(255, 255, 255), outline=(220, 220, 215))
    od.text((36, y + 30), nm, font=font(30, True), fill=(20, 20, 20))
    od.text((36, y + 78), plate, font=font(24), fill=(90, 90, 90))
    od.text((36, y + 130), inner, font=font(26, True), fill=(214, 39, 40))
    od.text((36, y + 172), use, font=font(22), fill=(60, 60, 60))
    od.text((36, y + 230), "몸체 안에서 손으로\n돌려 풀어 두면\n가운데 조각만 돈다", font=font(22), fill=(60, 60, 60), spacing=6)
    a, _ = render([(body, col), (ring, IN)], (PW, PH), az=-30, el=50, margin=40, max_edge=6)
    b, _ = render([(hb, col), (hr, IN)], (PW, PH), az=180, el=55, margin=40, max_edge=6, light=[0.3, 0.8, 0.5])
    p = body.reshape(-1, 3); w = np.ptp(p[:, 0])
    moved = ring.copy(); moved[..., 0] += w * 0.5 + np.ptp(ring.reshape(-1, 3)[:, 0]) * 0.5 + 25
    c3, scr = render([(body, col), (moved, IN)], (PW, PH), az=-30, el=50, margin=40, max_edge=6)
    d = ImageDraw.Draw(c3)
    q = moved.reshape(-1, 3); cx, cy = scr([q[:, 0].mean(), q[:, 1].mean(), q[:, 2].max()])
    label(d, (PW - 310, PH - 50), "따로 나온 조각은 다시 못 끼움", font(20, True), (214, 39, 40))
    for k, im in enumerate((a, b, c3)):
        out.paste(im, (330 + k * PW, y))
yb = 120 + len(ROWS) * (PH + 20) + 10
for k, t in enumerate(["· 가운데 조각은 몸체 구멍의 V자 홈에 V자 띠가 걸린 채 함께 출력됨 → 출력 후 몇 바퀴 돌려 풀기만 한다",
                       "· 가운데가 비어 있고 조각이 따로 있다면: 출력 준비 때 부품이 나뉜 것 — 억지로 끼우지 말고 사진을 보내 주기",
                       "· 사진은 위에서 한 장, 가운데 구멍을 가까이서 한 장이면 충분"]):
    od.text((30, yb + k * 42), t, font=font(24), fill=(40, 40, 40))
out.save(HERE / "끼워진채_출력_부품.png"); print(out.size)
