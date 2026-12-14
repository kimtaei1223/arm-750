"""작은 직교 투영 래스터라이저: [(삼각형, 색)] -> PIL 그림 + 모델 좌표를 화면 좌표로 바꾸는 함수."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
FONT = "/System/Library/Fonts/AppleSDGothicNeo.ttc"
def font(s, bold=False): return ImageFont.truetype(FONT, s, index=6 if bold else 0)
def rgb(h): return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float)

def subdivide(t, max_edge):
    """긴 변을 가진 삼각형을 4개로 나누기를 반복 (그리는 순서 오류를 줄임)"""
    out = []
    while len(t):
        e = np.max(np.linalg.norm(t - np.roll(t, 1, axis=1), axis=2), axis=1)
        big = e > max_edge
        out.append(t[~big]); b = t[big]
        if not len(b): break
        m01, m12, m20 = (b[:, 0] + b[:, 1]) / 2, (b[:, 1] + b[:, 2]) / 2, (b[:, 2] + b[:, 0]) / 2
        t = np.concatenate([np.stack([b[:, 0], m01, m20], 1), np.stack([m01, b[:, 1], m12], 1),
                            np.stack([m20, m12, b[:, 2]], 1), np.stack([m01, m12, m20], 1)])
    return np.concatenate(out)

def render(meshes, size, az=-35, el=40, ss=2, margin=40, bg=(250, 250, 248), extra_pts=None, max_edge=None, light=None):
    """el: 바로 위에서 내려다본 방향(0)으로부터 기울인 각도 (90 이면 옆에서 수평으로 봄)"""
    if max_edge:
        meshes = [(subdivide(t, max_edge), c) if isinstance(c, str) else (t, c) for t, c in meshes]
    a, e = math.radians(az), -math.radians(el)
    Rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    Rx = np.array([[1, 0, 0], [0, math.cos(e), -math.sin(e)], [0, math.sin(e), math.cos(e)]])
    R = Rx @ Rz
    pts = np.concatenate([t.reshape(-1, 3) for t, _ in meshes] + ([np.asarray(extra_pts, float)] if extra_pts is not None else []))
    q = pts @ R.T; lo, hi = q.min(0), q.max(0)
    W, H = size[0] * ss, size[1] * ss
    sc = min((W - 2 * margin * ss) / max(hi[0] - lo[0], 1e-6), (H - 2 * margin * ss) / max(hi[1] - lo[1], 1e-6))
    ox = (W - (hi[0] - lo[0]) * sc) / 2; oy = (H - (hi[1] - lo[1]) * sc) / 2
    def scr(p, final=True):
        qq = np.asarray(p, float) @ R.T
        s = np.stack([(qq[..., 0] - lo[0]) * sc + ox, H - ((qq[..., 1] - lo[1]) * sc + oy)], -1)
        return s / ss if final else s
    img = Image.new("RGB", (W, H), bg); d = ImageDraw.Draw(img)
    view = R.T @ np.array([0, 0, 1.0])
    light = np.array([-0.4, -0.5, 0.77] if light is None else light, float); light /= np.linalg.norm(light)
    allt, allc = [], []
    for t, c in meshes:   # c: 색 하나 또는 삼각형마다 색 (N x 3 배열)
        allt.append(t)
        allc.append(np.repeat(rgb(c)[None], len(t), 0) if isinstance(c, str) else np.asarray(c, float))
    T = np.concatenate(allt); C = np.concatenate(allc)
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); nl = np.linalg.norm(n, axis=1); ok = nl > 1e-12
    n[ok] /= nl[ok, None]
    s2 = scr(T, final=False); depth = (T @ R.T)[..., 2].mean(1)
    front = ((n @ view) > 0) & ok
    sh = 0.45 + 0.55 * np.clip(n @ light, 0, None)
    for i in np.argsort(depth):
        if front[i]:
            d.polygon([tuple(x) for x in s2[i]], fill=tuple(int(v) for v in np.clip(C[i] * sh[i] + 18, 0, 255)))
    return img.resize(size, Image.LANCZOS), scr

def arrow(d, p0, p1, color=(214, 39, 40), width=6, head=18):
    p0, p1 = np.array(p0, float), np.array(p1, float)
    d.line([tuple(p0), tuple(p1)], fill=color, width=width)
    v = p1 - p0; v /= np.linalg.norm(v); nrm = np.array([-v[1], v[0]])
    d.polygon([tuple(p1 + v * 4), tuple(p1 - v * head + nrm * head * 0.6), tuple(p1 - v * head - nrm * head * 0.6)], fill=color)

def arc_arrow(d, center_pts, color=(214, 39, 40), width=6, head=18):
    """center_pts: 화면 좌표 점 목록 (호를 따라). 끝에 화살촉."""
    pts = [tuple(p) for p in center_pts]
    d.line(pts, fill=color, width=width, joint="curve")
    arrow(d, center_pts[-3], center_pts[-1], color, width, head)

def badge(d, x, y, text, fill=(30, 30, 30), r=22, size=28):
    d.ellipse([x - r, y - r, x + r, y + r], fill=fill, outline=(255, 255, 255), width=3)
    f = font(size, True); d.text((x - d.textlength(text, font=f) / 2, y - size * 0.68), text, font=f, fill=(255, 255, 255))

def label(d, xy, text, f, fill=(30, 30, 30), pad=8, spacing=6):
    """흰 바탕 상자 위에 글자"""
    x, y = xy
    l, t, r, b = d.multiline_textbbox((x, y), text, font=f, spacing=spacing)
    d.rounded_rectangle([l - pad, t - pad, r + pad, b + pad], 10, fill=(255, 255, 255), outline=(215, 215, 210))
    d.multiline_text((x, y), text, font=f, fill=fill, spacing=spacing)
