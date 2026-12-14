"""출력 볼트·너트 빌드 (fasteners.scad): 전체 체결 목록, 종류별 STL, 나사 맞물림 검사, 체결부 강도.

볼트 목록은 설계 파일에서 모은다:
  - 팔 구조·감속기·손목: arm.scad bolt_schedule (arm_build.bolt_schedule)
  - 그리퍼: 아래 GRIPPER (gripper.scad 치수에서 계산한 길이)
  - 자세 유지 브레이크: motor_core.scad 가 내보내는 길이 (brake_build.echo) — 고정 볼트는 후면 엔드벨 암나사, 해제 볼트는 아마추어 암나사
  모터 안 관통 볼트(M4·M2.5), 서보 케이스 나사(M2), 클램프 M8 은 각 설계에 이미 들어 있다.

실행: python3 fasteners_build.py            (전체)
      python3 fasteners_build.py --checks   (검사만)
"""
import math
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import mockup  # noqa: E402
import sizing  # noqa: E402
from arm_build import bolt_schedule  # noqa: E402
from build import filament_g, openscad, read_stl, volume_cm3  # noqa: E402

HERE = Path(__file__).parent
SCAD = HERE / "fasteners.scad"
STL_DIR = HERE / "stl" / "fasteners"
GRAMS_PER_HOUR = 12.0

# 그리퍼 체결 (이름, M, 길이, 개수, 너트 수) — gripper.scad 치수로 계산
#   어댑터-캐리어: 머리 아랫면 z 2.7 ~ 캐리어 암나사 7 mm  -> 2.7 + 7 = 9.7
#   어댑터-본체:   머리 아랫면 z 4.8 ~ 본체 너트(z 11..13.6) 지나 0.5  -> 9.3
#   손가락:       머리 아랫면 z 52.1 ~ 슬라이더 아래 너트(z 43.3..45.9), 서보 윗면(43) 위에서 멈춤 -> 8.5
#   서보 장착:     머리 아랫면 y 17.7 ~ 서보 케이스 암나사 5 mm -> 10
#   피니언 가운데: 머리 아랫면 z 48.3 ~ 출력축 암나사 4 mm -> 5
GRIPPER = [("그리퍼 어댑터-툴 플랜지", 5, 9.7, 4, 0), ("그리퍼 어댑터-본체", 3, 9.3, 4, 4),
           ("그리퍼 손가락", 3, 8.5, 4, 4), ("그리퍼 서보 장착", 3, 10, 4, 0), ("그리퍼 피니언", 3, 5, 1, 0)]
# 팔 쪽에서 너트를 쓰는 체결 (나머지는 모터 엔드벨·J6 하우징 암나사로)
NUT_USES = ("감속기 고정", "출력", "상판-스커트")
PLA_Z_ALLOW = 15e6     # 세워 출력한 볼트의 층 방향 인장 허용응력 [Pa] (PLA 층간 강도 약 30 MPa 의 절반)
MU = 0.3               # PLA-PLA 마찰계수
# 마찰로 토크를 전하는 체결면: (관절, 이름, PCD [mm], 볼트 수, M)
JOINTS = [("J1", "J1 출력-터렛", 122, 8, 5), ("J1", "J1 감속기 고정", 148, 8, 5),
          ("J2", "J2 출력-상완", 92, 6, 5), ("J2", "J2 감속기 고정", 118, 6, 5),
          ("J3", "J3 출력-전완 뒤", 52, 4, 5), ("J3", "J3 감속기 고정", 78, 6, 5),
          ("J4", "J4·J5 출력", 52, 4, 5), ("J4", "J4·J5 감속기 고정", 78, 6, 5),
          ("J6", "J6 하우징", 60, 4, 5)]


BRAKE_MOTORS = {"nema23_76": ("J2", 1), "nema17_60": ("J3", 1), "nema17_40": ("J4·J5", 2)}   # 브레이크 모터, 대수


def schedule():
    """[(용도, M, 길이(0.5 올림), 개수, 너트 수)]"""
    from brake_build import echo
    rows = []
    for name, m, length, n in bolt_schedule():
        nuts = n if any(k in name for k in NUT_USES) else 0
        rows.append((name, m, math.ceil(length * 2) / 2, n, nuts))
    for motor, (j, units) in BRAKE_MOTORS.items():
        for name, m, length, n in echo(motor)[1]:
            rows.append((f"{name} ({j})", m, math.ceil(length * 2) / 2, n * units, 0))
    return rows + [(n, m, math.ceil(l * 2) / 2, q, nu) for n, m, l, q, nu in GRIPPER]


def kinds(rows):
    bolts, nuts = defaultdict(int), defaultdict(int)
    for _, m, length, n, nu in rows:
        bolts[(m, length)] += n
        nuts[m] += nu
    return dict(sorted(bolts.items())), dict(sorted(nuts.items()))


def stress_area(m):
    pitch = {3: 0.7, 5: 0.8}[m]
    return math.pi / 4 * (m - 0.9382 * pitch) ** 2 * 1e-6


def joint_torques():
    """관절별 (모형 손 구동 최악 토크, 실구동 완전 프린팅안 토크) [Nm]"""
    real_masses = list(sizing.MASSES)
    mock = {r[0]: r[3] for r in mockup.hand_drive_table()}   # hand_drive_table 은 MASSES 를 모형 값으로 바꾼다
    sizing.MASSES[:] = real_masses
    sizing.JOINTS.update(sizing.FULL_PRINT_JOINTS)
    loads = sizing.joint_loads()
    real = {}
    for j, (tau, inertia) in loads.items():
        _, _, _, vel, t_acc = sizing.JOINTS[j]
        real[j] = tau + inertia * math.radians(vel) / t_acc
    return mock, real


def strength_report():
    mock, real = joint_torques()
    print("\n== 체결부 강도 (토크를 볼트 조임 마찰로 전달, μ=0.3) ==")
    print(f"  볼트 1개 허용 인장력: M5 {PLA_Z_ALLOW * stress_area(5):.0f} N, M3 {PLA_Z_ALLOW * stress_area(3):.0f} N "
          f"(세워 출력, 층 방향 {PLA_Z_ALLOW / 1e6:.0f} MPa)")
    worst = []
    for j, name, pcd, n, m in JOINTS:
        cap = PLA_Z_ALLOW * stress_area(m)
        need = [t / (MU * pcd / 2000 * n) for t in (mock[j], real[j])]
        flag = lambda f: "OK" if f <= cap else "부족"  # noqa: E731
        print(f"  {name:14s} PCD {pcd:3d} x{n}: 모형 {mock[j]:5.2f} Nm -> 볼트당 {need[0]:4.0f} N {flag(need[0])} | "
              f"실구동 {real[j]:5.2f} Nm -> {need[1]:4.0f} N {flag(need[1])}")
        if need[1] > cap:
            worst.append(name)
    return worst


def overlap(part, extra):
    tmp = STL_DIR / "_check.stl"
    tmp.unlink(missing_ok=True)
    code, log = openscad(part, tmp, extra, scad=SCAD)
    if tmp.exists() and tmp.stat().st_size > 0:
        vol = volume_cm3(read_stl(tmp)) * 1000
        tmp.unlink()
        return vol
    return 0.0 if "empty" in log.lower() else float("nan")


def main():
    STL_DIR.mkdir(parents=True, exist_ok=True)
    rows = schedule()
    bolts, nuts = kinds(rows)
    print("== 체결 목록 ==")
    for name, m, length, n, nu in rows:
        print(f"  {name:22s} M{m} x {length:<5g} {n:2d}개" + (f"  + 너트 {nu}" if nu else ""))
    ok = True
    print("\n== 나사 맞물림 (볼트에 너트를 끼운 상태 겹침 0 / 너트를 반 바퀴 틀면 겹침 > 0) ==")
    for (m, length) in bolts:
        good = overlap("fit", ["-D", f"M={m}", "-D", f"LEN={length}"])
        bad = overlap("fit_wrong", ["-D", f"M={m}", "-D", f"LEN={length}"])
        ok &= good < 0.01 and bad > 0.1
        print(f"  M{m} x {length:<5g}: 맞물림 {good:.3f} mm³, 틀어 끼움 {bad:.1f} mm³ -> {'OK' if good < 0.01 and bad > 0.1 else '문제!'}")
    if "--checks" not in sys.argv:
        print("\n== 종류별 STL ==")
        total = {3: 0.0, 5: 0.0}
        for (m, length), n in bolts.items():
            out = STL_DIR / f"bolt_m{m}x{length:g}.stl"
            openscad("bolt", out, ["-D", f"M={m}", "-D", f"LEN={length}"], scad=SCAD)
            g = filament_g(read_stl(out))
            total[m] += g * n
            print(f"  {out.name:18s} x{n:2d}  {g:4.1f} g   노즐 0.4")
        for m, n in nuts.items():
            out = STL_DIR / f"nut_m{m}.stl"
            openscad("nut", out, ["-D", f"M={m}"], scad=SCAD)
            g = filament_g(read_stl(out))
            total[m] += g * n
            print(f"  {out.name:18s} x{n:2d}  {g:4.1f} g   노즐 0.4")
        with (STL_DIR / "fasteners.csv").open("w", encoding="utf-8") as f:   # mockup.py 가 부품 목록으로 읽는다
            f.write("stl,m,len,qty\n")
            for (m, length), n in bolts.items():
                f.write(f"bolt_m{m}x{length:g},{m},{length:g},{n}\n")
            for m, n in nuts.items():
                f.write(f"nut_m{m},{m},0,{n}\n")
        print(f"  합계 볼트 {sum(bolts.values())}개 + 너트 {sum(nuts.values())}개, {sum(total.values()):.0f} g "
              f"(M5 {total[5]:.0f} g, M3 {total[3]:.0f} g), 약 {sum(total.values()) / GRAMS_PER_HOUR:.1f} 시간")
    if "--checks" not in sys.argv:   # 노즐이 다르니 M5 / M3 을 따로 판 STL 로 묶는다
        import plate_pack
        print("\n== 판 STL ==")
        for m in (5, 3):
            meshes = [(f"bolt_m{m}x{length:g}", read_stl(STL_DIR / f"bolt_m{m}x{length:g}.stl"))
                      for (mm, length), n in bolts.items() if mm == m for _ in range(n)]
            meshes += [(f"nut_m{m}", read_stl(STL_DIR / f"nut_m{m}.stl"))] * nuts.get(m, 0)
            plate_pack.merge_plates(meshes, "Prusa MK4", f"fasteners_m{m}")
    weak = strength_report()
    if weak:
        print("  -> 실구동 토크에서 부족: " + ", ".join(weak) + " (모형 손 구동은 통과)")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
