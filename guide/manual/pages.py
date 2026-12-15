"""ARM-750 조립 설명서: 쪽 PNG + 한 권 PDF (guide/ARM-750_조립설명서.pdf).
실행: python3 pages.py            (모든 쪽)
      python3 pages.py 3 7        (그 쪽만 다시)
먼저: python3 export_arm.py && python3 export_sub.py (부품 STL)"""
import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

from PIL import Image

import pages_arm as pa
import pages_sub as ps
import pages_bolt as pb
import pages_arm7 as p7
from mlib import Page, fig, center, PW, NEW, OLD, RED, DARK, font
from raster import badge

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
OUT = HERE / "out"
TOTAL = 19


def cover(no):
    p = Page("ARM-750 조립 설명서", "1:1 손 구동 6축 로봇팔 모형 · 전부 PLA 출력 · 1회차(Prusa XL 5장) + 2회차(아이메이커 Prusa XL 8장) 부품이 다 온 뒤", no)
    comps = ["base_skirt", "base_deck", "red_j1_fixed", "red_j1_out", "turret", "motor_j2", "red_j2_fixed", "red_j2_out", "upper_arm",
             "cover_ua_lo", "cover_ua_hi", "motor_j3", "red_j3_fixed", "red_j3_out", "forearm_rear", "red_j4_fixed", "red_j4_out",
             "forearm_front", "cover_ff", "wrist", "cover_wr", "cap_j5", "motor_j5", "red_j5_fixed", "red_j5_out", "red_j6", "qc",
             "g_frame", "g_servo", "g_move", "arch", "clamp_a", "clamp_b"]
    col = {"turret": "#f07020", "forearm_rear": "#f07020", "wrist": "#f07020", "cover_wr": "#f07020", "g_frame": "#f07020",
           "clamp_a": "#4e79a7", "clamp_b": "#4e79a7", "g_servo": "#2b2b2b"}
    for k in comps:
        if k.startswith("red_"): col.setdefault(k, "#5a6470" if "fixed" in k or k == "red_j6" else "#8a96a3")
        if k.startswith("motor"): col.setdefault(k, "#2b2b2b")
    a = fig([(f"arm/{k}", col.get(k, "#d4d7dc")) for k in comps], (900, 1500), az=-40, el=78, margin=40)
    p.panel(40, 150, 900, 1500, a)
    y = p.text(1000, 170, ["#차례"], size=30)
    toc = [("1", "표지 · 공구"), ("2", "전체 순서 · 부품 정리 · 관절 이름"), ("3", "나사 조이기 ① 종류 · 렌치 · 조이는 법"),
           ("4", "나사 조이기 ② 볼트 길 · 대각선 순서"), ("5", "모형 모터 ① 속 부품"), ("6", "모형 모터 ② 닫기"),
           ("7", "자세 유지 브레이크"), ("8", "감속기 — 부품과 순서"), ("9", "감속기 — 쌓기 6단계"), ("10", "J6 유성기어 · 빠른 교체 결합부"),
           ("11", "그리퍼 · 서보 모형"), ("12", "팔 ① 베이스 · J1"), ("13", "팔 ② 어깨 J2 · 상완"), ("14", "7축만: 상완 비틀기 J3"),
           ("15", "팔 ③ 팔꿈치 J3 · 전완 J4"), ("16", "팔 ④ 손목 J5 · J6 · 그리퍼"), ("17", "팔 ⑤ 덮개 · 책상 고정 · 처음 움직이기"),
           ("18", "부록 ① 볼트·너트 목록"), ("19", "부록 ② 부품이 있는 판")]
    for i, (n, t) in enumerate(toc):
        p.d.text((1000, y + 10 + i * 46), f"{n:>3}  {t}", font=font(27), fill=DARK)
    y += 10 + len(toc) * 46 + 30
    p.text(1000, y, [
        "#준비물",
        "육각 렌치 4 mm (M5 출력 볼트) · 2.5 mm (M3) · 3 mm·2 mm (모형 모터 관통 볼트)",
        "순간접착제 (감속기 가운데 조각 4개) · 칼 · 줄/사포 (거스러미) · 니퍼",
        "바셀린이나 실리콘 그리스 조금 (롤러·원판, 없어도 됨) · 마스킹테이프 · 네임펜 · 지퍼백",
    ], size=25, width=PW - 1060)
    return p


def overview(no):
    p = Page("전체 순서 · 볼트 요령 · 손질", "작은 묶음(모터·브레이크·그리퍼)을 먼저 만들고, 팔은 아래(베이스)에서 위(그리퍼)로 쌓는다", no)
    flow = [("부품 정리\n나사 요령", "2-4"), ("모형 모터 6\n+ 브레이크 4", "5-7"), ("서보·그리퍼", "11"), ("베이스·J1", "12"), ("어깨 J2", "13"),
            ("J3 · J4", "15"), ("손목 J5 · J6", "16"), ("결합부·그리퍼", "10·16"), ("덮개·고정·점검", "17")]
    bw, gap, y0 = 230, 28, 160
    for i, (t, pg) in enumerate(flow):
        x = 40 + i * (bw + gap)
        p.d.rounded_rectangle([x, y0, x + bw, y0 + 150], 16, fill=(255, 255, 255), outline=(200, 200, 195), width=3)
        badge(p.d, x + 30, y0 + 30, str(i + 1), fill=RED, r=22, size=24)
        for j, s in enumerate(t.split("\n")):
            p.d.text((x + 18, y0 + 62 + j * 34), s, font=font(27, True), fill=DARK)
        p.d.text((x + bw - 90, y0 + 14), f"{pg}쪽", font=font(22), fill=(120, 120, 120))
        if i < len(flow) - 1:
            p.d.polygon([(x + bw + 4, y0 + 65), (x + bw + gap - 4, y0 + 75), (x + bw + 4, y0 + 85)], fill=(150, 150, 150))
    W2 = (PW - 120) // 2
    p.text(40, 360, [
        "#부품 정리 (하루 먼저 해 두면 편하다)",
        "판에서 떼어 관절별 지퍼백에 나눈다: J1 / J2 / J3 / J4 / J5 / J6 / 모터 6개 각각 / 그리퍼·서보 / 덮개 / 볼트(M3·M5 길이별).",
        "볼트·너트는 길이별로 따로 — 부록 ① 의 표에 개수가 있다. 네임펜으로 봉지에 이름을 쓴다.",
        "부품 이름이 헷갈리면 부록 ② (판 번호)와 각 판 목록 그림(guide/판n_부품.png, imaker_XL_판8장.png)을 본다.",
        "#끊는 탭이 있는 부품 (한 덩어리로 출력된 것)",
        "모형 모터 베어링 12개: 가운데 D자 구멍에 렌치·축을 끼워 비틀면 끊어진다 -> 손으로 몇 바퀴 돌려 풀기.",
        "J6 하우징 + 캐리어: 하우징을 잡고 캐리어(툴 플랜지 면)를 비틀기.",
        "#2회차에 따로 온 작은 원통",
        "감속기 고리 A·B (10개), 플랜지 가운데 조각 (5개: J1·J2·J3·J4·J5) — 1회차 플랜지에서 떨어진 조각은 쓰지 않는다.",
    ], size=25, width=W2)
    p.text(80 + W2, 360, [
        "#출력 볼트·너트 요령 (자세히는 3·4쪽)",
        "M5 = 육각 렌치 4 mm, M3 = 2.5 mm. 나사산도 PLA — 처음엔 반대로 반 바퀴 돌려 나사산 시작을 찾은 뒤 조인다.",
        "!손으로 돌다 멈추면 1/4바퀴만 더. 렌치를 세게 비틀면 나사산이 뭉개진다.",
        "너트는 부품의 육각 홈에 밀어 넣는다 (꼭짓점이 위아래). 빡빡하면 줄로 홈을 살짝 다듬는다.",
        "고정 볼트(긴 것)는 감속기 덮개 -> 하우징 -> 링크 벽 -> 반대쪽 너트로 지나간다.",
        "출력 볼트(짧은 것)는 다음 링크 안쪽 -> 출력 플랜지 옆 홈의 너트로. 너트를 먼저 넣는다.",
        "모터 볼트는 감속기 쪽에서 넣어 모터 앞 엔드벨 암나사로 — 그래서 모터를 감속기보다 먼저 단다.",
        "#맞지 않을 때",
        "끼워지지 않으면 힘으로 누르지 말고 거스러미(실·턱)를 칼·줄로 정리. 회전부는 바셀린을 아주 얇게.",
        "1회차 J2 원판 A 는 빡빡하게 나와서 2회차 새 원판 A 를 쓴다.",
    ], size=25, width=W2)
    # 관절 이름 그림 (영점 자세를 옆으로 눕혀 그림)
    import numpy as np
    from mlib import L
    rot = lambda t: np.stack([t[..., 2], t[..., 1], -t[..., 0]], -1)
    comps = ["base_skirt", "base_deck", "red_j1_fixed", "red_j1_out", "turret", "motor_j2", "red_j2_fixed", "red_j2_out", "upper_arm",
             "motor_j3", "red_j3_fixed", "red_j3_out", "forearm_rear", "red_j4_fixed", "red_j4_out", "forearm_front", "wrist",
             "motor_j5", "red_j5_fixed", "red_j5_out", "red_j6", "qc", "g_frame", "g_servo", "g_move"]
    hi = {"red_j1_fixed", "red_j2_fixed", "red_j3_fixed", "red_j4_fixed", "red_j5_fixed", "red_j6"}
    items = [(rot(L(f"arm/{k}")), "#f07020" if k in hi else ("#2b2b2b" if k.startswith("motor") or k == "g_servo" else "#c9cdd3")) for k in comps]
    cen = lambda k: rot(((L(f"arm/{k}").reshape(-1, 3).min(0) + L(f"arm/{k}").reshape(-1, 3).max(0)) / 2)[None])[0]
    labs = [(cen("red_j1_fixed"), "J1 베이스 회전 (1:20)"), (cen("red_j2_fixed"), "J2 어깨 (1:60)"), (cen("red_j3_fixed"), "J3 팔꿈치 (1:60)"),
            (cen("red_j4_fixed"), "J4 전완 비틀기 (1:20)"), (cen("red_j5_fixed"), "J5 손목 꺾기 (1:20)"), (cen("red_j6"), "J6 손목 회전 (1:5)"),
            (cen("upper_arm"), "상완"), (cen("forearm_rear"), "전완 뒤"), (cen("forearm_front"), "전완 앞"), (cen("wrist"), "손목"),
            (cen("g_frame"), "그리퍼"), (cen("base_skirt"), "베이스"), (cen("turret"), "어깨 터렛")]
    img = fig(items, (PW - 80, 760), az=-12, el=72, labels=labs, margin=110, lab_size=24, mode="TB")
    p.panel(40, 880, PW - 80, 810, img, "관절 이름 (주황 = 감속기, 검정 = 모형 모터) — 팔을 옆으로 눕혀 본 모습")
    return p


def bolts(no):
    p = Page("부록 ① 볼트 · 너트 목록 (출력품)", "용도별 길이·개수. 길이는 머리 아래 길이. 모형 모터 관통 볼트·서보 케이스 나사는 각 모터·서보 묶음에 따로 있다", no)
    sys.path.insert(0, str(ROOT / "cad"))
    import fasteners_build as fb
    rows = fb.schedule()
    rows = [r if r[0] != "그리퍼 어댑터-툴 플랜지" else ("결합부 J6 판-툴 플랜지", *r[1:]) for r in rows]
    rows = [r if r[0] != "그리퍼 어댑터-본체" else ("그리퍼 도구 판-본체", *r[1:]) for r in rows]
    rows += [("결합부 손잡이 나사 + 너트", 5, 14, 1, 1),
             ("7축만: J3 비틀기 감속기 고정", 5, 48, 6, 6), ("7축만: J3 비틀기 모터", 3, 13, 4, 0), ("7축만: J3 출력-상완 앞", 5, 10, 4, 4),
             ("7축만: 브레이크 고정 (J3 비틀기)", 3, 31.5, 4, 0), ("7축만: 브레이크 해제 (J3 비틀기)", 3, 22, 2, 0)]
    half = (len(rows) + 1) // 2
    for k, part in enumerate([rows[:half], rows[half:]]):
        x = 40 + k * 1180
        t = [["용도", "볼트", "개수", "너트"]] + [[n, f"M{m} x {l:g}", f"{q}", f"{nu}" if nu else "-"] for n, m, l, q, nu in part]
        p.table(x, 160, [560, 220, 150, 150], t, size=25, rh=48)
    tb, tn = defaultdict(int), defaultdict(int)
    for n_, m, l, q, nu in rows:
        if n_.startswith("7축만"): continue
        tb[(m, l)] += q; tn[m] += nu
    s = "6축 합계 — " + ", ".join(f"M{m}x{l:g} {q}" for (m, l), q in sorted(tb.items())) + "  /  너트 " + ", ".join(f"M{m} {q}" for m, q in sorted(tn.items()))
    p.text(40, 160 + 48 * (half + 1) + 30, [s, "7축으로 만들면 위 '7축만' 5줄을 더한다: M5x48 6, M3x13 4, M5x10 4, M3x31.5 4, M3x22 2, 너트 M5 10 (판 ARM7_2of2 에 들어 있음).",
                                            "책상 클램프: M8x90 나사 2 + M8 너트 2 + 패드 2 (클램프 묶음)."], size=24, width=PW - 100)
    return p


def plates(no):
    p = Page("부록 ② 부품이 있는 판", "판 목록 그림: 1회차 guide/판1~5_부품.png · 2회차 guide/imaker_XL_판8장.png. 볼트·너트·롤러는 판마다 섞여 있다", no)
    where = defaultdict(lambda: [set(), set()])
    for k, f in enumerate([ROOT / "plates/prusaxl/plates.csv", ROOT / "plates/imaker_prusaxl/plates.csv"]):
        for r in csv.reader(open(f, encoding="utf-8-sig")):
            if not r or not r[1].endswith(".stl") or (k == 0 and r[0] != "1"):
                continue
            n = int(re.search(r"(\d+)(?:of8)?_noz", r[1]).group(1)) if k == 1 else int(re.search(r"r01_(\d+)", r[1]).group(1))
            for part in r[9].split("; "):
                g = part.split(" / ")[0]
                g = re.sub(r"\s*\(.*?\)", "", g).strip()
                where[g][k].add(n)
    rows = [["묶음", "1회차 판", "2회차 XL 판"]] + [[g, ", ".join(map(str, sorted(a))) or "-", ", ".join(map(str, sorted(b))) or "-"]
                                               for g, (a, b) in sorted(where.items())]
    half = (len(rows) + 1) // 2
    p.table(40, 160, [520, 260, 300], rows[:half], size=24, rh=46)
    y = p.table(1240, 160, [520, 260, 300], [rows[0]] + rows[half:], size=24, rh=46)
    p.text(1240, y + 30, ["#7축 추가 부품", "plates/arm7_prusaxl/ 의 판 2장 (ARM7_1of2, ARM7_2of2) — 들어 있는 부품은 같은 폴더 목록.txt"], size=24, width=1100)
    return p


PAGES = [cover, overview, pb.bolts1, pb.bolts2, ps.motor1, ps.motor2, ps.brake, ps.reducer1, ps.reducer2, ps.j6qc, ps.gripper,
         pa.base, pa.shoulder, p7.roll, pa.elbow, pa.wrist, pa.finish, bolts, plates]


def main():
    OUT.mkdir(exist_ok=True)
    want = {int(a) for a in sys.argv[1:]}
    for i, fn in enumerate(PAGES, 1):
        if want and i not in want:
            continue
        pg = fn(i)
        pg.save(OUT / f"p{i:02d}.png", TOTAL)
        print("쪽", i, fn.__name__)
    imgs = [Image.open(OUT / f"p{i:02d}.png").convert("RGB") for i in range(1, len(PAGES) + 1) if (OUT / f"p{i:02d}.png").exists()]
    pdf = ROOT / "guide" / "ARM-750_조립설명서.pdf"
    imgs[0].save(pdf, save_all=True, append_images=imgs[1:], resolution=200)
    print(pdf, len(imgs), "쪽")


if __name__ == "__main__":
    main()
