"""7축 업그레이드 한 장 요약 (cad/arm.scad AX7 = 1 렌더)."""
import subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image, ImageDraw
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "guide"))
from raster import font
CAD = HERE.parent / "cad"
T = Path(tempfile.mkdtemp())
def run(j):
    name, args = j
    subprocess.run(["openscad", "--backend=manifold", "-D", "AX7=1", *args, "-o", str(T / f"{name}.png"), "--projection=p",
                    "--colorscheme=Tomorrow", str(CAD / "arm.scad")], check=True, capture_output=True, cwd=CAD)
A = ["-D", 'PART="assembly"', "-D", "CASE=1", "-D", "STAGE=4"]
FIX = "--camera=230,-60,330,64,0,300,3100"
jobs = [("zero", [*A, "-D", "Q=[0,0,0,0,0]", "--imgsize=900,1500", "--camera=0,0,0,78,0,215,0", "--viewall", "--autocenter"]),
        *[(f"r{i}", [*A, "-D", "Q=[0,50,65,0,30]", "-D", f"QR={q}", "--imgsize=820,900", FIX]) for i, q in enumerate([-70, 0, 70])],
        ("p1", ["-D", 'PART="upper_rear"', "--imgsize=700,520", "--camera=0,0,0,55,0,30,0", "--viewall", "--autocenter"]),
        ("p2", ["-D", 'PART="upper_front"', "--imgsize=900,520", "--camera=0,0,0,55,0,60,0", "--viewall", "--autocenter"])]
with ThreadPoolExecutor(6) as ex: list(ex.map(run, jobs))
W, H = 3200, 2200
o = Image.new("RGB", (W, H), (250, 250, 248)); d = ImageDraw.Draw(o)
d.text((30, 20), "ARM-750 7축 업그레이드 — 상완에 비틀기 관절(J3) 추가", font=font(48, True), fill=(20, 20, 20))
d.text((30, 88), "상완 한 덩어리를 '상완 뒤 + J3 감속기·모터 + 상완 앞' 으로 바꾼다. 베이스·터렛·J2·전완·손목·그리퍼·보관 상자는 그대로. 도달 거리 750 mm 그대로.",
       font=font(26), fill=(80, 80, 80))
o.paste(Image.open(T / "zero.png").convert("RGB").resize((780, 1300), Image.LANCZOS), (10, 150))
d.text((40, 1460), "곧게 선 자세", font=font(28, True), fill=(30, 30, 30))
for i, q in enumerate([-70, 0, 70]):
    o.paste(Image.open(T / f"r{i}.png").convert("RGB"), (800 + i * 800, 150))
    d.text((1100 + i * 800, 1060), f"J3 = {q:+d}°" if q else "J3 = 0°", font=font(30, True), fill=(214, 39, 40))
d.text((830, 1110), "어깨(J2)·팔꿈치 각도는 같고 J3 만 돌린 모습 (같은 배율): 팔꿈치 아래가 옆으로 돈다 — 손은 그대로 두고 팔꿈치를 비킬 수 있다",
       font=font(26), fill=(60, 60, 60))
o.paste(Image.open(T / "p1.png").convert("RGB"), (820, 1180)); o.paste(Image.open(T / "p2.png").convert("RGB"), (1500, 1180))
d.text((840, 1710), "새 부품 ① 상완 뒤 (168 g)", font=font(26, True), fill=(30, 30, 30))
d.text((1560, 1710), "새 부품 ② 상완 앞 (187 g) — 출력 방향", font=font(26, True), fill=(30, 30, 30))
x = 2440
rows = [("#관절 (7축 이름)", ""), ("J1 베이스 회전", "그대로"), ("J2 어깨", "그대로"), ("J3 상완 비틀기", "새 축: NEMA17-60 + 1:60, ±170°"),
        ("J4 팔꿈치", "기존 J3 모듈"), ("J5 전완 비틀기", "기존 J4"), ("J6 손목 꺾기", "기존 J5"), ("J7 손목 회전", "기존 J6"),
        ("#더 뽑을 것 (Prusa XL 판 2장)", ""), ("새 상완 2개 + 상완 앞 덮개", "425 g"), ("J3급 감속기 한 벌", "롤러 40개 포함"), ("모형 모터 NEMA17-60 + 브레이크", "한 벌"),
        ("볼트·너트", "36개"), ("합계", "약 740 g · 62시간"),
        ("#검사 (모두 OK)", ""), ("자세 11가지 간섭", "0"), ("J3 를 -180~180° 돌림 (자세 5가지)", "걸림 없음"), ("볼트 구멍·접촉면 7곳", "OK"),
        ("관절 토크 7개 (안전계수 1.5)", "여유 1.2배 이상"), ("보관 상자 (같은 접은 자세)", "들어감, 틈 3.8 mm")]
y = 1190
for a, b in rows:
    if a.startswith("#"):
        y += 14; d.text((x, y), a[1:], font=font(30, True), fill=(214, 39, 40) if "검사" in a else (20, 20, 20)); y += 46
    else:
        d.text((x, y), a, font=font(24, True), fill=(40, 40, 40)); d.text((x + 430, y), b, font=font(24), fill=(70, 70, 70)); y += 34
o = o.crop((0, 0, W, min(H, max(y + 40, 1780))))
o.save(HERE / "7축_업그레이드.png"); print(o.size)
