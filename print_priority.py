"""출력 신청 우선순위 — STL 파일 1개당 드는 자원(필라멘트·출력 시간)이 큰 것부터.

센터가 도중에 '너무 많이 이용했다'며 출력을 끊더라도, 큰 프린터가 꼭 필요하고 재료가 많이 드는 부품은
이미 받아 둔 상태가 되도록 순서를 정한다. 작고 개수만 많은 부품(볼트·롤러·코일)은 가정용 프린터로도
출력할 수 있으므로 마지막으로 미룬다.

필라멘트 양은 CAD가 있는 부품(cad/stl)은 실제 형상(벽 3겹·채움 15%), 나머지는 외곽 치수 x 형상 계수로 추정한다.
출력 시간은 0.4 mm 노즐 기준 시간당 약 12 g 으로 어림한다.

실행: python3 print_priority.py  ->  print_priority.csv
"""
import csv
import math
from pathlib import Path

import mockup
from cad.build import filament_g, read_stl

HERE = Path(__file__).parent
PLA = 1.24
GRAMS_PER_HOUR = 12.0

# CAD 로 만든 부품: mockup 부품 이름의 앞부분 -> cad/stl 아래 STL 파일
CAD_STL = {
    ("팔 구조", "상완"): "arm/upper_arm", ("팔 구조", "전완 앞"): "arm/forearm_front", ("팔 구조", "어깨 터렛"): "arm/turret",
    ("팔 구조", "베이스 스커트"): "arm/base_skirt", ("팔 구조", "베이스 상판"): "arm/base_deck",
    ("팔 구조", "전완 뒤"): "arm/forearm_rear", ("팔 구조", "책상 클램프"): "arm/clamp",
    ("팔 구조", "클램프 나사"): "arm/clamp_screw", ("팔 구조", "클램프 너트"): "arm/clamp_nut",
    ("팔 구조", "클램프 패드"): "arm/clamp_pad",
    ("팔 구조", "손목 몸체"): "arm/wrist",
    ("팔 구조", "덮개 상완 바깥 J2"): "arm/cover_ua_lo", ("팔 구조", "덮개 상완 바깥 J3"): "arm/cover_ua_hi",
    ("팔 구조", "덮개 전완 앞"): "arm/cover_ff", ("팔 구조", "덮개 손목"): "arm/cover_wr",
    ("팔 구조", "덮개 J5 볼 마개"): "arm/cap_j5", ("팔 구조", "덮개 베이스 아치"): "arm/arch_cover",
}


HOLLOW = ("상완", "전완", "하우징", "터렛", "손목 몸체", "케이스", "엔드벨", "그리퍼 몸체")
WALL = 2.5        # 속이 빈 부품의 벽 두께 [mm]
RIB = 1.3         # 내부 리브·보스·나사 자리 추가분


def is_hollow(name):
    return any(k in name for k in HOLLOW)


def solid_fraction(name):
    """속이 차 있는 부품: 외곽 상자 대비 실제 형상 비율 (원판·롤러는 큼)."""
    if any(k in name for k in ("볼트", "핀", "축", "롤러")):
        return 0.70                       # 원기둥 계열 (π/4 근처)
    if any(k in name for k in ("커버", "덮개", "클램프", "마운트")):
        return 0.50
    return 0.60


def print_fill(vol_cm3):
    """큰 부품은 벽+채움(유효 45%), 작은 부품은 거의 꽉 차게 출력된다."""
    return 0.45 if vol_cm3 > 20 else 0.85


def estimate(group, name, dims):
    if (group, name) in mockup.CAD_STL:   # mockup.reducer_parts() 가 채운 정확한 대응
        return filament_g(read_stl(HERE / "cad" / "stl" / f"{mockup.CAD_STL[(group, name)]}.stl")), "CAD 실측"
    for (g, prefix), stl in CAD_STL.items():
        if group == g and name.startswith(prefix):
            return filament_g(read_stl(HERE / "cad" / "stl" / f"{stl}.stl")), "CAD 실측"
    if len(dims) == 4:                    # stadium: 축간 거리, 끝 반지름 2개, 두께 -> 외곽 상자로 근사
        c, r1, r2, h = dims
        dims = (c + r1 + r2, 2 * max(r1, r2), h)
    if is_hollow(name):                   # 속이 빈 부품: 겉넓이 x 벽 두께 (벽은 꽉 차게 출력)
        l, w, h = dims
        vol = 2 * (l * w + l * h + w * h) * WALL * RIB / 1000
        return vol * PLA, "추정 (껍데기)"
    vol = math.prod(dims) * solid_fraction(name) / 1000
    return vol * PLA * print_fill(vol), "추정"


def main():
    rows = []
    for group, name, qty, dims, nozzle, note in mockup.all_parts():
        unit_g, src = estimate(group, name, dims)
        printer = mockup.printer_for(dims)
        rows.append(dict(group=group, name=name, qty=qty, printer=printer, unit_g=unit_g,
                         total_g=unit_g * qty, nozzle=nozzle, src=src))

    # 정렬: (1) 큰 프린터가 꼭 필요한 부품 먼저, (2) STL 1개당 총 필라멘트가 많은 순
    big = {"Prusa XL": 0, "Bambu": 1, "Prusa MK4": 2}
    rows.sort(key=lambda r: (big[r["printer"]], -r["total_g"]))

    # 차수: 누적 필라멘트 비율로 나눈다 (1차 = 전체의 약 50%, 2차 = 80%, 3차 = 95%, 4차 = 나머지)
    total = sum(r["total_g"] for r in rows)
    acc = 0.0
    for r in rows:
        acc += r["total_g"]
        share = acc / total
        r["batch"] = 1 if (share <= 0.50 or r["printer"] != "Prusa MK4") else 2 if share <= 0.80 else 3 if share <= 0.95 else 4

    out = HERE / "print_priority.csv"
    with out.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["순위", "신청 차수", "그룹", "부품", "출력 개수", "STL 1개당 필라멘트(g)", "예상 출력 시간(h)",
                    "필요 프린터", "노즐", "무게 근거"])
        for i, r in enumerate(rows, 1):
            w.writerow([i, r["batch"], r["group"], r["name"], r["qty"], round(r["total_g"], 1),
                        round(r["total_g"] / GRAMS_PER_HOUR, 1), r["printer"], r["nozzle"], r["src"]])

    print(f"STL {len(rows)}종, 필라멘트 약 {total / 1000:.2f} kg, 출력 약 {total / GRAMS_PER_HOUR:.0f} 시간")
    for b in (1, 2, 3, 4):
        sel = [r for r in rows if r["batch"] == b]
        g = sum(r["total_g"] for r in sel)
        print(f"  {b}차: STL {len(sel):3d}개, 부품 {sum(r['qty'] for r in sel):4d}개, "
              f"필라멘트 {g:7.0f} g ({g / total * 100:4.1f}%), 약 {g / GRAMS_PER_HOUR:5.1f} h")
    print("\n상위 25개:")
    for i, r in enumerate(rows[:25], 1):
        print(f"  {i:2d}. [{r['batch']}차] {r['group']} / {r['name'][:28]:28s} x{r['qty']:<3d} "
              f"{r['total_g']:6.0f} g  {r['printer']}")
    print(f"저장: {out.name}")


if __name__ == "__main__":
    main()
