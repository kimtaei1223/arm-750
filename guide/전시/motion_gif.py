"""README 용 움직이는 그림 (ARM-750_움직임.gif) — 자세 4개를 부드럽게 오간다. 글자 없음.

실행: python3 guide/전시/motion_gif.py   (cad/stl 중간 파일이 있어야 함 — README '다시 만들기')
"""
import math
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
CAD = HERE.parents[1] / "cad"
OUT = HERE / "ARM-750_움직임.gif"
T = Path(tempfile.mkdtemp())

KEYS = [[0, 0, 90, 0, 90],          # 상완 세우고 전완 수평, 손목 아래
        [-50, 20, 110, 60, 40],     # 왼쪽 앞으로 숙임
        [-20, 30, 80, -90, 100],    # 앞으로 뻗음, 전완 비틀기
        [0, -30, 120, 0, 60]]       # 뒤로 젖힘
STEPS = 16                           # 자세 사이 프레임 수
HOLD_MS, MOVE_MS = 700, 70
CAM = "--camera=90,-40,320,62,0,330,2500"
SIZE, OUT_W = 760, 560


def ease(t):
    return 0.5 - 0.5 * math.cos(math.pi * t)


def frames():
    out = []
    for k in range(len(KEYS)):
        a, b = KEYS[k], KEYS[(k + 1) % len(KEYS)]
        for s in range(STEPS):
            e = ease(s / STEPS)
            out.append(([round(x + (y - x) * e, 2) for x, y in zip(a, b)], HOLD_MS if s == 0 else MOVE_MS))
    return out


def render(job):
    i, q = job
    png = T / f"f{i:03d}.png"
    subprocess.run(["openscad", "--backend=manifold", "-D", 'PART="assembly"', "-D", "CASE=1", "-D", "STAGE=4",
                    "-D", f"Q=[{','.join(map(str, q))}]", f"--imgsize={SIZE},{SIZE}", "--projection=p",
                    "--colorscheme=Tomorrow", CAM, "-o", str(png), str(CAD / "arm.scad")],
                   check=True, capture_output=True, cwd=CAD)
    return png


def main():
    fr = frames()
    with ThreadPoolExecutor(8) as ex:
        pngs = list(ex.map(render, [(i, q) for i, (q, _) in enumerate(fr)]))
    imgs = [Image.open(p).convert("RGB").resize((OUT_W, OUT_W), Image.LANCZOS) for p in pngs]
    pal = imgs[0].quantize(colors=128, method=Image.MEDIANCUT)          # 팔레트 하나로 맞춰 깜빡임 방지
    q = [im.quantize(palette=pal, dither=Image.Dither.NONE) for im in imgs]
    q[0].save(OUT, save_all=True, append_images=q[1:], duration=[d for _, d in fr], loop=0, optimize=True, disposal=1)
    print(OUT, f"{OUT.stat().st_size / 1e6:.1f} MB", len(q), "프레임")
    sheet = Image.new("RGB", (OUT_W * 4, OUT_W), "white")               # 확인용 (저장소에 넣지 않음)
    for j in range(4):
        sheet.paste(imgs[j * len(imgs) // 4 + STEPS // 2], (j * OUT_W, 0))
    sheet.save(T / "sheet.png")
    print(T / "sheet.png")


if __name__ == "__main__":
    main()
