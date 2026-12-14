"""센터용 한 장: 서포트가 필요한 부품(빨강 = 서포트 자리) / 서포트를 넣으면 안 되는 부품."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "cad")); sys.path.insert(0, str(HERE))
from build import read_stl
from raster import render, font
STL = HERE.parent / "cad" / "stl"
RED, GRN, DARK = (214, 39, 40), (46, 120, 60), (30, 30, 30)
def pic(path, size, el, red=True, az=-30):
    t = read_stl(STL / f"{path}.stl").astype(float)
    z0 = t.reshape(-1, 3)[:, 2].min()
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); nl = np.linalg.norm(n, axis=1)
    nz = np.where(nl > 1e-12, n[:, 2] / np.maximum(nl, 1e-12), 0)
    m = (nz < -0.72) & (t[:, :, 2].mean(1) > z0 + 0.35) if red else np.zeros(len(t), bool)
    col = np.where(m[:, None], np.array([[214, 39, 40]], float), np.array([[150, 160, 172]], float))
    im, _ = render([(t, col)], size, az=az, el=el, margin=24)
    return im
W, H = 2400, 1900
o = Image.new("RGB", (W, H), (250, 250, 248)); d = ImageDraw.Draw(o)
d.text((30, 20), "서포트 요청 — 자동 서포트는 꺼 주시고, 아래 3종(8개)에만 부탁드립니다", font=font(44, True), fill=DARK)
d.text((30, 82), "그림은 출력 방향(아래가 베드). 빨간 면 = 공중에 뜨는 아랫면. 나머지 처마는 짧은 다리(브리지)·나사산 경사면이라 서포트 없이 나오도록 설계했습니다.",
       font=font(24), fill=(80, 80, 80))
# A: 서포트 필요
d.rounded_rectangle([20, 140, W - 20, 860], 16, outline=GRN, width=4)
d.text((44, 156), "A. 서포트 필요 — 서포트 칠하기(페인트)로 빨간 면 아래만, 가능하면 '바닥에서만'", font=font(32, True), fill=GRN)
A = [("arm/wrist", 120, "손목 1개 · XL 1번 판", "아치 안쪽 지붕 (안이 넓어 떼기 쉬움)"),
     ("nema17_40/front_bell", 125, "모형 모터 앞 엔드벨 6개 · XL 1·4·6번 판", "플랜지 아랫면 — 파일럿(2 mm) 위로 뜬 면, 바닥에서 2 mm"),
     ("gripper/output", 125, "서보 출력 기어 1개 · XL 4번 판", "기어 아랫면 (가는 축 위에 뜬 원판)")]
for i, (p, el, t1, t2) in enumerate(A):
    x = 40 + i * 780
    o.paste(pic(p, (740, 520), el), (x, 220))
    d.text((x + 10, 750), t1, font=font(27, True), fill=DARK)
    d.text((x + 10, 790), t2, font=font(23), fill=(70, 70, 70))
# B: 서포트 금지
d.rounded_rectangle([20, 890, W - 20, H - 20], 16, outline=RED, width=4)
d.text((44, 906), "B. 서포트 금지 — 안쪽에 서포트가 생기면 떼어낼 수 없어 부품을 못 씁니다", font=font(32, True), fill=RED)
B = [("fasteners/bolt_m5x15", "출력 볼트·너트 (XL 1~5·7·8)", "나사산 경사면 — 서포트 붙으면 나사 못 씀"),
     ("nema17_60/bearing", "모형 모터 베어링 12개 (XL 4)", "끼워진 채 출력 — 안쪽 틈이 붙어 버림"),
     ("planetary_j6/housing", "J6 하우징 + 캐리어 (XL 1)", "끼워진 채 출력 — 캐리어가 돌아야 함"),
     ("nema17_60/bk_spring", "브레이크 스프링 16개 (XL 4·8)", "고리 사이 틈 — 서포트 넣으면 스프링 아님"),
     ("cycloid_j2/disc_b", "감속기 원판·톱니·기어 전부", "맞물리는 면 — 0.25 mm 틈이 사라짐")]
for i, (p, t1, t2) in enumerate(B):
    x = 40 + i * 470
    o.paste(pic(p, (440, 600), 55, red=False), (x, 970))
    d.text((x + 8, 1600), t1, font=font(24, True), fill=DARK)
    d.text((x + 8, 1640), t2, font=font(21), fill=(70, 70, 70))
d.text((44, 1720), "너트 홈·가로 구멍 천장(물방울 모양)·45° 경사·작은 턱(1~3 mm)도 서포트 없이 나오게 만든 곳입니다 (서포트 붙으면 구멍이 막힘).",
       font=font(24, True), fill=DARK)
d.text((44, 1765), "PrusaSlicer: 서포트 '칠하기(paint-on)' 또는 '서포트 강제 영역(enforcer)'만 쓰고 자동 서포트는 끔. 판 파일은 객체 분리 없이 한 덩어리 그대로.",
       font=font(24), fill=(70, 70, 70))
o.save(HERE / "서포트_요청.png"); print(o.size)
