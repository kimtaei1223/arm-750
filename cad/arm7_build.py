"""7축 업그레이드 (arm.scad AX7 = 1) 빌드: 새 부품 STL, 간섭(묶음)·볼트·접촉 검사, J3 회전 범위.

실행: python3 arm7_build.py           (STL + 검사 + J3 범위)
      python3 arm7_build.py --checks  (검사만)
"""
import math
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from build import filament_g, read_stl, volume_cm3  # noqa: E402
import arm_build as ab  # noqa: E402

HERE = Path(__file__).parent
SCAD = HERE / "arm.scad"
OUT = HERE / "stl" / "arm7"
AX = ["-D", "AX7=1", "-D", "BUMP=0"]
PARTS = [("upper_rear", "상완 뒤 (J2 쪽 웹이 바닥)"), ("upper_front", "상완 앞 (팔꿈치 웹이 바닥)"), ("cover_uf", "상완 앞 덮개 (바깥면이 바닥)")]
SEATS = ["seat7_j2_flange", "seat7_jr_housing", "seat7_jr_motor", "seat7_jr_flange", "seat7_j3_housing", "seat7_j3_motor", "seat7_cover_uf"]
# 자세: [J1, J2, 팔꿈치, 전완 비틀기, 손목] + 상완 비틀기 QR  (6축 검사 자세 + 비틀기를 돌린 자세)
POSES = [("영점", [0, 0, 0, 0, 0], 0), ("영점, 비틀기 90", [0, 0, 0, 0, 0], 90), ("영점, 비틀기 -90", [0, 0, 0, 0, 0], -90),
         ("영점, 비틀기 170", [0, 0, 0, 0, 0], 170), ("수평 뻗음", [45, 90, -90, 90, 60], 0), ("수평 뻗음, 비틀기 90", [45, 90, -90, 90, 60], 90),
         ("수평 뻗음, 비틀기 -90", [45, 90, -90, 90, 60], -90), ("앞으로 뻗어 굽힘", [0, 60, 60, 0, 30], 0),
         ("앞으로 뻗어 굽힘, 비틀기 120", [0, 60, 60, 0, 30], 120), ("앞으로 뻗어 굽힘, 비틀기 -120", [0, 60, 60, 0, 30], -120),
         ("뒤로 젖힘", [180, 60, -140, 45, 120], 0)]


def vol(part, extra=()):
    out = Path(tempfile.mkdtemp()) / "c.stl"
    r = subprocess.run(["openscad", "--backend=manifold", "-D", f'PART="{part}"', *AX, *extra, "-o", str(out), str(SCAD)],
                       capture_output=True, text=True, cwd=HERE)
    if out.exists() and out.stat().st_size > 100:
        return volume_cm3(read_stl(out)) * 1000
    if "empty" in r.stderr.lower():
        return 0.0
    raise RuntimeError(r.stderr[-600:])


def clash(q, qr):
    return vol("clash_groups", ["-D", f"Q=[{','.join(map(str, q))}]", "-D", f"QR={qr}"])


def main():
    ok = True
    if "--checks" not in sys.argv:
        OUT.mkdir(parents=True, exist_ok=True)
        print("== 7축 새 부품 (출력 방향) ==")
        for name, note in PARTS:
            f = OUT / f"{name}.stl"
            subprocess.run(["openscad", "--backend=manifold", "-D", f'PART="{name}"', *AX, "-o", str(f), str(SCAD)], capture_output=True, cwd=HERE)
            tri = read_stl(f); size = tri.reshape(-1, 3).max(0) - tri.reshape(-1, 3).min(0)
            printer, ang = ab.bed_fit(tri)
            print(f"  {name:12s} {size[0]:5.0f} x {size[1]:5.0f} x {size[2]:4.0f} mm  {filament_g(tri):4.0f} g  {printer}  {note}")
    print("== 간섭 (관절 묶음끼리 겹침, 0 mm³ 이어야 정상) ==")
    with ThreadPoolExecutor(6) as ex:
        res = list(ex.map(lambda p: clash(p[1], p[2]), POSES))
    for (name, q, qr), v in zip(POSES, res):
        ok &= v < 0.01
        print(f"  {name:26s} {q} QR {qr:4d}  {'OK' if v < 0.01 else f'겹침 {v:.1f} mm³'}")
    v = vol("bolts")
    ok &= v < 0.01
    print(f"== 볼트 구멍 (볼트 몸통·머리 vs 링크) ==  {'OK' if v < 0.01 else '겹침!'} ({v:.3f} mm³)")
    print("== 접촉 (0.2 mm 밀어 넣으면 겹침 > 0) ==")
    with ThreadPoolExecutor(6) as ex:
        sv = list(ex.map(vol, SEATS))
    for s, v in zip(SEATS, sv):
        ok &= v > 1.0
        print(f"  {s:18s} {'OK' if v > 1.0 else '떠 있음!'} ({v:7.1f} mm³)")
    log = subprocess.run(["openscad", "-D", 'PART="bolt_schedule"', *AX, "-o", str(Path(tempfile.mkdtemp()) / "b.stl"), str(SCAD)],
                         capture_output=True, text=True, cwd=HERE).stderr
    print("== 7축에서 더 드는 볼트 ==")
    for n, m, l, q in re.findall(r'BOLT7\|([^|]+)\|(\d+)\|([\d.]+)\|(\d+)', log):
        print(f"  {n:26s} M{m} x {math.ceil(float(l))}  {q}개")
    print("전체:", "OK" if ok else "문제 있음")
    return ok




# ---------------------------------------------------------------------------
# 출력 판: 7축에 더 필요한 부품만 (새 상완 2개 + J3급 감속기 한 벌 + NEMA17-60 모형 모터·브레이크 한 벌 + 볼트)
# ---------------------------------------------------------------------------
S = HERE / "stl"
KIT = [  # (STL, 수량, 이름, 뒤집기)
    (OUT / "upper_rear.stl", 1, "상완 뒤", False), (OUT / "upper_front.stl", 1, "상완 앞", False), (OUT / "cover_uf.stl", 1, "상완 앞 덮개", False),
    (S / "cycloid_j3/housing.stl", 1, "J3 감속기 하우징", False), (S / "cycloid_j3/cover.stl", 1, "J3 감속기 덮개", False),
    (S / "cycloid_j3/flange.stl", 1, "J3 감속기 출력 플랜지", False), (S / "cycloid_j3/disc_a.stl", 1, "J3 원판 A", False),
    (S / "cycloid_j3/disc_b.stl", 1, "J3 원판 B", False), (S / "cycloid_j3/outer_race.stl", 2, "J3 외륜 반쪽", False),
    (S / "cycloid_j3/cam.stl", 1, "J3 편심 캠", False), (S / "cycloid_j3/insert_disc_a.stl", 1, "J3 원판 A 고리", False),
    (S / "cycloid_j3/insert_disc_b.stl", 1, "J3 원판 B 고리", False), (S / "cycloid_j3/insert_flange.stl", 1, "J3 플랜지 가운데 조각", False),
    (S / "cycloid_j3/roller.stl", 40, "J3 크로스 롤러", False),
    # 앞 엔드벨은 뒤집어서 (장착면이 바닥) — 파일럿 위로 뜬 플랜지 면에 서포트가 필요 없게 (2026-12-14 센터 지적)
    (S / "nema17_60/front_bell.stl", 1, "모터 앞 엔드벨 (뒤집음)", True), (S / "nema17_60/rear_bell.stl", 1, "모터 뒤 엔드벨", False),
    (S / "nema17_60/stator.stl", 1, "모터 고정자", False), (S / "nema17_60/rotor_cup_a.stl", 1, "회전자 컵 A", False),
    (S / "nema17_60/rotor_cup_b.stl", 1, "회전자 컵 B", False), (S / "nema17_60/magnet.stl", 1, "자석 링", False),
    (S / "nema17_60/shaft.stl", 1, "모터 축", False), (S / "nema17_60/bearing.stl", 2, "모터 베어링", False),
    (S / "nema17_60/wave_washer.stl", 1, "물결 와셔", False), (S / "nema17_60/coil_front.stl", 8, "코일 셸 앞", False),
    (S / "nema17_60/coil_rear.stl", 8, "코일 셸 뒤", False), (S / "nema17_60/bolt.stl", 4, "모터 관통 볼트", False),
    (S / "nema17_60/knob.stl", 1, "손 구동 노브", False), (S / "nema17_60/bk_flange.stl", 1, "브레이크 마찰판", False),
    (S / "nema17_60/bk_disc.stl", 1, "브레이크 디스크", False), (S / "nema17_60/bk_hub.stl", 1, "브레이크 허브", False),
    (S / "nema17_60/bk_armature.stl", 1, "브레이크 아마추어", False), (S / "nema17_60/bk_coil.stl", 1, "브레이크 코일", False),
    (S / "nema17_60/bk_field.stl", 1, "브레이크 필드 몸체", False), (S / "nema17_60/bk_spring.stl", 4, "브레이크 스프링", False),
    (S / "nema17_60/bk_plug.stl", 4, "스프링 조절 마개", False), (S / "nema17_60/bk_ring.stl", 1, "브레이크 해제 링", False),
    (S / "fasteners/bolt_m5x48.stl", 6, "M5x48 볼트", False), (S / "fasteners/bolt_m5x10.stl", 4, "M5x10 볼트", False),
    (S / "fasteners/nut_m5.stl", 10, "M5 너트", False), (S / "fasteners/bolt_m3x13.stl", 4, "M3x13 볼트", False),
    (S / "fasteners/bolt_m3x31.5.stl", 4, "M3x31.5 볼트 (브레이크 고정)", False), (S / "fasteners/bolt_m3x22.stl", 2, "M3x22 볼트 (브레이크 해제)", False),
]
BED, MARGIN, GAP = 360.0, 10.0, 4.0


def plates():
    import struct
    import numpy as np
    pd = HERE.parent / "plates" / "arm7_prusaxl"
    pd.mkdir(parents=True, exist_ok=True)
    items = []
    for f, qty, name, flip in KIT:
        t = read_stl(f).astype(float)
        if flip:
            t[..., 2] *= -1; t = t[:, ::-1]
        t = t - t.reshape(-1, 3).min(0)
        sz = t.reshape(-1, 3).max(0)
        if sz[0] < sz[1] and sz[1] <= BED - 2 * MARGIN:   # 긴 변을 x 로
            t = np.stack([t[..., 1], -t[..., 0], t[..., 2]], -1); t = t - t.reshape(-1, 3).min(0); sz = t.reshape(-1, 3).max(0)
        items += [(name, t, sz)] * qty
    items.sort(key=lambda it: (-it[2][1], -it[2][0]))
    plist, cur, x, y, rowh = [], [], MARGIN, MARGIN, 0.0
    for name, t, sz in items:      # 선반 채우기
        if x + sz[0] > BED - MARGIN:
            x = MARGIN; y += rowh + GAP; rowh = 0.0
        if y + sz[1] > BED - MARGIN:
            plist.append(cur); cur, x, y, rowh = [], MARGIN, MARGIN, 0.0
        cur.append((name, t + [x, y, 0])); x += sz[0] + GAP; rowh = max(rowh, sz[1])
    plist.append(cur)
    ok, rows = True, []
    for i, parts in enumerate(plist, 1):
        allt = np.concatenate([t for _, t in parts]); p = allt.reshape(-1, 3)
        f = pd / f"ARM7_{i}of{len(plist)}_noz0.4.stl"
        with open(f, "wb") as fh:
            fh.write(b"\0" * 80 + struct.pack("<I", len(allt)))
            for f3 in allt.astype("<f4"):
                fh.write(b"\0" * 12 + f3.tobytes() + b"\0\0")
        g = sum(filament_g(t) for _, t in parts)
        inside = p[:, :2].min() >= MARGIN - 0.01 and p[:, :2].max() <= BED - MARGIN + 0.01 and p[:, 2].max() <= BED - 2 * MARGIN
        ok &= inside and f.stat().st_size < 20e6
        names = {}
        for n, _ in parts:
            names[n] = names.get(n, 0) + 1
        rows.append((f.name, len(parts), g, names))
        print(f"  {f.name}: 부품 {len(parts)}개, 약 {g:.0f} g / {g / 12:.0f} h, {f.stat().st_size / 1e6:.1f} MB, 높이 {p[:, 2].max():.0f} mm, {'판 안' if inside else '판 넘음!'}")
    with open(pd / "목록.txt", "w", encoding="utf-8") as fh:
        fh.write("ARM-750 7축 업그레이드 — 추가 출력 부품 (Prusa XL, 노즐 0.4, PLA)\n")
        fh.write("요청: 파일 안 부품 위치·방향 그대로 (객체 분리·자동 배치 금지), 층 0.2 mm, 벽 3겹, 채움 15%\n")
        fh.write("서포트: 자동 서포트 끔. 이 판에는 서포트가 필요한 부품이 없습니다 (모터 앞 엔드벨은 뒤집어 넣음).\n")
        fh.write("        볼트·너트, 모터 베어링(끼워진 채 출력), 브레이크 스프링, 원판·톱니에는 서포트가 들어가면 안 됩니다.\n\n")
        for fn, n, g, names in rows:
            fh.write(f"{fn} (부품 {n}개, 약 {g:.0f} g)\n" + "".join(f"  - {k} x{v}\n" for k, v in names.items()) + "\n")
    return ok


if "--plates" in sys.argv:
    print("== 7축 추가 부품 판 ==")
    print("판:", "OK" if plates() else "문제 있음")


if __name__ == "__main__" and "--plates" not in sys.argv:
    sys.exit(0 if main() else 1)
