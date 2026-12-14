"""1회차 판 5장: 부품마다 색과 번호, 오른쪽에 이름표. 단순 직교 투영 래스터라이저 (PIL)."""
import json, math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = Path(__file__).resolve().parent
FONT = "/System/Library/Fonts/AppleSDGothicNeo.ttc"
def font(s, bold=False): return ImageFont.truetype(FONT, s, index=6 if bold else 0)
NAMES = {  # 라벨 -> (부르는 이름, 설명, 시험 표시)
 "팔 구조 / 상완 (upper_arm) [CAD]": ("상완", "팔의 긴 윗부분 (트러스 무늬)", False),
 "감속기 J2 (핀리스 사이클로이드 1:60) / 편심 캠 (모터 축 D컷 직결) [CAD]": ("J2 캠", "작은 고리, 가운데 D자 구멍", True),
 "감속기 J2 (핀리스 사이클로이드 1:60) / 사이클로이드 원판 A (편심 베어링 일체) [CAD]": ("J2 원판 A", "물결 테두리 원판, 가운데 베어링", True),
 "감속기 J4·J5 (핀리스 사이클로이드 1:20) / 하우징 (치 일체) [CAD]": ("J4·J5 하우징", "작은 감속기 통 (안쪽에 톱니)", False),
 "팔 구조 / 베이스 스커트 [CAD]": ("베이스 스커트", "맨 아래 받침 통, 아치 창 4개", False),
 "팔 구조 / 전완 앞 (forearm_front) [CAD]": ("전완 앞", "끝이 둥근 판, 긴 구멍 2개", False),
 "팔 구조 / 베이스 상판 [CAD]": ("베이스 상판", "스커트 위에 얹는 원판", False),
 "감속기 J2 (핀리스 사이클로이드 1:60) / 하우징 (치 일체) [CAD]": ("J2 하우징", "중간 크기 감속기 통 (안쪽에 톱니)", True),
 "감속기 J1 (핀리스 사이클로이드 1:20) / 하우징 (치 일체) [CAD]": ("J1 하우징", "가장 큰 감속기 통", False),
 "감속기 J1 (핀리스 사이클로이드 1:20) / 출력 플랜지 (핀·크로스 롤러 내륜·가운데 베어링 일체) [CAD]": ("J1 출력 플랜지", "핀이 선 큰 원판", False),
 "팔 구조 / 어깨 터렛 [CAD]": ("어깨 터렛", "원판 위에 반원 벽이 선 부품", False),
 "그리퍼 / 평행 그리퍼 몸체 (서보 칸 + 랙 레일) [CAD]": ("그리퍼 몸체", "작은 상자 모양", False),
 "팔 구조 / 책상 클램프 [CAD]": ("책상 클램프", "C자 모양 (옆으로 누움)", False),
 "감속기 J1 (핀리스 사이클로이드 1:20) / 덮개 [CAD]": ("J1 덮개", "얇은 큰 고리", False),
 "팔 구조 / 클램프 나사 M8x90 [CAD]": ("클램프 나사", "손잡이 달린 긴 나사", False),
 "감속기 J4·J5 (핀리스 사이클로이드 1:20) / 출력 플랜지 (핀·크로스 롤러 내륜·가운데 베어링 일체) [CAD]": ("J4·J5 출력 플랜지", "핀이 선 작은 원판", False),
 "감속기 J1 (핀리스 사이클로이드 1:20) / 크로스 롤러 외륜 반쪽 [CAD]": ("J1 외륜 반쪽", "얇은 고리 (2개가 한 쌍)", False),
 "감속기 J3 (핀리스 사이클로이드 1:60) / 출력 플랜지 (핀·크로스 롤러 내륜·가운데 베어링 일체) [CAD]": ("J3 출력 플랜지", "핀이 선 작은 원판", False),
}
PAL = ["#4e79a7", "#f28e2b", "#59a14f", "#b07aa1", "#76b7b2", "#edc948", "#9c755f", "#8cd17d", "#a0cbe8", "#bab0ac", "#86bcb6", "#d4a6c8"]
TEST = "#d62728"
def rgb(h): return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float)

def render(pi, meta, size=(1300, 1000), az=-35, el=52, ss=2):
    tri = np.load(HERE / f"plate{pi}_tri.npy")
    gid = np.full(len(tri), -1)
    for k, it in enumerate(meta["items"]):
        gid[np.load(HERE / it["idx_file"])] = k
    # 같은 이름끼리 같은 번호
    names = []
    for it in meta["items"]:
        if it["label"] not in names: names.append(it["label"])
    num = [names.index(it["label"]) for it in meta["items"]]
    a, e = math.radians(az), -math.radians(el)   # 위에서 내려다봄 (화면 위쪽 = +z 쪽)
    Rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    Rx = np.array([[1, 0, 0], [0, math.cos(e), -math.sin(e)], [0, math.sin(e), math.cos(e)]])
    R = Rx @ Rz
    bed = np.array([[0, 0, 0], [360, 0, 0], [360, 360, 0], [0, 360, 0]], float)
    allp = np.concatenate([tri.reshape(-1, 3), bed]) @ R.T
    lo, hi = allp.min(0), allp.max(0)
    W, H = size[0] * ss, size[1] * ss
    sc = min((W - 120 * ss) / (hi[0] - lo[0]), (H - 120 * ss) / (hi[1] - lo[1]))
    def scr(p):
        q = p @ R.T
        return np.stack([(q[..., 0] - lo[0]) * sc + 60 * ss, H - ((q[..., 1] - lo[1]) * sc + 60 * ss)], -1), q[..., 2]
    img = Image.new("RGB", (W, H), (250, 250, 248)); d = ImageDraw.Draw(img)
    bp, _ = scr(bed)
    d.polygon([tuple(x) for x in bp], fill=(228, 226, 220), outline=(170, 168, 160))
    for gx in range(0, 361, 60):
        p, _ = scr(np.array([[gx, 0, 0], [gx, 360, 0]], float)); d.line([tuple(p[0]), tuple(p[1])], fill=(210, 208, 200), width=ss)
        p, _ = scr(np.array([[0, gx, 0], [360, gx, 0]], float)); d.line([tuple(p[0]), tuple(p[1])], fill=(210, 208, 200), width=ss)
    s2, depth = scr(tri)
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); nl = np.linalg.norm(n, axis=1); ok = nl > 1e-12
    n[ok] /= nl[ok, None]
    view = R.T @ np.array([0, 0, 1.0])     # 화면 밖으로 향하는 방향 (모델 좌표)
    light = np.array([-0.4, -0.5, 0.77]); light /= np.linalg.norm(light)
    front = (n @ view) > 0
    order = np.argsort(depth.mean(1))
    for i in order:
        if not front[i] or not ok[i]: continue
        k = gid[i]
        base = rgb(TEST) if NAMES[meta["items"][k]["label"]][2] else rgb(PAL[num[k] % len(PAL)])
        sh = 0.45 + 0.55 * max(0.0, float(n[i] @ light))
        c = tuple(int(v) for v in np.clip(base * sh + 18, 0, 255))
        d.polygon([tuple(x) for x in s2[i]], fill=c)
    img = img.resize(size, Image.LANCZOS)
    # 번호표
    d = ImageDraw.Draw(img); f = font(30, True)
    placed = []
    for k, it in enumerate(meta["items"]):
        idx = np.load(HERE / it["idx_file"]); p = tri[idx].reshape(-1, 3)
        c, _ = scr(p); c = c / ss
        x, y = (c[:, 0].min() + c[:, 0].max()) / 2, (c[:, 1].min() + c[:, 1].max()) / 2   # 화면에 보이는 부품 상자의 가운데
        for px, py in placed:
            if abs(px - x) < 46 and abs(py - y) < 46: y -= 50
        placed.append((x, y))
        lab = str(num[k] + 1); r = 22
        test = NAMES[it["label"]][2]
        d.ellipse([x - r, y - r, x + r, y + r], fill=(214, 39, 40) if test else (30, 30, 30), outline=(255, 255, 255), width=3)
        tw = d.textlength(lab, font=f); d.text((x - tw / 2, y - 19), lab, font=f, fill=(255, 255, 255))
    return img, names

def sheet(pi, meta):
    img, names = render(pi, meta)
    count = {}
    for it in meta["items"]: count[it["label"]] = count.get(it["label"], 0) + 1
    L = 640; out = Image.new("RGB", (img.width + L, max(img.height, 140 + 74 * len(names))), (250, 250, 248))
    out.paste(img, (0, 0)); d = ImageDraw.Draw(out)
    d.text((img.width + 20, 28), f"{pi}번 판", font=font(44, True), fill=(20, 20, 20))
    d.text((img.width + 20, 84), meta["file"], font=font(22), fill=(110, 110, 110))
    y = 140
    for i, lab in enumerate(names):
        nm, desc, test = NAMES[lab]
        col = (214, 39, 40) if test else (30, 30, 30)
        d.ellipse([img.width + 20, y, img.width + 62, y + 42], fill=col)
        t = str(i + 1); f = font(28, True); d.text((img.width + 41 - d.textlength(t, font=f) / 2, y + 3), t, font=f, fill=(255, 255, 255))
        d.text((img.width + 78, y - 2), nm + (f"  x{count[lab]}" if count[lab] > 1 else "") + ("  ★시험" if test else ""), font=font(30, True), fill=col)
        d.text((img.width + 78, y + 36), desc, font=font(22), fill=(90, 90, 90))
        y += 74
    d.text((img.width + 20, out.height - 46), "회색 격자 = 프린터 바닥 360 x 360 mm (60 mm 간격)", font=font(20), fill=(120, 120, 120))
    out.save(HERE / f"판{pi}_부품.png")
    print(f"판{pi}_부품.png", out.size)

meta = json.load(open(HERE / "plates_r01.json"))
for pi, m in enumerate(meta, 1):
    sheet(pi, m)
