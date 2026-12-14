"""7축 개념 그림: ARM-750 부품 모양을 재배치해 관절 배치만 보여 준다 (상세 설계 아님).
상완 = 전완과 같은 구성 (뒤 상자 + 비틀기 관절 + 앞 팔). 주황 = 새로 설계할 부분."""
import math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "cad")); sys.path.insert(0, str(HERE.parent / "guide"))
from build import read_stl
from raster import render, font
A = HERE.parent / "guide" / "manual" / "stl" / "arm"
L = lambda n: read_stl(A / f"{n}.stl").astype(float)
YR = -188.0            # 상완 비틀기 축의 y (팔꿈치 감속기 폭만큼 바깥)
def mirror_y(t): t = t.copy(); t[..., 1] *= -1; return t[:, ::-1]
def shift(t, v): return t + np.asarray(v, float)
def rot(t, axis, deg, origin):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    R = {"y": np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]), "z": np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])}[axis]
    return (t - origin) @ R.T + origin
def cyl_y(r, y0, y1, z, n=48):
    tri = []
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        p = lambda a, y: [r * math.cos(a), y, z + r * math.sin(a)]
        tri += [[p(a0, y0), p(a1, y0), p(a1, y1)], [p(a0, y0), p(a1, y1), p(a0, y1)],
                [[0, y0, z], p(a1, y0), p(a0, y0)], [[0, y1, z], p(a0, y1), p(a1, y1)]]
    return np.array(tri, float)
GRAY, DARK, MOTOR, NEW, RED_C = "#c9cdd3", "#5a6470", "#2b2b2b", "#f07020", "#8a96a3"
UP = [0, YR, -300]     # 전완 묶음을 상완 자리로 옮기는 이동
def build(q2, q3, q4):
    base = [(L("base_skirt"), GRAY), (L("base_deck"), GRAY), (L("red_j1_fixed"), DARK), (L("red_j1_out"), RED_C), (L("turret"), GRAY),
            (L("motor_j2"), MOTOR), (L("red_j2_fixed"), DARK)]
    d2 = [(L("red_j2_out"), RED_C), (cyl_y(53, -140, -96, 240), NEW),                       # J2 출력 연장 블록
          (shift(mirror_y(L("forearm_rear")), UP), NEW), (shift(mirror_y(L("motor_j4")), UP), MOTOR), (shift(L("red_j4_fixed"), UP), NEW)]
    d3 = [(shift(L("red_j4_out"), UP), RED_C), (shift(mirror_y(L("forearm_front")), UP), NEW), (L("red_j3_fixed"), DARK)]
    d4 = [(L(n), c) for n, c in [("red_j3_out", RED_C), ("forearm_rear", GRAY), ("motor_j4", MOTOR), ("red_j4_fixed", DARK), ("red_j4_out", RED_C),
                                 ("forearm_front", GRAY), ("cover_ff", GRAY), ("wrist", GRAY), ("cover_wr", GRAY), ("cap_j5", GRAY), ("motor_j5", MOTOR),
                                 ("red_j5_fixed", DARK), ("red_j5_out", RED_C), ("red_j6", DARK), ("qc", DARK), ("g_frame", GRAY), ("g_move", MOTOR)]]
    o4, o3, o2 = np.array([0, 0, 540.0]), np.array([0, YR, 0.0]), np.array([0, 0, 240.0])
    d4 = [(rot(t, "y", q4, o4), c) for t, c in d4]
    d3 = [(rot(t, "z", q3, o3), c) for t, c in d3 + d4]
    d2 = [(rot(t, "y", q2, o2), c) for t, c in d2 + d3]
    return base + d2
BG = (250, 250, 248)
def view(q, size, az, el, extra=None):
    im, _ = render(build(*q), size, az=az, el=el, margin=40, extra_pts=extra)
    return im
W, H = 2400, 1500
o = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(o)
d.text((30, 20), "7축 로봇팔 개념 — 상완에 '비틀기' 관절(J3)을 하나 더", font=font(46, True), fill=(20, 20, 20))
d.text((30, 84), "주황 = 새로 설계할 부분 (상완 뒤·J3 감속기·상완 앞). 나머지는 ARM-750 그대로. 모양은 지금 부품을 재배치한 개념 그림 — 상세 설계 전.",
       font=font(24), fill=(80, 80, 80))
o.paste(view((0, 0, 0), (640, 1250), -40, 78), (10, 150))
d.text((40, 1420), "곧게 선 자세 (도달 거리 750 mm 그대로)", font=font(26, True), fill=(30, 30, 30))
POSES = [(55, q3, 75) for q3 in (-45, 0, 45)]
SP = 760   # 세 자세를 옆(y)으로 나란히 놓고 한 번에 그린다 -> 같은 배율
allm = []
for i, q in enumerate(POSES):
    allm += [(shift(t, [0, -i * SP, 0]), c) for t, c in build(*q)]
im, scr = render(allm, (1720, 1180), az=115, el=62, margin=50)
o.paste(im, (660, 170))
d = ImageDraw.Draw(o)
for i, q in enumerate(POSES):
    x, _ = scr([0, -i * SP - 60, 0])
    d.text((660 + x - 70, 1420), f"J3 = {q[1]:+d}°" if q[1] else "J3 = 0°", font=font(28, True), fill=(214, 39, 40))
d.text((700, 1372), "어깨(J2)·팔꿈치(J4) 각도는 같고 J3 만 돌린 모습 (같은 배율): 팔꿈치 아래가 옆으로 돈다", font=font(24), fill=(60, 60, 60))
o.save(HERE / "7축_개념.png"); print(o.size)
