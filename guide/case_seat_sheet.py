"""상자 안 팔 고정 장치 한 장: 잠금 / 풀림 / 누름쇠 단면 (cad/case.scad)."""
import re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image, ImageDraw
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from raster import font
SCAD = HERE.parent / "cad" / "case.scad"
T = Path(tempfile.mkdtemp())
def run(args):
    subprocess.run(["openscad", "--backend=manifold", *args, str(SCAD)], check=True, capture_output=True)
jobs = [["-D", 'PART="seat_lock"', "-o", str(T / "lock.png"), "--imgsize", "1200,1000", "--camera", "0,0,0,48,0,340,0", "--viewall", "--autocenter", "--colorscheme=Tomorrow"],
        ["-D", 'PART="seat_free"', "-o", str(T / "free.png"), "--imgsize", "1200,1000", "--camera", "0,0,0,48,0,340,0", "--viewall", "--autocenter", "--colorscheme=Tomorrow"]]
SECS = [("case", (190, 194, 202)), ("arm", (240, 112, 32)), ("dog", (58, 123, 213)), ("nut", (110, 110, 110)), ("knob", (43, 43, 43))]
jobs += [["-D", 'PART="seat_sec_one"', "-D", f'SEC="{n}"', "-o", str(T / f"{n}.svg")] for n, _ in SECS]
with ThreadPoolExecutor(8) as ex:
    list(ex.map(run, jobs))
# 단면: SVG 경로 -> PIL 다각형 (mm -> px, y 뒤집기)
SC, X0, Z0, SW, SH = 14, 80, -2, 85 * 14 + 40, 50 * 14 + 40
sec = Image.new("RGB", (SW, SH), (250, 250, 248)); ds = ImageDraw.Draw(sec)
def px(x, y): return (20 + (x - X0) * SC, SH - 20 - (-y - Z0) * SC)   # OpenSCAD SVG 는 y 가 아래로
for n, col in SECS:
    svg = (T / f"{n}.svg").read_text()
    for d in re.findall(r' d="([^"]+)"', svg):
        for sub in re.split(r"(?=M)", d):
            nums = list(map(float, re.findall(r"-?[\d.]+(?:e-?\d+)?", sub)))
            pts = [px(nums[i], nums[i + 1]) for i in range(0, len(nums) - 1, 2)]
            if len(pts) > 2: ds.polygon(pts, fill=col)
# 다각형 겹침(구멍)은 even-odd 가 아니라서 나사 구멍 등은 뒤에 그린 부품이 덮는다 -> 순서: 상자, 팔, 누름쇠, 너트, 나사
f = font(30, True)
def lab(x, z, t, tx, tz):
    a, b = px(x, -z), px(tx, -tz)
    ds.line([a, b], fill=(214, 39, 40), width=3); ds.text((b[0] + 6, b[1] - 18), t, font=f, fill=(20, 20, 20))
lab(108, 16.6, "팔 베이스 플랜지 (r 100~116)", 84, 36)
lab(112, 22.6, "누름쇠가 위에서 누름", 96, 44)
lab(118.5, 16, "위치 링 (옆으로 못 밀림)", 104, 6)
lab(136, 31, "손잡이 나사 M8 (손으로 조임)", 138, 46)
lab(136, 9, "M8 너트 (기둥 안)", 147, 3)
lab(90, 7, "바닥 격자 (팔이 앉는 면)", 82, 2.5)
L = Image.open(T / "lock.png").convert("RGB").resize((840, 700), Image.LANCZOS)
F = Image.open(T / "free.png").convert("RGB").resize((840, 700), Image.LANCZOS)
sec.thumbnail((1100, 700))
W = 840 * 2 + sec.width + 60
out = Image.new("RGB", (W, 900), (250, 250, 248)); d = ImageDraw.Draw(out)
d.text((30, 20), "상자 안 팔 고정 — 베이스 둥근 플랜지를 위치 링 + 누름쇠 3개로 잡음", font=font(44, True), fill=(20, 20, 20))
d.text((30, 80), "팔 베이스 아래 둥근 플랜지(지름 232, 두께 6)를 이용: 링이 옆으로, 누름쇠가 위로 못 움직이게. 지붕 안쪽 멈춤 받침이 팔 꼭대기 3 mm 위.",
       font=font(24), fill=(70, 70, 70))
for k, (im, cap) in enumerate([(L, "잠금: 누름쇠(파랑)가 플랜지 위, 나사 조임"), (F, "풀림: 나사 풀고 누름쇠를 90° 돌려 비킴 -> 팔을 들어냄")]):
    out.paste(im, (20 + k * 850, 140)); d.text((40 + k * 850, 840), cap, font=font(26, True), fill=(30, 30, 30))
out.paste(sec, (20 + 2 * 850, 160)); d.text((40 + 2 * 850, 840), "단면 (누름쇠 하나를 세로로 자름)", font=font(26, True), fill=(30, 30, 30))
out.save(HERE / "보관상자_팔고정.png"); print(out.size)
