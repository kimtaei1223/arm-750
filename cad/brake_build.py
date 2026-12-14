"""자세 유지 브레이크 검사·계산 (motor_core.scad 의 BRAKE = 1 모터: J2 NEMA23-76, J3 NEMA17-60, J4·J5 NEMA17-40).
부품 STL 은 build.py 가 모터 부품과 함께 만든다. 여기서는
  1) 스프링 강성·힘, 유지 토크 vs 필요 토크 (mockup.hand_drive_table), 해제 링 돌리는 힘, 스프링 응력
  2) 간섭 (부품 하나 vs 나머지, 잠금·해제 두 상태), 힘을 전하는 면의 접촉, 양성 대조
  3) 팔 외곽(arm.scad 모터 배열의 브레이크 길이)과 SCAD 값 일치

실행: python3 brake_build.py            (전체)
      python3 brake_build.py --calc     (계산만)
      python3 brake_build.py nema17_60  (고른 모터만 검사)
"""
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import mockup  # noqa: E402
import sizing  # noqa: E402
from build import openscad, read_stl, volume_cm3  # noqa: E402

HERE = Path(__file__).parent
TMP = HERE / "stl" / "_bk_check.stl"
BRAKED = {"nema23_76": ("J2", "M23_76"), "nema17_60": ("J3", "M17_60"), "nema17_40": ("J4", "M17_40")}   # J5 = J4 와 같은 모터
G_PLA = 1200.0        # 출력 PLA 전단 탄성계수 [MPa]
MU = mockup.MU_PLA    # 0.3
TAU_HOLD, TAU_REL = 12.0, 25.0   # 스프링 소선 전단응력 한계 [MPa]: 계속 걸리는 잠금(크리프) / 잠깐인 해제
# 직사각형 단면 비틀림 계수 (긴 변/짧은 변, α: τ=T/(α h t²), β: J=β h t³)
RECT = [(1.0, .208, .141), (1.2, .219, .166), (1.5, .231, .196), (2.0, .246, .229), (2.5, .258, .249), (3.0, .267, .263)]
BODIES = ["bk_flange", "bk_disc", "bk_hub", "bk_armature", "bk_coil", "bk_field", "bk_plugs", "bk_springs",
          "bk_ring", "bk_rel_bolts", "bk_screws", "rear_bell", "shaft"]
SEATS = ["bk_seat_arm_disc", "bk_seat_disc_flange", "bk_seat_spring_arm", "bk_seat_spring_plug",
         "bk_seat_ring_field", "bk_seat_head_ramp"]


def params(motor):
    """모터 파일의 마지막 대입값 (motor_core.scad + nema*.scad)"""
    src = (HERE / "motor_core.scad").read_text() + (HERE / f"{motor}.scad").read_text()
    out = {}
    for k in ("W", "BK_SPR", "BK_PRELOAD", "BK_DISC_R", "BK_FACE_R1", "BK_REL", "BK_RAMP", "BK_RAMP_A", "BK_CLR",
              "BK_BOSS_R", "BK_PLUG", "BK_ROT"):
        v = re.findall(rf"(?<![\w]){k}\s*=\s*([^;]+);", src)[-1]
        out[k] = eval(v.replace("[", "(").replace("]", ")"))
    return out


def echo(motor):
    code, log = openscad("brake_schedule", TMP, scad=HERE / f"{motor}.scad")
    info = re.search(r'"BKINFO", ([^\n]+)', log).group(1).split(", ")
    bolts = [(n, int(m), float(ln), int(q)) for n, m, ln, q in re.findall(r'"BKBOLT", "([^"]+)", (\d+), ([\d.]+), (\d+)', log)]
    return dict(zip(("len", "plug_rec", "spr_free", "spr_inst", "lift", "hd_z"), map(float, info))), bolts


def rect_coef(r):
    for (r0, a0, b0), (r1, a1, b1) in zip(RECT, RECT[1:]):
        if r0 <= r <= r1:
            f = (r - r0) / (r1 - r0)
            return a0 + f * (a1 - a0), b0 + f * (b1 - b0)
    return RECT[-1][1:]


def spring(spr):
    """사각 소선 압축 스프링: 강성 [N/mm] 과 힘 -> 최대 전단응력 [MPa] 함수"""
    od, ar, bz, n, _ = spr
    D = od - ar
    R = D / 2
    h, t = max(ar, bz), min(ar, bz)
    al, be = rect_coef(h / t)
    k = G_PLA * be * h * t ** 3 / (R ** 2 * 2 * math.pi * R * n)
    C = D / t
    wahl = (4 * C - 1) / (4 * C - 4) + 0.615 / C
    return k, lambda F: F * R / (al * h * t * t) * wahl


def r_eff(r1, r2):
    return 2 / 3 * (r2 ** 3 - r1 ** 3) / (r2 ** 2 - r1 ** 2)


def calc():
    real_masses = list(sizing.MASSES)
    need = {r[0]: r for r in mockup.hand_drive_table()}
    sizing.MASSES[:] = real_masses   # hand_drive_table 은 MASSES 를 모형 값으로 바꾼다 — 다른 계산을 위해 되돌린다
    ok = True
    print("== 브레이크 힘·토크 (스프링 4개, 마찰면 2개, μ=0.3) ==")
    for motor, (j, _) in BRAKED.items():
        p = params(motor)
        info, _ = echo(motor)
        k, tau = spring(p["BK_SPR"])
        f1 = k * p["BK_PRELOAD"]
        f_rel = k * (p["BK_PRELOAD"] + info["lift"])
        re_ = r_eff(p["BK_FACE_R1"], p["BK_DISC_R"])
        t_hold = 2 * MU * 4 * f1 * re_ / 1000                       # [Nm]
        t_need = need[j][5] / 1000                                    # 모형 자세 유지에 필요한 모터 축 토크 (안전율 2 포함)
        # 해제 링: 볼트 머리 2개가 경사로를 올라탄다 + 링 아랫면이 몸체 위에서 미끄러진다
        r_st = p["BK_REL"][1]
        tan_a = p["BK_RAMP"] / (math.radians(p["BK_RAMP_A"]) * r_st)
        F = 4 * f_rel
        t_ring = (F * r_st * (tan_a + MU) / (1 - MU * tan_a) + MU * F * (p["BK_BOSS_R"] + p["W"] / 2 - 1) / 2) / 1000
        finger = t_ring / ((p["W"] / 2 - 1) / 1000)
        # 손 구동 손잡이 토크: 중력 토크를 감속기로 들어 올리는 몫 + 실제 브레이크 토크
        _, _, ratio, t_out, *_ = need[j]
        t_turn = t_out / (ratio * mockup.ETA_FWD) + t_hold
        kd = mockup.KNOB_DIAMETER[mockup.JOINT_MOTOR[j][:6]]
        good = t_hold >= t_need and tau(f1) <= TAU_HOLD and tau(f_rel) <= TAU_REL and info["plug_rec"] > 0.3
        ok &= good
        jj = "J4·J5" if j == "J4" else j
        print(f"  {jj:5s} {motor:9s} 스프링 k {k:4.2f} N/mm, 압축 {p['BK_PRELOAD']:.2f} mm -> 1개 {f1:4.2f} N (합 {4 * f1:5.1f} N), "
              f"마찰 반지름 {re_:4.1f} mm")
        print(f"        유지 토크 {t_hold * 1000:6.1f} mNm  vs 필요 {t_need * 1000:6.1f} mNm  -> {'OK' if t_hold >= t_need else '부족!'}"
              f" | 소선 응력 잠금 {tau(f1):4.1f} MPa (≤{TAU_HOLD:.0f}), 해제 {tau(f_rel):4.1f} MPa (≤{TAU_REL:.0f})")
        print(f"        해제 링 {t_ring:4.2f} Nm = 링 가장자리에서 {finger:4.1f} N | 손 구동(잠금) {t_turn * 1000:5.0f} mNm = "
              f"손잡이에서 {t_turn / (kd / 2):4.1f} N | 마개 1바퀴 = 스프링 1개 {k * p['BK_PLUG'][1]:4.2f} N, "
              f"마개 들어간 깊이 {info['plug_rec']:.2f} mm")
    return ok


def overlap(part, motor, extra=()):
    TMP.unlink(missing_ok=True)
    code, log = openscad(part, TMP, extra, scad=HERE / f"{motor}.scad")
    if TMP.exists() and TMP.stat().st_size > 0:
        vol = volume_cm3(read_stl(TMP)) * 1000
        TMP.unlink()
        return vol
    if "empty" in log.lower():
        return 0.0
    raise RuntimeError(f"{motor} {part} {extra} 실행 오류\n{log}")


def checks():
    ok = True
    arm = (HERE / "arm.scad").read_text()
    picked = [a for a in sys.argv[1:] if not a.startswith("--")] or list(BRAKED)
    for motor, (j, arr) in BRAKED.items():
        if motor not in picked:
            continue
        print(f"\n== {motor.upper().replace('_', '-')} ({'J4·J5' if j == 'J4' else j}) ==")
        bad = [f"{'해제' if st else '잠금'} {b} {v:.2f}" for st in (0, 1) for b in BODIES
               if (v := overlap("bk_clash", motor, ["-D", f'BK_BODY="{b}"', "-D", f"BK_STATE={st}"])) >= 0.01]
        ok &= not bad
        print(f"  간섭 (부품 {len(BODIES)}개 x 잠금·해제): " + ("OK" if not bad else "겹침! " + "; ".join(bad)))
        loose = [(s, v) for s in SEATS if (v := overlap(s, motor)) <= 0.05]
        ok &= not loose
        print(f"  힘 전달 면 접촉 {len(SEATS)}곳 (0.1 mm 밀면 겹침): " + ("OK" if not loose else "떠 있음! " + str(loose)))
        v = overlap("bk_clash", motor, ["-D", 'BK_BODY="bk_armature"', "-D", "BK_STATE=1", "-D", "BK_AG=0.6"])
        ok &= v > 0.5
        print(f"  양성 대조 (아마추어-몸체 틈 0.6 < 들림 0.9 -> 해제 때 부딪혀야 함): {v:.1f} mm³ -> {'검출 OK' if v > 0.5 else '못 잡음!'}")
        info, _ = echo(motor)
        m = re.search(rf"^{arr}\s*=\s*\[([^\]]+)\]", arm, re.M)
        arm_len = float(m.group(1).split(",")[9]) if m and len(m.group(1).split(",")) > 9 else None
        same = arm_len is not None and abs(arm_len - info["len"]) < 0.05
        ok &= same
        print(f"  브레이크 길이 {info['len']:.1f} mm, arm.scad {arr}[9] = {arm_len} -> {'일치' if same else '다름!'}")
    return ok


def figures():
    """반단면 (잠금 / 해제) 과 분해도 — 부품마다 색"""
    for motor in BRAKED:
        scad = HERE / f"{motor}.scad"
        views = [(f"brake_{motor}_locked", "brake_section", ["-D", "BK_STATE=0", "--render", "--camera=0,0,0,75,0,20,0"]),
                 (f"brake_{motor}_released", "brake_section", ["-D", "BK_STATE=1", "--render", "--camera=0,0,0,75,0,20,0"]),
                 (f"brake_{motor}_exploded", "brake_exploded", ["--camera=0,0,0,70,0,30,0"])]
        for name, part, opts in views:
            code, _ = openscad(part, HERE / f"{name}.png", ["--imgsize=1400,1100", "--viewall", "--autocenter",
                                                            "--colorscheme=Tomorrow", *opts], scad=scad)
            print(f"  그림: {name}.png {'OK' if code == 0 else '실패'}")


def main():
    ok = calc()
    if "--calc" not in sys.argv:
        ok &= checks()
        figures()
    print("\n전체:", "통과" if ok else "실패 있음")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
