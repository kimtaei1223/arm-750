"""사이클로이드 감속기 빌드 (cycloid_core.scad + 관절별 cycloid_j*.scad).

관절마다: 치형 확인, 부품 STL, 무게·출력 시간, 출력 핀 강도, 맞물림·간섭·접속 규격 검사, 단면도·분해도,
          arm.scad 조립 장면용 STL(asm_*).
치형 시험편: J2·J3 시험편 부품 STL, 시험편 검사, 시험편을 판 STL 로 합침 (plates/).

실행: python3 cycloid_build.py                 (전 관절 + 시험편)
      python3 cycloid_build.py j2 j3           (고른 관절만)
      python3 cycloid_build.py coupon          (시험편만)
      python3 cycloid_build.py --checks        (검사만)
"""
import math
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import mockup  # noqa: E402
import plate_pack  # noqa: E402
import sizing  # noqa: E402
from arm_build import bed_fit  # noqa: E402
from build import filament_g, openscad, read_stl, volume_cm3  # noqa: E402

HERE = Path(__file__).parent
CORE = HERE / "cycloid_core.scad"
GRAMS_PER_HOUR = 12.0

JOINTS = {  # 파일 이름: (arm.scad 접속 규격 이름, sizing 관절, 대수, 설명)
    "j1": ("RED_J1", "J1", 1, "베이스 상판에 고정, 출력은 터렛"),
    "j2": ("RED_J2", "J2", 1, "터렛 벽에 고정, 출력은 상완"),
    "j3": ("RED_S", "J3", 1, "상완 웹에 고정, 출력은 전완 뒤"),
    "j45": ("RED_S", "J4", 2, "J4: 전완 뒤 벽 / J5: 손목 (같은 설계 2벌)"),
}
COUPONS = ["j2", "j3"]   # 치가 가장 가는 두 설계 (1:60)
PARTS = [  # 이름, 수량(감속기 1대당, None=롤러 수), 메모
    ("housing", 1, "치 일체, 바닥면이 베드"),
    ("flange", 1, "출력 핀·크로스 롤러 내륜 일체, 출력면이 베드 (가운데 조각은 따로)"),
    ("disc_a", 1, "로브 (가운데 고리는 따로)"),
    ("disc_b", 1, "disc_a 와 로브가 반 피치 어긋남"),
    ("insert_disc_a", 1, "원판 A 가운데 고리 — 따로 출력해 원판 구멍에 넣음 (J3·J4·J5 는 길어서 모터 파일럿에 얹힘)"),
    ("insert_disc_b", 1, "원판 B 가운데 고리 — 따로 출력해 원판 구멍에 넣음"),
    ("insert_flange", 1, "출력 플랜지 가운데 조각 — 캠 저널에 접착"),
    ("outer_race", 2, "크로스 롤러 외륜 반쪽 (위쪽은 뒤집어 조립)"),
    ("cover", 1, "외륜을 눌러 잡음, 고정 볼트가 함께 조인다"),
    ("cam", 1, "모터 축 D컷 직결, 로브 2개"),
    ("roller", None, "세워서 출력"),
]
COUPON_PARTS = ["coupon_ring", "coupon_cam", "coupon_knob", "coupon_carrier", "coupon_disc_lo", "coupon_disc_mid", "coupon_disc_hi"]
MOVING = ["disc_body_1", "disc_body_2", "disc_ring_1", "disc_ring_2", "cam", "flange_body", "flange_ring", "rollers"]
BODIES = ["housing", "cover", "outer_race_lo", "outer_race_up", "rollers", "flange_body", "flange_ring",
          "disc_body_1", "disc_ring_1", "disc_body_2", "disc_ring_2", "cam", "motor_shaft"]
CP_BODIES = ["coupon_ring", "coupon_cam", "coupon_knob", "coupon_carrier", "coupon_disc", "coupon_disc_ring"]


def scad(j):
    return HERE / f"cycloid_{j}.scad"


def stl_dir(j):
    return HERE / "stl" / f"cycloid_{j}"


def params(j):
    """core 기본값 위에 관절 파일 값을 덮어쓴다 (OpenSCAD 와 같은 규칙: 마지막 대입)."""
    src = CORE.read_text() + "\n" + scad(j).read_text()
    get = lambda k: float(re.findall(rf"(?<![\w.]){k} = ([\d.]+);", src)[-1])  # noqa: E731
    p = {k: get(k) for k in ("N", "R", "RP", "E", "CLR", "DISC_T", "PIN_N", "PIN_R", "PIN_D", "ROLLER_N", "FLOOR_T")}
    p["N"], p["PIN_N"], p["ROLLER_N"] = int(p["N"]), int(p["PIN_N"]), int(p["ROLLER_N"])
    p["CARRIER_Z"] = p["FLOOR_T"] + 0.5 + p["DISC_T"] + 1 + p["DISC_T"] + 0.5
    p["RED"] = re.findall(r"(?<!\w)RED = (\[[^\]]+\])", src)[-1].replace(" ", "")
    return p


def interface_matches(j):
    arm = re.search(rf"{JOINTS[j][0]}\s*=\s*(\[[^\]]+\])", (HERE / "arm.scad").read_text()).group(1).replace(" ", "")
    return params(j)["RED"] == arm


# ---------------------------------------------------------------------------
# 치형: 사이클로이드 윤곽 (핀 N개, 핀 원 R, 핀 반지름 rp, 편심 e) — cycloid_core.scad 의 cyc_pt 와 같은 식
# ---------------------------------------------------------------------------
def profile(p, rp, n=12000):
    N, R, e = p["N"], p["R"], p["E"]
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    psi = np.arctan2(np.sin((1 - N) * t), R / (e * N) - np.cos((1 - N) * t))
    return np.c_[R * np.cos(t) - rp * np.cos(t + psi) - e * np.cos(N * t),
                 -R * np.sin(t) + rp * np.sin(t + psi) + e * np.sin(N * t)]


def pin_gap(p, P, phi_deg, extra_rot=0.0):
    """캠 각도 phi 에서 핀(치) 표면과 원판 윤곽 사이 최소 틈 [mm]. extra_rot: 원판을 더 돌린 각도 [rad]."""
    N, R, e = p["N"], p["R"], p["E"]
    phi = math.radians(phi_deg)
    pins = R * np.c_[np.cos(2 * np.pi * np.arange(N) / N), np.sin(2 * np.pi * np.arange(N) / N)]
    q = pins - e * np.array([math.cos(phi), math.sin(phi)])
    rot = -phi / (N - 1) + extra_rot
    c, s = math.cos(rot), math.sin(rot)
    q = q @ np.array([[c, -s], [s, c]])          # 원판 좌표로 (역회전)
    d = np.sqrt(((q[:, None, :] - P[None, :, :]) ** 2).sum(-1)).min(1)
    return (d - p["RP"]).min()


def tooth_report(p, clr=None):
    clr = p["CLR"] if clr is None else clr
    P = profile(p, p["RP"] + clr)
    ang = np.unwrap(np.arctan2(P[:, 1], P[:, 0]))
    simple = np.all(np.diff(ang) < 0) or np.all(np.diff(ang) > 0)
    r = np.hypot(*P.T)
    gaps = [pin_gap(p, P, a) for a in (0, 1.5, 3, 4.5)]
    # 백래시: 출력(원판)을 한쪽으로 돌려 치에 닿을 때까지의 각도, 양쪽 합
    def contact(sign):
        lo, hi = 0.0, math.radians(4)
        for _ in range(40):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if pin_gap(p, P, 0, sign * mid) > 0 else (lo, mid)
        return lo
    backlash_tooth = math.degrees(contact(1) + contact(-1))
    backlash_pin = math.degrees(2 * 0.2 / p["PIN_R"])     # 핀 구멍 반지름 틈 0.2
    return simple, r.min(), r.max(), min(gaps), backlash_tooth, backlash_pin


def pin_stress(j, p):
    """출력 핀 굽힘: 두 원판이 토크를 반씩, 원판마다 핀 절반이 하중. 레버 = 핀 뿌리 ~ 먼 원판 두께 중앙."""
    jn = JOINTS[j][1]
    real_masses = list(sizing.MASSES)
    t_mock = next(r[3] for r in mockup.hand_drive_table() if r[0] == jn)   # hand_drive_table 은 MASSES 를 모형 값으로 바꾼다
    sizing.MASSES[:] = real_masses
    sizing.JOINTS.update(sizing.FULL_PRINT_JOINTS)
    tau, inertia = sizing.joint_loads()[jn]
    _, _, ratio, vel, t_acc = sizing.JOINTS[jn]
    t_real = tau + inertia * math.radians(vel) / t_acc
    lever = p["CARRIER_Z"] - (p["FLOOR_T"] + 0.5 + p["DISC_T"] / 2)
    out = []
    for label, t in (("모형 (손 구동, 최악 자세)", t_mock), ("실구동 완전 프린팅안 (가반하중 0.5 kg, 가속 포함)", t_real)):
        force = (t / 2) / (p["PIN_R"] / 1000 * p["PIN_N"] / 2)
        stress = force * lever / 1000 / (math.pi * (p["PIN_D"] / 1000) ** 3 / 32) / 1e6
        out.append((label, t, force, lever, stress, sizing.PLA_ALLOWABLE / 1e6 / stress if stress else math.inf))
    return out


def overlap(j, part, extra=()):
    tmp = stl_dir(j) / "_check.stl"
    tmp.parent.mkdir(parents=True, exist_ok=True)
    tmp.unlink(missing_ok=True)
    code, log = openscad(part, tmp, extra, scad=scad(j))
    if tmp.exists() and tmp.stat().st_size > 0:
        vol = volume_cm3(read_stl(tmp)) * 1000
        tmp.unlink()
        return vol
    if "empty" in log.lower():
        return 0.0
    raise RuntimeError(f"{j} {part} {extra} 실행 오류\n{log}")


def angles(p):
    pitch = 360 / (p["N"] - 1)   # 캠 한 바퀴에 원판이 로브 1개 = 출력 360/(N-1)°. 반 피치 안쪽 각도도 본다
    return [0, 3, 7.5, 45, 97, 180, 263, round(pitch * 30, 2)]


def run_checks(j, p):
    ok = interface_matches(j)
    print(f"  접속 규격: arm.scad {JOINTS[j][0]} 와 {'같음' if ok else '다름!'}")
    bad_all = []
    for phi in angles(p):
        for b in (BODIES if phi == 0 else MOVING):
            v = overlap(j, "clash", ["-D", f"PHI={phi}", "-D", f'BODY="{b}"'])
            if v >= 0.01:
                bad_all.append(f"캠 {phi}° {b} {v:.2f} mm³")
    ok &= not bad_all
    print(f"  간섭 (캠 {len(angles(p))}개 각도, 부품 하나 vs 나머지 전부): " + ("OK" if not bad_all else "겹침! " + "; ".join(bad_all)))
    tight = [overlap(j, "mesh_tight", ["-D", f"PHI={phi}"]) for phi in angles(p)]
    ok &= min(tight) > 1.0
    print(f"  맞물림 (원판을 공차+0.1 mm 키우면 치와 닿음): {'OK' if min(tight) > 1.0 else '헐거움!'}  (최소 {min(tight):.1f} mm³)")
    for name, label in (("envelope", "접속 외곽 밖으로 나간 부피"), ("bolts", "고정·출력 볼트 vs 부품")):
        v = overlap(j, name)
        ok &= v < 0.01
        print(f"  {label}: {'OK' if v < 0.01 else '문제!'}  ({v:.3f} mm³)")
    return ok


SECTION = [  # 몸체, 색, 범례 (그림 글자는 다른 그림들과 같이 영어)
    ("housing", "#5a6470", "housing (ring teeth)"), ("cover", "#3d444c", "cover"),
    ("outer_race_lo", "#9aa4ae", "cross-roller outer race x2"), ("outer_race_up", "#9aa4ae", None),
    ("rollers", "#c9a85a", "crossed rollers"), ("flange_body", "#7f8fa6", "output flange + pins + inner race"),
    ("flange_ring", "#e8a33c", "print-in-place rings (keyed to cam)"),
    ("disc_body_1", "#d0d0d0", "cycloid disc A / B"), ("disc_body_2", "#b4b4b4", None),
    ("disc_ring_1", "#e8a33c", None), ("disc_ring_2", "#e8a33c", None),
    ("cam", "#c0601a", "eccentric cam"), ("motor_shaft", "#f2f2f2", "motor shaft (D)"),
]


def section_figure(j, p, out):
    """각 부품의 y=0 단면을 OpenSCAD 로 잘라 SVG 로 받고, 색을 칠해 한 장으로 그린다."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import PathPatch
    from matplotlib.path import Path as MPath
    red = [float(v) for v in p["RED"].strip("[]").split(",")]
    hr, h_out = red[0] / 2, red[1] + red[3]
    fig, ax = plt.subplots(figsize=(13, 6.5))
    svg = stl_dir(j) / "_sec.svg"
    for body, color, label in SECTION:
        openscad("sec2d", svg, ["-D", f'BODY="{body}"'], scad=scad(j))
        d = re.search(r'd="([^"]+)"', svg.read_text()) if svg.exists() else None
        if not d:
            continue
        verts, codes = [], []
        for cmd, x, y in re.findall(r"([MLz])\s*(?:(-?[\d.e-]+),(-?[\d.e-]+))?", d.group(1)):
            if cmd == "z":
                verts.append(verts[-1]); codes.append(MPath.CLOSEPOLY)
            else:
                verts.append((float(x), float(y))); codes.append(MPath.MOVETO if cmd == "M" else MPath.LINETO)
        ax.add_patch(PathPatch(MPath(verts, codes), facecolor=color, edgecolor="#222", lw=0.4, label=label))
    svg.unlink(missing_ok=True)
    for z, text in ((0, "fixed face on link wall (z = 0)"), (h_out, f"output face (z = {h_out:g})")):
        ax.axhline(z, color="#999", lw=0.8, ls="--")
        ax.text(-hr, z + (1.2 if z else -2.5), text, fontsize=8, color="#666")
    ax.set_xlim(-hr - 5, hr + 5); ax.set_ylim(-16, h_out + 8); ax.set_aspect("equal")
    ax.set_xlabel("x [mm]"); ax.set_ylabel("z [mm]")
    ax.set_title(f"{JOINTS[j][1] if j != 'j45' else 'J4/J5'} pinless cycloidal reducer 1:{p['N'] - 1} "
                 f"- {p['N']} teeth, e = {p['E']} mm - section y = 0")
    ax.legend(loc="center left", bbox_to_anchor=(1.01, 0.5), fontsize=8, frameon=False)
    fig.tight_layout(); fig.savefig(out, dpi=150); plt.close(fig)


def build_joint(j, checks_only):
    p = params(j)
    name = "J4·J5" if j == "j45" else JOINTS[j][1]
    simple, rmin, rmax, gap, bl_tooth, bl_pin = tooth_report(p)
    print(f"\n######## {name} 감속기 1:{p['N'] - 1} ({JOINTS[j][3]}) ########")
    print(f"  치형: 치 {p['N']}개 / 로브 {p['N'] - 1}개, R={p['R']:g}, 치 반지름 {p['RP']:g}, 편심 {p['E']:g} "
          f"(치 높이 {2 * p['E']:.1f} mm), R/(eN)={p['R'] / (p['E'] * p['N']):.2f}")
    print(f"        윤곽 자기 교차 없음 {simple}, 반지름 {rmin:.2f}~{rmax:.2f}, 최소 틈 {gap:.3f} (공차 {p['CLR']:g})")
    print(f"  백래시 추정(출력): 치 {bl_tooth:.2f}° + 핀 구멍 {bl_pin:.2f}° = {bl_tooth + bl_pin:.2f}°")
    for label, t, f, lever, s, margin in pin_stress(j, p):
        print(f"  출력 핀 Ø{p['PIN_D']:g}x{p['PIN_N']} — {label}: {t:5.2f} Nm -> 핀당 {f:4.0f} N, {s:4.1f} MPa "
              f"(허용 대비 {margin:.1f}배) {'OK' if margin >= 1 else '부족'}")
    ok = True
    if not checks_only:
        d = stl_dir(j)
        d.mkdir(parents=True, exist_ok=True)
        total_g = 0.0
        n_parts = 0
        for part, qty, note in PARTS:
            qty = p["ROLLER_N"] if qty is None else qty
            out = d / f"{part}.stl"
            code, log = openscad(part, out, scad=scad(j))
            if code != 0 or not out.exists():
                print(f"  {part}: 실패\n{log}")
                return False
            tri = read_stl(out)
            size = tri.reshape(-1, 3).max(0) - tri.reshape(-1, 3).min(0)
            g = filament_g(tri)
            total_g += g * qty
            n_parts += qty
            print(f"    {part:11s} x{qty:<3d} {size[0]:6.1f} x {size[1]:6.1f} x {size[2]:5.1f} mm  {g:6.1f} g  "
                  f"{g * qty / GRAMS_PER_HOUR:4.1f} h  {bed_fit(tri)[0]:11s} {note}")
        print(f"    1대 합계 {total_g:.0f} g, 약 {total_g / GRAMS_PER_HOUR:.0f} 시간, 부품 {n_parts}개 (x{JOINTS[j][2]}대)")
        for part in ("asm_fixed", "asm_output", "asm_inside"):
            openscad(part, d / f"{part}.stl", scad=scad(j))
    ok &= run_checks(j, p)
    if not checks_only:
        section_figure(j, p, HERE / f"cycloid_{j}_section.png")
        openscad("exploded", HERE / f"cycloid_{j}_exploded.png",
                 ["--imgsize=1600,1300", "--projection=p", "--colorscheme=Tomorrow", "--camera=0,0,0,68,0,25,0",
                  "--viewall", "--autocenter"], scad=scad(j))
        print(f"  그림: cycloid_{j}_section.png, cycloid_{j}_exploded.png")
    return ok


def build_coupons(checks_only):
    print("\n######## 치형 시험편 ########")
    ok = True
    meshes = []
    for j in COUPONS:
        p = params(j)
        clrs = [round(p["CLR"] + d, 3) for d in (-0.05, 0, 0.05)]
        print(f"  {JOINTS[j][1]} (1:{p['N'] - 1}, 치 높이 {2 * p['E']:.1f} mm) — 원판 공차 {clrs} 3장")
        for c in clrs:
            simple, _, _, gap, blt, _ = tooth_report(p, c)
            print(f"    공차 {c:.2f}: 윤곽 자기 교차 없음 {simple}, 치 백래시 추정 {blt:.2f}°")
        bad = []
        for c in clrs:
            for phi in angles(p)[:6]:
                for b in ("coupon_disc", "coupon_carrier", "coupon_cam", "coupon_disc_ring"):
                    v = overlap(j, "coupon_clash", ["-D", f"PHI={phi}", "-D", f"TEST_CLR={c}", "-D", f'BODY="{b}"'])
                    if v >= 0.01:
                        bad.append(f"공차 {c} 캠 {phi}° {b} {v:.2f}")
        tight = min(overlap(j, "coupon_mesh_tight", ["-D", f"PHI={phi}", "-D", f"TEST_CLR={p['CLR']}"]) for phi in (0, 45))
        ok &= not bad and tight > 1.0
        print(f"    간섭(공차 3가지 x 캠 6각도): {'OK' if not bad else '겹침! ' + '; '.join(bad)}, "
              f"맞물림: {'OK' if tight > 1.0 else '헐거움!'}")
        if checks_only:
            continue
        d = stl_dir(j)
        d.mkdir(parents=True, exist_ok=True)
        g_sum = 0.0
        for part in COUPON_PARTS:
            out = d / f"{part}.stl"
            openscad(part, out, scad=scad(j))
            tri = read_stl(out)
            g_sum += filament_g(tri)
            meshes.append((f"{j}_{part}", tri))
        print(f"    부품 {len(COUPON_PARTS)}개, {g_sum:.0f} g, 약 {g_sum / GRAMS_PER_HOUR:.1f} 시간")
        openscad("coupon", HERE / f"coupon_{j}.png", ["-D", "PHI=30", "--imgsize=1400,1100", "--projection=p",
                 "--colorscheme=Tomorrow", "--camera=0,0,0,55,0,20,0", "--viewall", "--autocenter"], scad=scad(j))
    if not checks_only:
        print("  판 STL (두 시험편을 함께):")
        rep = plate_pack.merge_plates(meshes, "Prusa MK4", "coupon_j2_j3")
        ok &= all(r[2] for r in rep)
    return ok


def main():
    checks_only = "--checks" in sys.argv
    picked = [a for a in sys.argv[1:] if not a.startswith("--")]
    ok = True
    if not picked or "coupon" in picked:
        ok &= build_coupons(checks_only)
    for j in JOINTS:
        if not picked or j in picked:
            ok &= build_joint(j, checks_only)
    print("\n전체:", "통과" if ok else "실패 있음")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
