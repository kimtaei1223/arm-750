"""빠른 교체 결합부 한 장: 끼운 모습 / 뺀 모습 / 부품 / 단면 (cad/toolchanger.scad)."""
import re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image, ImageDraw
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from raster import font
SCAD = HERE.parent / "cad" / "toolchanger.scad"
T = Path(tempfile.mkdtemp())
def run(a): subprocess.run(["openscad", "--backend=manifold", *a, str(SCAD)], check=True, capture_output=True, cwd=SCAD.parent)
V = [("scene_on", "0,0,0,62,0,35,0", "1. 끼운 모습 (손잡이 나사 조임)"), ("scene_off", "0,0,0,58,0,30,0", "2. 나사 풀고 +x 로 밀어 빼기"),
     ("parts_layout", "0,0,0,50,0,20,0", "3. 부품: J6 판 · 그리퍼 도구 판 · 빈 도구 판 2 · 나사")]
jobs = [["-D", f'PART="{p}"', "-o", str(T / f"{p}.png"), "--imgsize", "1100,900", "--camera", c, "--viewall", "--autocenter", "--colorscheme=Tomorrow"] for p, c, _ in V]
SECS = [("master", (90, 100, 112)), ("tool", (240, 112, 32)), ("knob", (40, 40, 40))]
jobs += [["-D", 'PART="sec_one"', "-D", f'SEC="{n}"', "-o", str(T / f"s_{n}.svg")] for n, _ in SECS]
with ThreadPoolExecutor(6) as ex: list(ex.map(run, jobs))
# 단면 (x = 0): SVG 좌표 (u, v) = rotate([0,-90,0]) 뒤 (x', y') -> x' = z, y' = y
SC = 13; U0, U1, V0, V1 = -4, 24, -34, 40
SW, SH = int((V1 - V0) * SC) + 40, int((U1 - U0) * SC) + 40
sec = Image.new("RGB", (SW, SH), (250, 250, 248)); ds = ImageDraw.Draw(sec)
def px(u, v): return (20 + (v - V0) * SC, SH - 20 - (u - U0) * SC)   # 가로 = y, 세로 = z
for n, col in SECS:
    svg = (T / f"s_{n}.svg").read_text()
    for d in re.findall(r' d="([^"]+)"', svg):
        for sub in re.split(r"(?=M)", d):
            nums = list(map(float, re.findall(r"-?[\d.]+(?:e-?\d+)?", sub)))
            pts = [px(-nums[i], -nums[i + 1]) for i in range(0, len(nums) - 1, 2)]
            if len(pts) > 2: ds.polygon(pts, fill=col)
f = font(26, True)
def lab(u, v, t, tu, tv):
    a, b = px(u, v), px(tu, tv)
    ds.line([a, b], fill=(214, 39, 40), width=3); ds.text((b[0] + 6, b[1] - 16), t, font=f, fill=(20, 20, 20))
lab(11, -15.5, "45° 비둘기꼬리", 6, -33)
lab(11.5, 22, "손잡이 나사: 45° 면을 밀어 조임", 2, 14)
lab(5, -8, "J6 판", -2.5, -12)
lab(18, -10, "도구 판 (그리퍼는 이 위)", 23, -30)
img = [Image.open(T / f"{p}.png").convert("RGB").resize((770, 630), Image.LANCZOS) for p, _, _ in V]
sec.thumbnail((900, 630))
W = 3 * 780 + sec.width + 60
out = Image.new("RGB", (W, 1000), (250, 250, 248)); d = ImageDraw.Draw(out)
d.text((30, 20), "빠른 교체 결합부 — 공구 없이 도구 바꾸기 (상자 판 8번에 같이 출력)", font=font(44, True), fill=(20, 20, 20))
d.text((30, 80), "카메라 퀵릴리즈식 45° 비둘기꼬리: 밀어 넣고 옆 손잡이 나사 하나 조임. J6 판은 J6 플랜지(ISO 9409-1-31.5-4)에 한 번만 볼트.",
       font=font(24), fill=(70, 70, 70))
for k, (im, (_, _, cap)) in enumerate(zip(img, V)):
    out.paste(im, (20 + k * 780, 130)); d.text((40 + k * 780, 770), cap, font=font(26, True), fill=(30, 30, 30))
out.paste(sec, (20 + 3 * 780, 130)); d.text((40 + 3 * 780, 770), "4. 단면 (가운데를 세로로 자름)", font=font(26, True), fill=(30, 30, 30))
lines = ["바꾸는 법: 손잡이 나사를 2~3바퀴 풀기 -> 도구 판을 +x 로 밀어 빼기 -> 다른 도구 판을 멈춤벽까지 밀어 넣기 -> 나사 조이기",
         "그리퍼 도구 판 윗면 = 기존 그리퍼 어댑터 윗면 (74 x 42, 본체 M3 x4 그대로). 빈 도구 판 2장은 지름 48, M3 x4 (PCD 31.5) — 다음 도구용",
         "그리퍼가 12.8 mm 바깥으로 감 (TCP 750 -> 약 763 mm). 팔 자세 4가지·보관 자세·상자 안 간섭 다시 검사: 모두 0. 가운데 구멍으로 서보 배선",
         "검사: 판끼리 겹침 0 · 빼는 길 막힘 0 · 조인 나사가 혀를 누름 · 그리퍼와 겹침 0 · J6 판 볼트 4개 구멍 맞음"]
for j, t in enumerate(lines):
    d.text((30, 830 + j * 38), t, font=font(23), fill=(50, 50, 50) if j < 3 else (214, 39, 40))
out.save(HERE / "빠른교체_결합부.png"); print(out.size)
