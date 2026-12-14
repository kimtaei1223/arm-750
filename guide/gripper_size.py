"""지금 그리퍼 손가락 크기: 실제 비율 그림 (위에서 본 벌림 / 옆에서 본 잡는 깊이) + 흔한 물건 비교."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from raster import font
S = 7            # 1 mm = 7 px
W, H = 2400, 1780
img = Image.new("RGB", (W, H), (250, 250, 248)); d = ImageDraw.Draw(img)
RED, DARK, GRN = (214, 39, 40), (30, 30, 30), (46, 120, 60)
d.text((30, 20), "지금 그리퍼 손가락 — 실제 비율로 그린 크기", font=font(46, True), fill=DARK)
d.text((30, 85), "가장 넓게 벌려도 50 mm, 손가락이 물체를 잡는 깊이(패드 높이)는 9.2 mm. 팔 길이 750 mm 에 비하면 작다 — 기분 탓이 아니다.",
       font=font(26), fill=(80, 80, 80))
# 왼쪽: 위에서 본 벌림 + 물체
def jaws(cx, cy, gap):
    for s in (-1, 1):
        x0 = cx + s * gap / 2 * S
        d.rectangle(sorted([x0, x0 + s * 10 * S]) and [min(x0, x0 + s * 10 * S), cy - 12.5 * S, max(x0, x0 + s * 10 * S), cy + 12.5 * S], fill=(43, 43, 43))
objs = [("500 mL 생수병", 65, False), ("음료 캔", 66, False), ("달걀 (짧은 쪽)", 43, True), ("탁구공", 40, True), ("볼펜", 10, True)]
T = 5             # 위에서 본 그림: 1 mm = 5 px
d.text((40, 160), "위에서 본 모습: 손가락 최대 벌림 50 mm 와 물체 지름 (1 mm = 5 px)", font=font(30, True), fill=DARK)
for i, (name, dia, ok) in enumerate(objs):
    cx, cy = 250 + i * 470, 440
    for sg in (-1, 1):
        x0 = cx + sg * 25 * T
        d.rectangle([min(x0, x0 + sg * 10 * T), cy - 12.5 * T, max(x0, x0 + sg * 10 * T), cy + 12.5 * T], fill=(43, 43, 43))
    d.ellipse([cx - dia / 2 * T, cy - dia / 2 * T, cx + dia / 2 * T, cy + dia / 2 * T], outline=GRN if ok else RED, width=5)
    d.text((cx - 150, cy + 200), f"{name}  Ø{dia}", font=font(27, True), fill=DARK)
    d.text((cx - 150, cy + 240), "잡을 수 있음" if ok else "안 들어감 (50 mm 초과)", font=font(25, True), fill=GRN if ok else RED)
# 오른쪽: 옆에서 본 잡는 깊이
rx = 120; ry = 860
d.text((rx, ry - 80), "옆에서 본 모습: 손가락이 잡는 깊이 (1 mm = 7 px)", font=font(30, True), fill=DARK)
base_y = ry + 40
d.rectangle([rx + 40, base_y, rx + 40 + 74 * S, base_y + 43.3 * S], fill=(240, 112, 32))     # 그리퍼 몸체 74 x 43
d.text((rx + 60, base_y + 20), "그리퍼 몸체 + 서보 (74 x 43 mm)", font=font(24, True), fill=(255, 255, 255))
pad_y = base_y + 43.3 * S + 8
for s, xx in ((0, rx + 40 + (37 - 25) * S), (1, rx + 40 + (37 + 15) * S)):
    d.rectangle([xx, pad_y, xx + 10 * S, pad_y + 12.6 * S], fill=(43, 43, 43))
d.line([(rx + 40 + 74 * S + 30, pad_y + 3.4 * S), (rx + 40 + 74 * S + 30, pad_y + 12.6 * S)], fill=RED, width=4)
d.text((rx + 40 + 74 * S + 45, pad_y + 2 * S), "잡는 깊이 9.2 mm", font=font(28, True), fill=RED)
# 병을 잡는다면
by = pad_y + 12.6 * S + 30
d.rectangle([rx + 40 + 37 * S - 32.5 * S, by, rx + 40 + 37 * S + 32.5 * S, min(by + 60 * S, H - 20)], outline=(120, 160, 200), width=4)
d.text((rx + 40 + 37 * S - 30 * S, by + 20), "생수병 윗부분 (Ø65)", font=font(24), fill=(90, 120, 160))
p = ["손가락 끝이 몸체 바로 아래 9 mm 만 내려와 있어서",
     "물체 끝을 살짝 꼬집는 정도만 된다 -> 미끄러지기 쉽다.",
     "서보(STS3215) 크기에 맞춰 피니언 16T · 랙 25 mm 로",
     "작게 잡은 탓 (반 바퀴에 손가락 하나가 25 mm)."]
for i, t in enumerate(p):
    d.text((rx + 1000, ry + 60 + i * 44), t, font=font(27), fill=(60, 60, 60))
img.save(HERE / "그리퍼_크기.png"); print(img.size)
