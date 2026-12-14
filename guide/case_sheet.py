"""보관 상자 한 장 요약: 닫힘 / 열림 / 8조각 / 통 안 + 사용법·구조·검사 (cad/case.scad 렌더)."""
import subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image, ImageDraw
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from raster import font
SCAD = HERE.parent / "cad" / "case.scad"
T = Path(tempfile.mkdtemp())
P = [("scene", "1000,1300", "0,0,0,65,0,330,0", "닫은 모습 — 위 손잡이로 들기"),
     ("scene_open", "1000,1300", "0,0,0,62,0,330,0", "뚜껑을 들어 올린 모습"),
     ("exploded", "1300,1300", "0,0,0,60,0,330,0", "8조각 (판 1장 = 조각 1개)"),
     ("tub_arm", "1200,1100", "0,0,0,40,0,150,0", "통 안: 바닥 격자 위 베이스, 누름쇠 3개")]
def r(p):
    subprocess.run(["openscad", "--backend=manifold", "-D", f'PART="{p[0]}"', "-o", str(T / f"{p[0]}.png"), "--imgsize", p[1],
                    "--camera", p[2], "--viewall", "--autocenter", "--projection=p", "--colorscheme=Tomorrow", str(SCAD)],
                   check=True, capture_output=True)
with ThreadPoolExecutor(4) as ex:
    list(ex.map(r, P))
H = 700
ims = []
for p in P:
    im = Image.open(T / f"{p[0]}.png").convert("RGB"); ims.append((im.resize((int(im.width * H / im.height), H), Image.LANCZOS), p[3]))
W = sum(i.width for i, _ in ims) + 40
out = Image.new("RGB", (W, 150 + H + 70 + 380), (250, 250, 248)); d = ImageDraw.Draw(out)
d.text((30, 20), "팔 보관·휴대 상자 — 접은 팔이 통째로, 전부 PLA 출력", font=font(48, True), fill=(20, 20, 20))
d.text((30, 88), "바깥 37 x 36 x 62 cm (잠금 귀 포함 42 x 41)  ·  상자 약 3.2 kg (+ 팔 약 4 kg = 들 때 약 7 kg)  ·  Prusa XL 판 8장, 약 274시간 (빠른 교체 결합부 포함)  ·  노즐 0.4",
       font=font(28), fill=(70, 70, 70))
x = 20
for im, cap in ims:
    out.paste(im, (x, 150)); d.text((x + 20, 150 + H + 10), cap, font=font(28, True), fill=(30, 30, 30)); x += im.width
y0 = 150 + H + 80
col = [("사용법", ["1. 팔을 접는다: J1 0°, J2 -10°, J3 140°, J4 0°, J5 90°",
                   "2. 통 바닥 격자 위, 둥근 링 안에 베이스를 놓는다",
                   "3. 누름쇠 3개를 플랜지 위로 돌려 손잡이 나사로 조인다",
                   "4. 뚜껑을 씌우고 (통 윗단 혀에 맞춰짐) 네 면 잠금 나사 8개(한 면에 2개)를 조인다",
                   "5. 위 손잡이로 든다 (손잡이는 상자+팔 무게중심 위)"]),
       ("구조", ["통(높이 28 cm) + 뚜껑(34 cm), 각각 모서리 조각 4개",
                 "벽 1.2 mm + 안쪽 45° 마름모 갈비, 바닥·지붕 1.6 mm + 격자",
                 "조각 사이: 날개를 맞대 출력 M5 볼트 64개 (벽 이음매 6 cm 간격)",
                 "잠금·누름쇠: 출력 M8 손잡이 나사 11개 (잠금 8 + 누름쇠 3) + 너트",
                 "모두 받침(서포트) 없이 출력, 뚜껑 조각은 지붕을 바닥에"]),
       ("검사 (모두 OK)", ["상자 vs 접은 팔 겹침 0, 가장 가까운 틈 3.8 mm",
                       "벽까지 여유 12 mm, 지붕까지 15.6 mm",
                       "접은 자세에서 팔끼리 겹침 0 (18개 링크)",
                       "볼트 70개 구멍 맞음 · 손잡이 나사 끝이 너트 안",
                       "강도: 흔들림 3배에서 가장 약한 손잡이 볼트도 6배 여유"])]
cw = (W - 60) // 3
for i, (h, lines) in enumerate(col):
    cx = 30 + i * cw
    d.text((cx, y0), h, font=font(32, True), fill=(214, 39, 40) if i == 2 else (20, 20, 20))
    for j, t in enumerate(lines):
        d.text((cx, y0 + 52 + j * 40), t, font=font(24), fill=(50, 50, 50))
out.save(HERE / "보관상자.png"); print(out.size)
