"""gripper.scad 빌드: 평행 그리퍼 + STS3215 서보 모형 — 부품 STL, 무게, 동작 범위 간섭·맞물림·볼트 검사, 그림,
arm.scad 조립 장면용 STL.

실행: python3 gripper_build.py            (전체)
      python3 gripper_build.py --checks   (검사만)
"""
import sys
from pathlib import Path

from arm_build import bed_fit
from build import filament_g, openscad, read_stl, volume_cm3

HERE = Path(__file__).parent
SCAD = HERE / "gripper.scad"
STL_DIR = HERE / "stl" / "gripper"
GRAMS_PER_HOUR = 12.0

PARTS = [  # 이름, 수량, 노즐, 메모
    ("adapter", 1, "0.4", "ISO 9409-1-31.5-4 파일럿, 그리퍼 쪽 면이 베드"),
    ("body", 1, "0.4", "서보 칸 + 랙 레일(비둘기꼬리)"),
    ("pinion", 1, "0.4", "16T 모듈 1, 서보 25T 스플라인에 끼움"),
    ("slider", 2, "0.4", "랙 + 손가락 자리, 두 개가 같은 부품"),
    ("finger", 2, "0.4", "패드 미끄럼 방지 홈"),
    ("finger_long", 2, "0.4", "긴 손가락 (패드 45 mm, V홈) — 옆으로 눕혀 출력, 기존 손가락과 바꿔 끼움"),
    ("case_bottom", 1, "0.4", "서보 아래 덮개 (엔코더 칩 자리)"),
    ("case_mid", 1, "0.4", "서보 가운데 틀 + 기어 판, 기어 판이 베드"),
    ("case_top", 1, "0.4", "서보 위 덮개 (M2.5 암나사)"),
    ("case_screw", 4, "0.4", "M2.5 x 32"),
    ("idler_pin", 1, "0.4", ""),
    ("motor_cap", 1, "0.4", "브러시·단자"),
    ("motor_can", 1, "0.4", "캔 + 자석 심"),
    ("motor_rotor", 1, "0.4", "코어리스 권선 바구니 + 정류자 + 축"),
    ("motor_pinion", 1, "0.4", "9T 모듈 0.8"),
    ("idler", 1, "0.4", "22T + 9T 모듈 0.8"),
    ("output", 1, "0.4", "22T + 25T 스플라인 + M3 암나사"),
    ("encoder_chip", 1, "0.4", "자기 엔코더 IC 형상"),
]
SERVO_BODIES = ["case_bottom", "case_mid", "case_top", "case_screws", "idler_pin", "motor_cap", "motor_can",
                "motor_rotor", "motor_pinion", "idler", "output", "encoder_chip"]
SERVO_MOVING = ["motor_rotor", "motor_pinion", "idler", "output"]
TMS = [0, 9, 18, 36, 100, 250]   # 모터 각도 (피니언 이 피치 36°의 안쪽 포함)
GRIP_BODIES = ["adapter", "body", "servo_case", "servo_output", "pinion", "slider_a", "slider_b", "finger_a", "finger_b"]
GRIP_MOVING = ["servo_output", "pinion", "slider_a", "slider_b", "finger_a", "finger_b"]
GAPS = [0, 3.3, 12.5, 30, 50]


def overlap(part, extra=()):
    tmp = STL_DIR / "_check.stl"
    tmp.unlink(missing_ok=True)
    code, log = openscad(part, tmp, extra, scad=SCAD)
    if tmp.exists() and tmp.stat().st_size > 0:
        vol = volume_cm3(read_stl(tmp)) * 1000
        tmp.unlink()
        return vol
    if "empty" in log.lower():
        return 0.0
    raise RuntimeError(f"{part} {extra} 실행 오류\n{log}")


def run_checks():
    ok = True
    bad = [f"모터 {tm}° {b} {v:.2f}" for tm in TMS for b in (SERVO_BODIES if tm == 0 else SERVO_MOVING)
           if (v := overlap("servo_clash", ["-D", f"TM={tm}", "-D", f'BODY="{b}"'])) >= 0.01]
    ok &= not bad
    print(f"== 서보 속 간섭 (모터 {len(TMS)}개 각도) ==  " + ("OK" if not bad else "겹침! " + "; ".join(bad)))
    tight = min(overlap("servo_tight", ["-D", f"TM={tm}"]) for tm in TMS[:3])
    ok &= tight > 0.05
    print(f"== 서보 기어 맞물림 (모터 피니언 이 두께 감소+0.05 mm 키우면 닿음) ==  {'OK' if tight > 0.05 else '헐거움!'}  ({tight:.3f} mm³)")

    bad = [f"틈 {g} {b} {v:.2f}" for g in GAPS for b in (GRIP_BODIES if g == 30 else GRIP_MOVING)
           if (v := overlap("grip_clash", ["-D", f"GAP={g}", "-D", f'BODY="{b}"'])) >= 0.01]
    ok &= not bad
    print(f"== 그리퍼 간섭 (손가락 사이 {GAPS} mm) ==  " + ("OK" if not bad else "겹침! " + "; ".join(bad)))
    tight = min(overlap("grip_tight", ["-D", f"GAP={g}"]) for g in (0, 3.3, 30))
    ok &= tight > 1.0
    print(f"== 피니언·랙 맞물림 (피니언 이 두께 감소+0.1 mm 키우면 닿음) ==  {'OK' if tight > 1.0 else '헐거움!'}  ({tight:.1f} mm³)")
    v = max(overlap("bolts", ["-D", f"GAP={g}"]) for g in (0, 50))
    ok &= v < 0.01
    print(f"== 볼트 몸통 vs 부품 ==  {'OK' if v < 0.01 else '문제!'}  ({v:.3f} mm³)")
    return ok


def main():
    STL_DIR.mkdir(parents=True, exist_ok=True)
    if "--checks" not in sys.argv:
        print("== 부품 STL (출력 방향) ==")
        tot = {"0.4": 0.0, "0.25": 0.0}
        for name, qty, nozzle, note in PARTS:
            out = STL_DIR / f"{name}.stl"
            code, log = openscad(name, out, scad=SCAD)
            if code != 0 or not out.exists():
                print(f"  {name}: 실패\n{log}")
                sys.exit(1)
            tri = read_stl(out)
            size = tri.reshape(-1, 3).max(0) - tri.reshape(-1, 3).min(0)
            g = filament_g(tri)
            tot[nozzle] += g * qty
            print(f"  {name:12s} x{qty}  {size[0]:5.1f} x {size[1]:5.1f} x {size[2]:5.1f} mm  {g:5.1f} g  노즐 {nozzle:4s} "
                  f"{bed_fit(tri)[0]:11s} {note}")
        print(f"  합계 {sum(tot.values()):.0f} g (노즐 0.4: {tot['0.4']:.0f} g, 0.25: {tot['0.25']:.0f} g), "
              f"약 {sum(tot.values()) / GRAMS_PER_HOUR:.1f} 시간")
        for part in ("asm_gripper", "asm_g_frame", "asm_g_servo", "asm_g_move", "asm_g_body"):   # asm_g_body: 빠른 교체 결합부용 (어댑터 없이)   # arm.scad 조립 장면·검사용 (손가락 사이 30)
            openscad(part, STL_DIR / f"{part}.stl", ["-D", "GAP=30"], scad=SCAD)
    ok = run_checks()
    if "--checks" not in sys.argv:
        views = (("gripper_open", "assembly", ["-D", "GAP=40", "--camera=0,0,0,62,0,30,0"]),
                 ("gripper_closed", "assembly", ["-D", "GAP=0", "--camera=0,0,0,62,0,210,0"]),
                 ("servo_exploded", "exploded_servo", ["--camera=0,0,0,70,0,30,0"]),
                 ("servo_section", "servo_section", ["--camera=0,0,0,80,0,0,0"]))
        for name, part, opts in views:
            code, _ = openscad(part, HERE / f"{name}.png", ["--imgsize=1400,1100", "--projection=p", "--colorscheme=Tomorrow",
                                                             "--viewall", "--autocenter", *opts], scad=SCAD)
            print(f"  그림: {name}.png {'OK' if code == 0 else '실패'}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
