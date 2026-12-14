"""조립 설명서 공통: STL 불러오기, 분해도 그리기(이름표 자동 배치), 쪽 틀."""
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent.parent / "cad"))
from build import read_stl          # noqa: E402
from raster import render, font, arrow, badge   # noqa: E402

STL = HERE / "stl"
PW, PH = 2400, 1700                 # 쪽 크기 (A4 가로 비율)
BG = (250, 250, 248)
RED = (214, 39, 40)
NEW = "#f07020"                     # 이번 단계에 새로 끼우는 부품
OLD = "#c3c8cf"                     # 이미 달린 부품
DARK = (30, 30, 30)


@lru_cache(None)
def L(path):
    """'group/name' -> 삼각형 배열 (조립 위치)"""
    return read_stl(STL / f"{path}.stl").astype(float)


def mv(t, v):
    t = t.copy(); t[..., :] += np.asarray(v, float); return t


def center(path, v=(0, 0, 0)):
    p = L(path).reshape(-1, 3)
    return (p.min(0) + p.max(0)) / 2 + np.asarray(v, float)


def fig(items, size, az=-35, el=55, labels=(), arrows=(), margin=60, max_edge=None, extra=None, light=None, lab_size=24, mode="LR"):
    """items: [(경로 또는 삼각형, 색, 이동)] / labels: [(3D 점, 글)] — 글은 왼쪽·오른쪽 가장자리에 자동 배치
    arrows: [(3D 시작, 3D 끝)]"""
    meshes = []
    for it in items:
        src, col, off = it if len(it) == 3 else (*it, (0, 0, 0))
        t = L(src) if isinstance(src, str) else src
        meshes.append((mv(t, off), col))
    img, scr = render(meshes, size, az=az, el=el, margin=margin, max_edge=max_edge, extra_pts=extra, light=light)
    d = ImageDraw.Draw(img)
    for a, b in arrows:
        arrow(d, scr(a), scr(b), width=6, head=20)
    (place_labels if mode == "LR" else place_labels_tb)(d, [(scr(p), t) for p, t in labels], size, lab_size)
    return img


def place_labels(d, pts, size, fs=24):
    """화면 점마다 이름표를 가까운 옆 가장자리에, 위아래 겹치지 않게"""
    f = font(fs, True)
    W, H = size
    sides = {"L": [], "R": []}
    for (x, y), t in pts:
        sides["L" if x < W / 2 else "R"].append((y, x, t))
    for side, lst in sides.items():
        lst.sort()
        last = -1e9
        for y, x, t in lst:
            lines = t.split("\n")
            h = len(lines) * (fs + 8) + 8
            ty = max(y - h / 2, last + 6, 6)
            ty = min(ty, H - h - 6)
            last = ty + h
            tw = max(d.textlength(s, font=f) for s in lines)
            tx = 12 if side == "L" else W - tw - 24
            ax = tx + tw + 12 if side == "L" else tx - 8
            d.line([(x, y), (ax, ty + h / 2)], fill=(110, 110, 110), width=2)
            d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(60, 60, 60))
            d.rounded_rectangle([tx - 8, ty, tx + tw + 8, ty + h], 8, fill=(255, 255, 255), outline=(205, 205, 200))
            for i, s in enumerate(lines):
                d.text((tx, ty + 6 + i * (fs + 8)), s, font=f, fill=DARK)


class Page:
    def __init__(self, title, sub="", no=None):
        self.img = Image.new("RGB", (PW, PH), BG)
        self.d = ImageDraw.Draw(self.img)
        self.d.rectangle([0, 0, PW, 118], fill=(36, 40, 46))
        self.d.text((40, 22), title, font=font(46, True), fill=(255, 255, 255))
        if sub:
            self.d.text((40, 78), sub, font=font(24), fill=(200, 205, 212))
        self.no = no

    def panel(self, x, y, w, h, im, cap=None, step=None, tag=None):
        if im.size != (w, h - (50 if cap else 0)):
            im = im.copy(); im.thumbnail((w, h - (50 if cap else 0)))
        if cap:
            if step is not None:
                badge(self.d, x + 26, y + 22, str(step), fill=RED, r=22, size=26)
            self.d.text((x + (60 if step is not None else 10), y + 4), cap, font=font(28, True), fill=DARK)
            y += 50
        self.img.paste(im, (x + (w - im.width) // 2, y))
        if tag:   # 볼트 꼬리표 (그림 왼쪽 위)
            f = font(24, True)
            tw = self.d.textlength(tag, font=f)
            self.d.rounded_rectangle([x + 10, y + 4, x + 34 + tw, y + 44], 18, fill=(255, 240, 236), outline=RED, width=2)
            self.d.text((x + 22, y + 10), tag, font=f, fill=RED)

    def text(self, x, y, lines, size=26, gap=12, width=None):
        """lines: 문자열 또는 (문자열, 색, 굵게). '!' 로 시작하면 빨강 굵게, '#' 로 시작하면 소제목"""
        for ln in lines:
            if isinstance(ln, tuple):
                s, c, b = ln
            elif ln.startswith("!"):
                s, c, b = ln[1:], RED, True
            elif ln.startswith("#"):
                s, c, b = ln[1:], DARK, True
                y += 6
            else:
                s, c, b = ln, (55, 55, 55), False
            f = font(size + (4 if ln.startswith("#") else 0), b)
            if width:   # 줄바꿈
                words, cur, out = s.split(" "), "", []
                for w_ in words:
                    if self.d.textlength(cur + " " + w_, font=f) > width and cur:
                        out.append(cur); cur = w_
                    else:
                        cur = (cur + " " + w_).strip()
                out.append(cur)
            else:
                out = [s]
            for i, o in enumerate(out):
                self.d.text((x + (28 if i else 0), y), o, font=f, fill=c)
                y += size + gap
        return y

    def table(self, x, y, cols, rows, size=24, rh=40, head=True):
        f, fb = font(size), font(size, True)
        for i, r in enumerate(rows):
            if i % 2 == (0 if head else 1) and (i or not head):
                self.d.rectangle([x - 8, y + i * rh - 4, x + sum(cols) + 8, y + (i + 1) * rh - 6], fill=(238, 238, 233))
            cx = x
            for j, c in enumerate(r):
                self.d.text((cx, y + i * rh), str(c), font=fb if (head and i == 0) or j == 0 else f, fill=DARK)
                cx += cols[j]
        if head:
            self.d.line([(x - 8, y + rh - 6), (x + sum(cols) + 8, y + rh - 6)], fill=(160, 160, 160), width=2)
        return y + len(rows) * rh

    def save(self, path, total):
        if self.no is not None:
            s = f"{self.no} / {total}"
            self.d.text((PW - 40 - self.d.textlength(s, font=font(26, True)), 40), s, font=font(26, True), fill=(255, 255, 255))
        self.img.save(path)


def place_labels_tb(d, pts, size, fs=24):
    """이름표를 위·아래 띠에 번갈아 (x 순서대로, 옆으로 겹치지 않게)"""
    f = font(fs, True)
    W, H = size
    last = {0: -1e9, 1: -1e9}
    for i, ((x, y), t) in enumerate(sorted(pts, key=lambda q: q[0][0])):
        band = i % 2
        tw = d.textlength(t, font=f); h = fs + 16
        tx = max(x - tw / 2, last[band] + 14, 10)
        tx = min(tx, W - tw - 20)
        last[band] = tx + tw + 16
        ty = 8 if band == 0 else H - h - 8
        ay = ty + h if band == 0 else ty
        d.line([(x, y), (tx + tw / 2, ay)], fill=(110, 110, 110), width=2)
        d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(60, 60, 60))
        d.rounded_rectangle([tx - 8, ty, tx + tw + 8, ty + h], 8, fill=(255, 255, 255), outline=(205, 205, 200))
        d.text((tx, ty + 6), t, font=f, fill=DARK)
