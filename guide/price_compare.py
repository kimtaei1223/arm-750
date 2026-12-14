"""ARM-750 제작비 vs 비슷한 상용 6축 로봇팔 가격 (만원, 로그 눈금). 달러 = 1,450원 가정, 2026-12-02 검색 가격."""
import math, sys
from pathlib import Path
from PIL import Image, ImageDraw
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from raster import font
FX = 1450 / 1e4   # 달러 -> 만원
ROWS = [  # 이름, 사양, 최소, 최대 (만원), 우리 것?
    ("Universal Robots UR5e", "도달 850 mm · 5 kg · 산업용", 30000 * FX, 45000 * FX, False),
    ("UFACTORY xArm 6", "도달 700 mm · 5 kg", 8399 * FX, 10071 * FX, False),
    ("Elephant myCobot Pro 630", "도달 630 mm · 2 kg", 6999 * FX, 7799 * FX, False),
    ("UFACTORY Lite 6", "도달 440 mm · 0.6 kg", 2999 * FX, 4409 * FX, False),
    ("Annin AR4 (DIY 키트+모터)", "도달 약 630 mm · 1~1.9 kg", 1888 * FX, 1888 * FX, False),
    ("ARM-750 전체 구동 (디바이스마트)", "도달 750 mm · 0.5 kg (설계)", 69.2, 84.4, True),
    ("ARM-750 전체 구동 (알리 가격)", "같은 설계, 부품만 알리", 43.5, 55.2, True),
    ("ARM-750 손 구동 모형 (지금)", "PLA 약 7.4 kg (팔 4.1 + 상자 3.3)", 15, 15, True),
]
W, H = 2200, 1080
L0, L1 = 900, W - 260           # 막대 영역
lo, hi = math.log10(10), math.log10(10000)
X = lambda v: L0 + (math.log10(v) - lo) / (hi - lo) * (L1 - L0)
img = Image.new("RGB", (W, H), (250, 250, 248)); d = ImageDraw.Draw(img)
d.text((30, 20), "ARM-750 제작비 vs 비슷한 상용 6축 로봇팔", font=font(48, True), fill=(20, 20, 20))
d.text((30, 85), "단위 만원 · 가로 눈금은 10배씩 (로그) · 달러 1,450원 가정 · 상용 가격은 2026-12-02 판매처 검색값(관세·배송 별도일 수 있음)",
       font=font(24), fill=(90, 90, 90))
top, rh = 170, 92
for v in (10, 30, 100, 300, 1000, 3000, 10000):
    x = X(v); d.line([(x, top - 20), (x, top + rh * len(ROWS))], fill=(220, 220, 215), width=2)
    d.text((x - 30, top + rh * len(ROWS) + 8), f"{v:,}", font=font(22), fill=(110, 110, 110))
for i, (n, spec, a, b, ours) in enumerate(ROWS):
    y = top + i * rh
    col = (240, 112, 32) if ours else (90, 110, 140)
    d.text((30, y + 6), n, font=font(28, True), fill=(20, 20, 20) if not ours else (200, 80, 10))
    d.text((30, y + 44), spec, font=font(21), fill=(110, 110, 110))
    d.rounded_rectangle([(L0, y + 14), (X(b), y + 60)], 6, fill=col + (0,) if False else tuple(int(c * 0.45 + 250 * 0.55) for c in col))
    d.rounded_rectangle([(L0, y + 14), (X(a), y + 60)], 6, fill=col)
    t = f"{a:,.0f}" if abs(a - b) < 1 else f"{a:,.0f} ~ {b:,.0f}"
    d.text((X(b) + 14, y + 20), t + " 만원", font=font(26, True), fill=(30, 30, 30))
yb = top + rh * len(ROWS) + 60
for k, t in enumerate(["ARM-750 은 우리가 직접 설계한 이름(작업 반경 750 mm)이라 파는 제품이 없다 -> 크기가 비슷한 상용 팔과 비교.",
                       "전체 구동 = 이미 산 J2 부품 19.3만 + 나머지 모터·드라이버·배선 (꼭 필요 + 권장). 출력비(센터 요금·필라멘트)는 따로.",
                       "같은 '도달 거리'여도 상용 팔은 금속 몸체·정밀 감속기·제어기·안전 기능 포함 — 정밀도·들 수 있는 무게가 크게 다르다."]):
    d.text((30, yb + k * 40), t, font=font(24), fill=(214, 39, 40) if k == 0 else (60, 60, 60))
img.save(HERE / "가격비교.png"); print(img.size)
