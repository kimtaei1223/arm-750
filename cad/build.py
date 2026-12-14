"""프린팅 스테퍼 모터 빌드 (motor_core.scad + 모터별 nema*.scad): 부품 STL, 크기·무게, 간섭 검사, 렌더 이미지.
이 파일의 openscad / read_stl / volume_cm3 / filament_g 는 다른 빌드 스크립트도 쓴다.

실행: python3 build.py                        (모터 5종 전체)
      python3 build.py nema17_40 nema23_56    (고른 모터만)
      python3 build.py --checks               (간섭 검사만)
"""
import struct
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
SCAD = HERE / "nema23_76.scad"
PLA = 1.24          # g/cm^3
FILL = 0.45         # 벽+채움 유효 밀도 비율 (mockup.py 와 같은 가정)

# 모터: (쓰는 관절, 노즐 — 2026-11-30 부터 NEMA17 도 치를 굵혀 0.4)
MOTORS = {
    "nema23_76": ("J2", "0.4"),
    "nema23_56": ("J1", "0.4"),
    "nema17_60": ("J3", "0.4"),
    "nema17_40": ("J4·J5", "0.4"),
    "nema17_34": ("J6", "0.4"),
}
# 부품 이름, 모터 1대당 수량, 메모
PARTS = [
    ("front_bell", 1, "장착 암나사 + 관통 볼트 암나사"),
    ("rear_bell", 1, ""),
    ("stator", 1, "고정자 치"),
    ("rotor_cup_a", 1, "회전자 치"),
    ("rotor_cup_b", 1, "컵 A와 치가 반 피치 어긋남"),
    ("magnet", 1, ""),
    ("shaft", 1, "D컷 면을 바닥으로 눕혀 출력"),
    ("bearing", 2, "프린트 인 플레이스 + 끊는 탭 3개 — 출력 후 축 구멍에 렌치를 끼워 비틀어 끊고 돌려 풀어 줌"),
    ("wave_washer", 1, ""),
    ("coil_front", 8, "구리색 권장"),
    ("coil_rear", 8, "구리색 권장"),
    ("bolt", 4, "관통 볼트, 머리를 바닥에 세워 출력 (브림 권장)"),
    ("hand_drive", 1, "크랭크(NEMA23) / 노브(NEMA17), 모형 전용"),
    # 자세 유지 브레이크 (BRAKE = 1 인 모터만, 검사·토크 계산은 brake_build.py)
    ("bk_flange", 1, "브레이크 마찰판 + 기둥, 마찰면이 위"),
    ("bk_disc", 1, "브레이크 디스크 (양면 마찰)"),
    ("bk_hub", 1, "브레이크 허브 (육각, 축 D컷)"),
    ("bk_armature", 1, "아마추어, 마찰면이 바닥"),
    ("bk_coil", 1, "브레이크 코일 형상, 구리색 권장"),
    ("bk_field", 1, "필드 몸체, 앞면이 바닥"),
    ("bk_spring", 4, "압축 스프링 (사각 소선), 세워 출력"),
    ("bk_plug", 4, "스프링 조절 마개"),
    ("bk_ring", 1, "수동 해제 링, 경사로가 위"),
]
CHECKS = ["check_air_gap", "check_rotor_stator", "check_coil_stator", "check_coil_coil", "check_coil_bells",
          "check_coil_rotor", "check_bolt_parts", "check_shaft_parts", "check_bearing_rings",
          "check_bearing_seats", "check_crank_rear"]


def openscad(part, out, extra=(), scad=SCAD):
    cmd = ["openscad", "--backend=manifold", "-D", f'PART="{part}"', "-o", str(out), *extra, str(scad)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def read_stl(path):
    data = path.read_bytes()
    if data[:5] == b"solid" and b"facet" in data[:300]:
        v = [list(map(float, l.split()[1:4])) for l in data.decode().splitlines() if l.strip().startswith("vertex")]
        tri = np.array(v).reshape(-1, 3, 3)
    else:
        n = struct.unpack("<I", data[80:84])[0]
        rec = np.frombuffer(data[84:84 + n * 50], dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))
        tri = rec["v"].reshape(-1, 3, 3).astype(float)
    return tri


def volume_cm3(tri):
    return abs(np.einsum("ij,ij->i", tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum()) / 6 / 1000


def area_cm2(tri):
    return np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1).sum() / 2 / 100


SHELL = 0.12        # 벽 3겹(0.4 mm) + 위아래 면 [cm]
INFILL = 0.15


def filament_g(tri):
    """슬라이서 기본값(벽 3겹, 채움 15%) 기준 필라멘트 무게: 겉면에서 SHELL 두께는 꽉 차게, 나머지 속은 INFILL."""
    vol, shell = volume_cm3(tri), area_cm2(tri) * SHELL
    return PLA * (min(vol, shell) + INFILL * max(0.0, vol - shell))


def motor_val(motor, key):
    """모터 파일의 마지막 대입값 (motor_core.scad 다음에 nema*.scad 가 다시 정한 값)"""
    import re
    src = (HERE / "motor_core.scad").read_text() + (HERE / f"{motor}.scad").read_text()
    return float(re.findall(rf"(?<!\w){key} = ([\d.]+);", src)[-1])


def hand_drive_part(motor):
    return "crank" if motor_val(motor, "CRANK_R") > 0 else "knob" if motor_val(motor, "KNOB_D") > 0 else None


def run_checks(motor):
    """교집합 형상의 부피가 0이면 통과. 면끼리 맞닿기만 한 경우(부피 0)는 설계상 접촉이라 통과로 본다."""
    ok = True
    bad = []
    for c in CHECKS:
        out = HERE / "stl" / f"_{c}.stl"
        out.unlink(missing_ok=True)
        code, log = openscad(c, out, scad=HERE / f"{motor}.scad")
        if out.exists() and out.stat().st_size > 0:
            vol = volume_cm3(read_stl(out)) * 1000
            out.unlink()
        elif "empty" in log.lower():
            vol = 0.0
        else:
            print(f"  {c:22s} 실행 오류\n{log}")
            ok = False
            continue
        if vol >= 0.01:
            bad.append(f"{c} {vol:.3f} mm³")
    ok &= not bad
    print(f"  간섭 검사 {len(CHECKS)}종: " + ("OK" if not bad else "겹침! " + "; ".join(bad)))
    return ok


def build_motor(motor, checks_only):
    scad = HERE / f"{motor}.scad"
    joint, nozzle = MOTORS[motor]
    print(f"\n######## {motor.upper().replace('_', '-')} ({joint}, 노즐 {nozzle}) ########")
    if not checks_only:
        d = HERE / "stl" / motor
        d.mkdir(parents=True, exist_ok=True)
        for old in d.glob("*.stl"):
            old.unlink()
        total_g = 0.0
        hd = hand_drive_part(motor)
        brake = motor_val(motor, "BRAKE") > 0
        parts = [p for p in PARTS if brake or not p[0].startswith("bk_")]
        for name, qty, note in parts:
            if name == "hand_drive":
                if hd is None:
                    print(f"  {'(손 구동 없음)':12s}       툴 플랜지로 손 구동")
                    continue
                name = hd
            out = d / f"{name}.stl"
            code, log = openscad(name, out, scad=scad)
            if code != 0 or not out.exists():
                print(f"  {name}: 실패\n{log}")
                sys.exit(1)
            tri = read_stl(out)
            size = tri.reshape(-1, 3).max(0) - tri.reshape(-1, 3).min(0)
            g = filament_g(tri)
            total_g += g * qty
            print(f"  {name:12s} x{qty:<2d} {size[0]:6.1f} x {size[1]:6.1f} x {size[2]:6.1f} mm  {g:6.1f} g  {note}")
        print(f"  모터 1대 {total_g:.0f} g, 부품 {sum(q for n, q, _ in parts if n != 'hand_drive' or hd)}개"
              + (" (자세 유지 브레이크 포함)" if brake else ""))
    ok = run_checks(motor)
    if not checks_only:
        for view, opts in (("section", ["--render", "--imgsize=1600,1100", "--camera=0,0,0,62,0,25,0", "--viewall", "--autocenter"]),
                           ("exploded", ["--imgsize=1600,1300", "--camera=40,0,60,70,0,30,0", "--viewall", "--autocenter"])):
            code, log = openscad(view, HERE / f"{motor}_{view}.png", [*opts, "--colorscheme=Tomorrow"], scad=scad)
        print(f"  그림: {motor}_section.png, {motor}_exploded.png")
    return ok


def main():
    checks_only = "--checks" in sys.argv
    picked = [a for a in sys.argv[1:] if not a.startswith("--")] or list(MOTORS)
    ok = all([build_motor(m, checks_only) for m in picked])
    print("\n전체:", "통과" if ok else "실패 있음")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
