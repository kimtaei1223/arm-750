"""설명서 쪽: 나사 조이기 ① 종류·렌치·조이는 법 / ② 어디에 어떻게 (단면 그림·대각선 순서)."""
import math

import numpy as np
from PIL import Image, ImageDraw

from mlib import Page, PW, RED, DARK, font, read_stl, HERE
from raster import render, arrow, badge

CAD = HERE.parent.parent / "cad" / "stl"
GRAY, DGRAY, PART1, PART2, PART3 = (170, 176, 184), (70, 74, 80), (214, 219, 226), (240, 165, 110), (190, 200, 215)


def part_img(path, size, col, az=-30, el=60, flip=False):
    t = read_stl(path).astype(float)
    if flip:   # 머리가 위로 (출력 방향은 머리가 바닥)
        t[..., 2] *= -1; t = t[:, ::-1]
    img, _ = render([(t, col)], size, az=az, el=el, margin=24)
    return img


def bolt_side(d, x, y, L, dia, head=True, sc=6, label=None):
    """옆에서 본 볼트 (머리 위, 아래로 길이 L mm). 화면 좌표 (x, y) = 머리 윗면 가운데"""
    hw, hh = dia * 0.85 * sc, dia * 0.6 * sc
    if head:
        d.rectangle([x - hw, y, x + hw, y + hh], fill=GRAY, outline=DGRAY, width=2)
        d.rectangle([x - hw * 0.45, y, x + hw * 0.45, y + hh * 0.55], fill=DGRAY)   # 육각 홈
    s0 = y + hh
    d.rectangle([x - dia / 2 * sc, s0, x + dia / 2 * sc, s0 + L * sc], fill=GRAY, outline=DGRAY, width=2)
    for k in range(int(L * sc / 9)):
        yy = s0 + 6 + k * 9
        d.line([(x - dia / 2 * sc, yy), (x + dia / 2 * sc, yy + 5)], fill=DGRAY, width=2)
    return s0 + L * sc


def nut_side(d, x, y, dia, sc=6):
    w, h = dia * 0.85 * sc, dia * 0.8 * sc
    d.rectangle([x - w, y, x + w, y + h], fill=DGRAY, outline=(30, 30, 30), width=2)
    return y + h


def block(d, x0, y0, x1, y1, col, name, f, hole=None, right=True):
    d.rectangle([x0, y0, x1, y1], fill=col, outline=(120, 120, 120), width=2)
    if hole:
        hx, hw = hole
        d.rectangle([hx - hw, y0, hx + hw, y1], fill=(250, 250, 248))
    tx = x1 + 16 if right else x0 - 16 - d.textlength(name, font=f)
    d.text((tx, (y0 + y1) / 2 - 14), name, font=f, fill=DARK)


def bolts1(no):
    p = Page("나사 조이기 ① 볼트 종류 · 렌치 · 조이는 법", "볼트·너트도 전부 PLA 출력품. 쇠 볼트처럼 세게 조이면 나사산이 뭉개진다 — '손가락으로 끝까지 + 렌치 1/4바퀴'", no)
    kinds = [(CAD / "fasteners/bolt_m5x15.stl", "#9aa4ae", "M5 볼트", "육각 렌치 4 mm", "감속기·링크 (M5x10~60)"),
             (CAD / "fasteners/bolt_m3x13.stl", "#9aa4ae", "M3 볼트", "육각 렌치 2.5 mm", "NEMA17 모터 장착·브레이크·그리퍼"),
             (CAD / "fasteners/nut_m5.stl", "#5a6470", "M5 · M3 너트", "홈에 밀어 넣기", "볼트 끝을 받는다"),
             (CAD / "nema17_40/bolt.stl", "#4a4a4a", "모형 모터 관통 볼트", "2 mm (NEMA17) / 3 mm (NEMA23)", "모터 앞·뒤 엔드벨을 묶음"),
             (CAD / "gripper/case_screw.stl", "#9aa4ae", "서보 케이스 나사 M2.5", "홈 없음 — 손가락", "서보 모형 케이스"),
             (CAD / "arm/clamp_screw.stl", "#4a4a4a", "손잡이 나사 M8", "손으로", "책상 클램프 (상자는 M8 x11)")]
    W6 = (PW - 80) // 6
    for i, (path, col, name, tool, use) in enumerate(kinds):
        x = 40 + i * W6
        img = part_img(path, (W6 - 20, 300), col, el=55, flip="nut" not in path.name)
        p.img.paste(img, (x, 150))
        p.d.text((x + 10, 460), name, font=font(27, True), fill=DARK)
        p.d.text((x + 10, 500), tool, font=font(24, True), fill=RED)
        p.d.text((x + 10, 536), use, font=font(21), fill=(90, 90, 90))
    # 길이 읽는 법
    d = p.d
    x0, y0 = 120, 640
    d.text((40, y0 - 40), "볼트 길이 = 머리 아랫면부터 끝까지", font=font(28, True), fill=DARK)
    end = bolt_side(d, x0 + 80, y0 + 20, 25, 5, sc=8)
    hh = 5 * 0.6 * 8
    d.line([(x0 + 160, y0 + 20 + hh), (x0 + 160, end)], fill=RED, width=3)
    for yy in (y0 + 20 + hh, end):
        d.line([(x0 + 150, yy), (x0 + 170, yy)], fill=RED, width=3)
    d.text((x0 + 180, (y0 + 20 + hh + end) / 2 - 16), "M5 x 25\n= 지름 5, 길이 25", font=font(26, True), fill=RED, spacing=6)
    d.text((40, end + 30), "봉지에 'M5x15' 처럼 이름을 써서\n길이별로 나눠 두면 헷갈리지 않는다.", font=font(23), fill=(70, 70, 70), spacing=8)
    # 조이는 법 4단계 (그림)
    steps = [("너트를 홈에", "육각 홈에 꼭짓점이 위아래로\n가게 밀어 넣는다. 빡빡하면\n줄로 홈을 살짝 다듬는다."),
             ("거꾸로 돌려 맞추기", "볼트를 꽂고 머리에서 봐서\n시계 반대로 천천히 돌리다\n'딸깍' 하면 나사산이 맞은 것."),
             ("손가락으로 끝까지", "이제 시계 방향으로 돌린다.\n뻑뻑하면 억지로 말고\n반 바퀴 풀었다 다시."),
             ("렌치로 1/4바퀴", "머리가 닿아 멈추면 렌치로\n1/4바퀴만 더. 렌치가 갑자기\n가벼워지면 나사산이 망가진 것.")]
    sx = 600
    sw = (PW - sx - 40) // 4
    for i, (t, s) in enumerate(steps):
        x = sx + i * sw
        cy = 700
        badge(d, x + 26, 640, str(i + 1), fill=RED, r=22, size=26)
        d.text((x + 60, 624), t, font=font(28, True), fill=DARK)
        cx = x + sw // 2 - 30
        # 판 두 장 + 볼트 그림
        d.rectangle([cx - 110, cy + 120, cx + 110, cy + 175], fill=PART1, outline=(120, 120, 120), width=2)
        d.rectangle([cx - 110, cy + 175, cx + 110, cy + 235], fill=PART3, outline=(120, 120, 120), width=2)
        d.rectangle([cx - 18, cy + 120, cx + 18, cy + 235], fill=(250, 250, 248))
        if i == 0:
            nut_side(d, cx, cy + 236, 5, sc=6)
            arrow(d, (cx + 150, cy + 262), (cx + 50, cy + 262), width=5, head=16)
        else:
            nut_side(d, cx, cy + 236, 5, sc=6)
            top = {1: cy + 30, 2: cy + 70, 3: cy + 100}[i]
            bolt_side(d, cx, top, 26 if i > 1 else 22, 5, sc=6)
            ax = cx + 70
            if i == 1:
                d.arc([cx - 60, top - 40, cx + 60, top + 10], 200, 340, fill=(46, 120, 60), width=5)
                d.text((cx + 70, top - 50), "풀리는 쪽 (시계 반대)", font=font(21, True), fill=(46, 120, 60))
            elif i == 2:
                d.arc([cx - 60, top - 40, cx + 60, top + 10], 200, 340, fill=RED, width=5)
                d.text((cx + 70, top - 50), "조이는 쪽 (시계 방향)", font=font(21, True), fill=RED)
            else:
                d.line([(cx, top + 6), (cx + 120, top - 40)], fill=(40, 40, 40), width=10)
                d.text((cx + 70, top - 90), "렌치 1/4바퀴", font=font(22, True), fill=RED)
        d.multiline_text((x + 10, cy + 330), s, font=font(23), fill=(60, 60, 60), spacing=8)
    p.text(40, 1170, [
        "#꼭 지킬 것",
        "!한 바퀴 원으로 여러 개(4·6·8개)를 다는 곳은 대각선 순서로, 처음엔 모두 손가락으로만 -> 그다음 렌치로 1/4바퀴씩 (다음 쪽 그림).",
        "!전동 드라이버·임팩트 금지. 볼트 머리 홈이 둥글어지거나 나사산이 녹는다.",
        "나사산이 뭉개졌으면(헛돎) 그 볼트·너트는 버리고 같은 길이로 다시 출력한다 — fasteners 폴더에 길이별 STL 이 있다.",
        "PLA 는 시간이 지나면 조금 풀린다. 처음 일주일 뒤 한 번, 그다음 한 달에 한 번 렌치로 1/8바퀴씩 다시 조여 본다.",
        "같은 구멍에 너무 자주 풀고 조이면 암나사가 닳는다 — 감속기 볼트는 조립할 때 한 번에 맞게 조인다.",
    ], size=25, width=PW - 100)
    return p


def bolts2(no):
    p = Page("나사 조이기 ② 볼트가 지나가는 길 · 조이는 순서", "이 팔에는 볼트가 세 종류의 길로 들어간다. 머리가 어디 있고 끝이 어디서 받히는지 알면 순서가 헷갈리지 않는다", no)
    d = p.d
    f = font(24, True)
    W3 = (PW - 80) // 3
    cols = [(40, "고정 볼트 (감속기 -> 링크 벽)", "M5 x 60 / 48 · 렌치 4 mm"),
            (40 + W3, "출력 볼트 (출력 플랜지 -> 다음 링크)", "M5 x 10 / 14 · 렌치 4 mm"),
            (40 + 2 * W3, "모터 볼트 (링크 벽 -> 모터)", "M5 x 15 (NEMA23) / M3 x 13 (NEMA17)")]
    for i, (x, t, b) in enumerate(cols):
        badge(d, x + 26, 172, "ABC"[i], fill=RED, r=22, size=26)
        d.text((x + 60, 156), t, font=font(28, True), fill=DARK)
        d.text((x + 60, 196), b, font=font(23, True), fill=RED)
    # A 고정 볼트
    x, cx = 40, 40 + 170
    block(d, x + 40, 330, x + 300, 350, PART3, "덮개", f, hole=(cx, 18))
    block(d, x + 40, 350, x + 300, 560, PART3, "감속기 하우징", f, hole=(cx, 18))
    block(d, x + 40, 560, x + 300, 640, PART1, "링크 벽", f, hole=(cx, 18))
    d.rectangle([cx - 30, 640, cx + 30, 680], fill=(250, 250, 248), outline=(120, 120, 120))
    bolt_side(d, cx, 300, 58, 5, sc=6)
    nut_side(d, cx, 644, 5, sc=6)
    d.text((x + 320, 660), "<- 너트 (벽 뒤, 모터 쪽 홈)", font=f, fill=RED)
    d.text((x + 320, 290), "<- 머리 (덮개 위)", font=f, fill=RED)
    p.text(x, 760, ["감속기를 다 쌓고 덮개까지 얹은 뒤에 넣는다.", "길어서 처음 끼울 때 하우징·벽 구멍이 일직선인지 손으로 맞춘다.",
                    "너트는 볼트를 꽂기 전에 벽 뒤 홈에 미리."], size=23, width=W3 - 40)
    # B 출력 볼트
    x, cx = 40 + W3, 40 + W3 + 170
    block(d, x + 40, 330, x + 300, 410, PART2, "다음 링크 판 (상완·터렛·전완 …)", f, hole=(cx, 18))
    block(d, x + 40, 410, x + 300, 520, PART3, "출력 플랜지", f, hole=(cx, 18))
    d.rectangle([cx - 30, 470, x + 300, 500], fill=(250, 250, 248), outline=(120, 120, 120))
    bolt_side(d, cx, 300, 16, 5, sc=6)
    nut_side(d, cx, 470, 5, sc=6)
    arrow(d, (x + 360, 485), (cx + 40, 485), width=5, head=16)
    d.text((x + 320, 530), "너트를 플랜지 옆 홈으로\n밀어 넣는다 (링크를 대기 전)", font=f, fill=RED, spacing=6)
    p.text(x, 760, ["플랜지는 감속기 덮개 위로 튀어나와 있어 옆 홈이 보인다.", "링크 안쪽에서 볼트를 넣어 너트로. 렌치가 안 들어가면 링크를 관절째 돌려 각도를 바꾼다."],
           size=23, width=W3 - 40)
    # C 모터 볼트
    x, cx = 40 + 2 * W3, 40 + 2 * W3 + 170
    block(d, x + 40, 330, x + 300, 420, PART1, "링크 벽 (감속기 쪽이 위)", f, hole=(cx, 18))
    d.rectangle([cx - 34, 330, cx + 34, 365], fill=(250, 250, 248))
    block(d, x + 40, 420, x + 300, 560, (120, 124, 130), "모형 모터 앞 엔드벨\n(암나사)", f)
    bolt_side(d, cx, 335, 24, 5, sc=6)
    p.text(x, 760, ["너트가 없다 — 모터 엔드벨의 암나사로 바로.", "머리는 벽에 묻혀 나중에 감속기 하우징 밑에 가려진다.",
                    "!그래서 모터를 감속기보다 먼저 단다."], size=23, width=W3 - 40)
    # 대각선 순서
    y0 = 1010
    d.text((40, y0), "한 바퀴로 도는 볼트는 대각선 순서로 — 처음 한 바퀴는 손가락으로만, 두 번째 바퀴에 렌치 1/4바퀴씩", font=font(30, True), fill=DARK)
    orders = [(4, [0, 2, 1, 3], "모터 4개 · J6 4개"), (6, [0, 3, 1, 4, 2, 5], "J2~J5 감속기 6개"), (8, [0, 4, 2, 6, 1, 5, 3, 7], "J1 감속기 · 베이스 8개")]
    for k, (n, order, name) in enumerate(orders):
        cx, cy, r = 260 + k * 760, y0 + 330, 210
        d.ellipse([cx - r - 40, cy - r - 40, cx + r + 40, cy + r + 40], outline=(190, 190, 190), width=4)
        pts = [(cx + r * math.cos(math.radians(90 - 360 * i / n)), cy - r * math.sin(math.radians(90 - 360 * i / n))) for i in range(n)]
        for a, b in zip(order, order[1:]):
            d.line([pts[a], pts[b]], fill=(235, 160, 140), width=3)
        for step, idx in enumerate(order):
            badge(d, pts[idx][0], pts[idx][1], str(step + 1), fill=RED if step == 0 else DARK, r=26, size=26)
        d.text((cx + r + 70, cy - 20), name, font=font(26, True), fill=DARK)
    return p
