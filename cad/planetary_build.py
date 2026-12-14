"""planetary_j6.scad 빌드: J6 유성기어 감속기 + 툴 플랜지 — 부품 STL, 무게, 맞물림·간섭·접속 규격 검사, 그림.

실행: python3 planetary_build.py            (전체)
      python3 planetary_build.py --checks   (검사만)
"""
import math
import re
import sys
from pathlib import Path

from arm_build import bed_fit
from build import filament_g, openscad, read_stl, volume_cm3

HERE = Path(__file__).parent
SCAD = HERE / "planetary_j6.scad"
STL_DIR = HERE / "stl" / "planetary_j6"
GRAMS_PER_HOUR = 12.0
PARTS = [  # 이름, 수량, 메모
    ("housing", 1, "링기어 하우징 + 캐리어(툴 플랜지) 프린트 인 플레이스, 툴 면이 베드"),
    ("sun", 1, "모터 축 D컷 직결"),
    ("planet", 3, "캐리어 핀에 끼움"),
]
BODIES = ["housing", "carrier", "sun", "planet_0", "planet_1", "planet_2", "motor_shaft"]
ANGLES = [0, 7, 15, 30, 90, 211]   # 태양기어 각도 (이 피치 30°의 안쪽 각도 포함)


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
    red = lambda path, name: re.search(rf"{name}\s*=\s*(\[[^\]]+\])", path.read_text()).group(1).replace(" ", "")  # noqa: E731
    ok = red(SCAD, "RED") == red(HERE / "arm.scad", "RED_J6")
    print(f"== 접속 규격 ==  arm.scad RED_J6 와 {'같음' if ok else '다름!'}")
    bad = []
    for th in ANGLES:
        for b in (BODIES if th == 0 else ["sun", "planet_0", "planet_1", "planet_2", "carrier"]):
            v = overlap("clash", ["-D", f"THETA={th}", "-D", f'BODY="{b}"'])
            if v >= 0.01:
                bad.append(f"태양 {th}° {b} {v:.2f} mm³")
    ok &= not bad
    print(f"== 간섭 (태양기어 {len(ANGLES)}개 각도) ==  " + ("OK" if not bad else "겹침! " + "; ".join(bad)))
    tight = min(overlap("mesh_tight", ["-D", f"THETA={th}"]) for th in ANGLES[:3])
    ok &= tight > 0.5
    print(f"== 맞물림 (태양기어 이 두께 감소+0.1 mm 키우면 유성기어와 닿음) ==  {'OK' if tight > 0.5 else '헐거움!'}  (최소 {tight:.2f} mm³)")
    for name, label in (("envelope", "접속 외곽(Ø70 x 21) 밖"), ("bolts", "고정 볼트 vs 기어·캐리어")):
        v = overlap(name)
        ok &= v < 0.01
        print(f"== {label} ==  {'OK' if v < 0.01 else '문제!'}  ({v:.3f} mm³)")
    return ok


SECTION = [("housing", "#5a6470", "ring gear housing"), ("carrier", "#7f8fa6", "carrier = tool flange (print-in-place)"),
           ("sun", "#e8a33c", "sun 12T"), ("planet_0", "#c9a85a", "planets 18T x3"), ("planet_1", "#c9a85a", None),
           ("planet_2", "#c9a85a", None), ("motor_shaft", "#f2f2f2", "motor shaft 5 D")]


def section_figure(out):
    """부품마다 y=0 단면을 SVG 로 받아 색을 칠한다 (cycloid_build.section_figure 와 같은 방식)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import PathPatch
    from matplotlib.path import Path as MPath
    fig, ax = plt.subplots(figsize=(11, 4.6))
    svg = STL_DIR / "_sec.svg"
    for body, color, label in SECTION:
        openscad("sec2d", svg, ["-D", f'BODY="{body}"', "-D", "THETA=10"], scad=SCAD)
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
    for z, text in ((0, "wrist J6 wall (z = 0)"), (21, "tool face (90 mm from J5 axis)")):
        ax.axhline(z, color="#999", lw=0.8, ls="--")
        ax.text(-36, z + (0.6 if z else -1.8), text, fontsize=8, color="#666")
    ax.set_xlim(-38, 38); ax.set_ylim(-10, 25); ax.set_aspect("equal")
    ax.set_xlabel("x [mm]"); ax.set_ylabel("z [mm]")
    ax.set_title("J6 planetary 1:5 + tool flange (ISO 9409-1-31.5-4 pattern) - section y = 0")
    ax.legend(loc="center left", bbox_to_anchor=(1.01, 0.5), fontsize=8, frameon=False)
    fig.tight_layout(); fig.savefig(out, dpi=150); plt.close(fig)


def main():
    src = SCAD.read_text()
    g = lambda k: float(re.search(rf"(?<!\w){k} = ([\d.]+);", src).group(1))  # noqa: E731
    zs, zp, zr, a = g("ZS"), g("ZP"), g("ZR"), g("M") * (g("ZS") + g("ZP")) / 2
    backlash = math.degrees(2 * g("BL") / a)   # 태양·링 고정, 두 맞물림 틈의 평균만큼 캐리어가 움직인다
    print(f"== 기어 ==  태양 {zs:.0f} / 유성 {zp:.0f} x3 / 링 {zr:.0f}, 모듈 {g('M'):g}, 압력각 {g('PA'):.0f}°, "
          f"1:{1 + zr / zs:g}, 백래시 추정 {backlash:.2f}°")
    STL_DIR.mkdir(parents=True, exist_ok=True)
    if "--checks" not in sys.argv:
        print("== 부품 STL (출력 방향) ==")
        total = 0.0
        for name, qty, note in PARTS:
            out = STL_DIR / f"{name}.stl"
            openscad(name, out, scad=SCAD)
            tri = read_stl(out)
            size = tri.reshape(-1, 3).max(0) - tri.reshape(-1, 3).min(0)
            gr = filament_g(tri)
            total += gr * qty
            print(f"  {name:8s} x{qty}  {size[0]:5.1f} x {size[1]:5.1f} x {size[2]:5.1f} mm  {gr:5.1f} g  {bed_fit(tri)[0]:11s} {note}")
        print(f"  합계 {total:.0f} g, 약 {total / GRAMS_PER_HOUR:.1f} 시간")
        for part in ("asm_fixed", "asm_output", "asm_inside"):
            openscad(part, STL_DIR / f"{part}.stl", scad=SCAD)
    ok = run_checks()
    if "--checks" not in sys.argv:
        section_figure(HERE / "planetary_j6_section.png")
        print("  그림: planetary_j6_section.png")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
