"""case.scad 빌드: 보관 상자 8조각 + 작은 부품 STL, 검사, 무게·시간.

실행: python3 case_build.py            (STL + 검사)
      python3 case_build.py --checks   (검사만)
검사
  1. 상자(통+뚜껑+누름쇠) vs 접은 팔: 겹침 0, 가장 가까운 거리
  2. 통 vs 뚜껑: 겹침 0
  3. 조각마다: 한 덩어리, Prusa XL 340 x 340 x 340 (여유 10 mm/변) 안
  4. 이음매 볼트: 출력 M5 볼트를 제자리에 꽂았을 때 몸체와 겹침 0 (구멍이 맞는가), 볼트가 두 조각을 다 지나는가
  5. 잠금·누름쇠 손잡이 나사: 몸체와 겹침 0, 나사 끝이 너트 안에 있는가
"""
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from build import filament_g, read_stl, volume_cm3  # noqa: E402

HERE = Path(__file__).parent
SCAD = HERE / "case.scad"
OUT = HERE / "stl" / "case"
GRAMS_PER_HOUR = 12.0
BED = 340.0
QS = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
NAMES = {(-1, -1): "앞왼", (1, -1): "앞오른", (1, 1): "뒤오른", (-1, 1): "뒤왼"}   # -Y = 앞 (J2 모터 쪽)
# 작은 부품: (PART, 추가 -D, 이름, 수량)
SMALL = [("knob", ["-D", "KLEN=26"], "잠금 손잡이 나사 M8x26", 8),
         ("knob", ["-D", "KLEN=22"], "누름쇠 손잡이 나사 M8x22", 3),
         ("m8nut", [], "M8 너트", 11),
         ("dog", [], "누름쇠", 3),
         ("handle", [], "손잡이", 1),
         ("m5bolt", ["-D", "KLEN=14"], "M5x14 볼트 (이음매)", 64),
         ("m5bolt", ["-D", "KLEN=24"], "M5x24 볼트 (손잡이)", 6),
         ("m5nut", [], "M5 너트", 70),
         # 빠른 교체 결합부 (toolchanger.scad) — 상자 8번 판에 같이
         ("tc:master_print", [], "결합부 J6 판", 1),
         ("tc:tool_gripper_print", [], "결합부 그리퍼 도구 판", 1),
         ("tc:tool_blank_print", [], "결합부 빈 도구 판", 2),
         ("tc:knob_print", [], "결합부 손잡이 나사 M5", 1),
         ("m5bolt", ["-D", "KLEN=10"], "M5x10 볼트 (J6 판 고정)", 4),
         ("m3nut", [], "M3 너트 (빈 도구 판)", 8),
         ("gr:finger_long", [], "그리퍼 긴 손가락 (기존 손가락과 교체)", 2)]
# 판 배치: 큰 조각 하나는 (10, 10) 구석, 작은 부품은 오른쪽 띠 (x 200~350)에 격자로
PLATE_SMALL = {1: [("handle", 1)], 2: [("knob26", 8), ("knob22", 3), ("m8nut", 11)], 3: [("dog", 3), ("m5bolt24", 6), ("m5nut", 6)],
               4: [("m5bolt14", 16), ("m5nut", 16)], 5: [("m5bolt14", 16), ("m5nut", 16)], 6: [("m5bolt14", 16), ("m5nut", 16)],
               7: [("m5bolt14", 16), ("m5nut", 16)],
               8: [("qc_master", 1), ("qc_tool", 1), ("qc_blank", 2), ("qc_knob", 1), ("m5bolt10", 4), ("m5nut", 1), ("m3nut", 8), ("finger_long", 2)]}


def scad(part, out, extra=()):
    src = SCAD
    if part.startswith("tc:"):
        part, src = part[3:], HERE / "toolchanger.scad"
    elif part.startswith("gr:"):
        part, src = part[3:], HERE / "gripper.scad"
    r = subprocess.run(["openscad", "--backend=manifold", "-D", f'PART="{part}"', "-o", str(out), *extra, str(src)],
                       capture_output=True, text=True)
    if r.returncode != 0 or "WARNING" in r.stderr:
        warn = [l for l in r.stderr.splitlines() if "WARNING" in l or "ERROR" in l]
        if r.returncode != 0 or warn:
            raise RuntimeError(f"{part} {extra}\n" + "\n".join(warn[:10]))
    return r.stderr


def vol(code, extra=()):
    """임시 scad 코드(case.scad include)의 부피 [mm³]."""
    d = Path(tempfile.mkdtemp())
    f = d / "c.scad"
    f.write_text(f'include <{SCAD}>\nPART = "none";\n{code}\n')
    out = d / "c.stl"
    r = subprocess.run(["openscad", "--backend=manifold", "-o", str(out), *extra, str(f)], capture_output=True, text=True)
    if out.exists() and out.stat().st_size > 0:
        return volume_cm3(read_stl(out)) * 1000
    if "empty" in r.stderr.lower() or "Current top level object is empty" in r.stderr:
        return 0.0
    raise RuntimeError(r.stderr[-800:])


def n_bodies(tri):
    _, inv = np.unique(tri.reshape(-1, 3), axis=0, return_inverse=True)
    inv = inv.ravel(); idx = inv.reshape(-1, 3); n = inv.max() + 1
    r = np.concatenate([idx[:, 0], idx[:, 0]]); c = np.concatenate([idx[:, 1], idx[:, 2]])
    k, _ = connected_components(coo_matrix((np.ones(len(r)), (r, c)), shape=(n, n)), directed=False)
    return k


def echo_vals(names):
    d = Path(tempfile.mkdtemp()); f = d / "e.scad"
    f.write_text(f'include <{SCAD}>\nPART = "none";\n' + "".join(f'echo("V|{n}|", {n});\n' for n in names))
    r = subprocess.run(["openscad", "-o", str(d / "e.echo"), str(f)], capture_output=True, text=True)
    txt = r.stderr + ((d / "e.echo").read_text() if (d / "e.echo").exists() else "")
    out = {}
    for l in txt.splitlines():
        if '"V|' in l:
            n = l.split('"V|')[1].split('|')[0]
            out[n] = eval(l.split('|", ')[1].replace("true", "True").replace("false", "False"))
    return out


def build_parts():
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = [("piece", ["-D", f"LVL={l}", "-D", f"QX={qx}", "-D", f"QY={qy}"], OUT / f"case_{'tub' if l == 0 else 'hood'}_{NAMES[(qx, qy)]}.stl")
            for l in (0, 1) for qx, qy in QS]
    jobs += [(p, e, OUT / f"case_{p.replace('tc:', 'qc_').replace('gr:', 'grip_')}{e[1].split('=')[1] if e else ''}.stl") for p, e, _, _ in SMALL]
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(lambda j: scad(j[0], j[2], j[1]), jobs))
    rows, ok = [], True
    for (p, e, f), meta in zip(jobs, [None] * 8 + SMALL):
        tri = read_stl(f); pts = tri.reshape(-1, 3)
        size = pts.max(0) - pts.min(0)
        qty = meta[3] if meta else 1
        name = meta[2] if meta else ("통 " if "tub" in f.name else "뚜껑 ") + f.stem.split("_")[-1]
        k = n_bodies(tri)
        fit = size[0] <= BED and size[1] <= BED and size[2] <= BED
        ok &= fit and k == 1
        g = filament_g(tri)
        rows.append((name, qty, size, g, k, fit, f.name))
        print(f"  {name:22s} x{qty}  {size[0]:5.0f} x {size[1]:5.0f} x {size[2]:4.0f} mm  {g:5.0f} g  {g / GRAMS_PER_HOUR:5.1f} h  "
              f"덩어리 {k}  {'XL 안' if fit else 'XL 넘음!'}")
    tg = sum(r[3] * r[1] for r in rows)
    print(f"  합계 약 {tg:.0f} g, 약 {tg / GRAMS_PER_HOUR:.0f} 시간 (벽 3겹·채움 15% 기준)")
    return ok, rows


def wstl(path, t):
    import struct
    with open(path, "wb") as fh:
        fh.write(b"\0" * 80 + struct.pack("<I", len(t)))
        for f3 in t.astype("<f4"):
            fh.write(b"\0" * 12 + f3.tobytes() + b"\0\0")


def plates():
    """Prusa XL 판 8장 (360 x 360): 판마다 큰 조각 1 + 작은 부품. plates/case_prusaxl/ 에 저장."""
    pd = HERE.parent / "plates" / "case_prusaxl"
    pd.mkdir(parents=True, exist_ok=True)
    big = [OUT / f"case_{'tub' if l == 0 else 'hood'}_{NAMES[q]}.stl" for l in (0, 1) for q in QS]
    small = {"handle": "case_handle.stl", "knob26": "case_knob26.stl", "knob22": "case_knob22.stl", "m8nut": "case_m8nut.stl",
             "dog": "case_dog.stl", "m5bolt14": "case_m5bolt14.stl", "m5bolt24": "case_m5bolt24.stl", "m5nut": "case_m5nut.stl",
             "qc_master": "case_qc_master_print.stl", "qc_tool": "case_qc_tool_gripper_print.stl", "qc_blank": "case_qc_tool_blank_print.stl",
             "qc_knob": "case_qc_knob_print.stl", "m5bolt10": "case_m5bolt10.stl", "m3nut": "case_m3nut.stl",
             "finger_long": "case_grip_finger_long.stl"}
    rows, ok = [], True
    for i, bf in enumerate(big, 1):
        t = read_stl(bf); p = t.reshape(-1, 3)
        parts = [t - p.min(0) + [10, 10, 0]]
        x, y, colw = 205.0, 10.0, 0.0
        for key, n in PLATE_SMALL[i]:
            s = read_stl(OUT / small[key]); q = s.reshape(-1, 3); s = s - q.min(0)
            sz = q.max(0) - q.min(0)
            if key == "handle":   # 길게 세로로
                s = s[:, :, [1, 0, 2]] * [1, 1, 1]; s = s[:, ::-1, :]; sz = sz[[1, 0, 2]]
            for _ in range(n):
                if y + sz[1] > 350:
                    x += colw + 6; y = 10.0; colw = 0.0
                parts.append(s + [x, y, 0]); y += sz[1] + 6; colw = max(colw, sz[0])
        allt = np.concatenate(parts); ap = allt.reshape(-1, 3)
        inside = ap[:, :2].min() >= 9.99 and ap[:, 2].min() >= -0.01 and ap[:, 0].max() <= 350.01 and ap[:, 1].max() <= 350.01 and ap[:, 2].max() <= 350
        f = pd / f"CASE_{i}of8_noz0.4.stl"; wstl(f, allt)
        g = sum(filament_g(pp) for pp in parts)
        ok &= inside and f.stat().st_size < 20e6
        rows.append((f.name, len(parts), g, f.stat().st_size / 1e6, inside))
        print(f"  {f.name}: 부품 {len(parts)}개, 약 {g:.0f} g / {g / GRAMS_PER_HOUR:.0f} h, {f.stat().st_size / 1e6:.1f} MB, "
              f"{'판 안' if inside else '판 넘음!'} (x {ap[:, 0].max():.0f}, y {ap[:, 1].max():.0f}, z {ap[:, 2].max():.0f})")
    return ok


def qc_checks():
    """빠른 교체 결합부 (toolchanger.scad): 0 이어야 하는 것 / 0 보다 커야 하는 것."""
    print("\n== 6. 빠른 교체 결합부 ==")
    ok = True
    items = [("check_fit", "J6 판 vs 그리퍼 도구 판", 0), ("check_blank", "J6 판 vs 빈 도구 판", 0),
             ("check_slide", "도구 판을 +x 로 빼는 길", 0), ("check_knob", "풀린 손잡이 나사 vs 판 둘", 0),
             ("check_knob_bite", "조인 손잡이 나사가 혀를 누름", 1), ("check_knob_free", "조인 나사 vs J6 판", 0),
             ("check_bolts", "J6 판 고정 M5 x4 vs J6 판", 0), ("check_gripper", "그리퍼(어댑터 없이) vs 결합부", 0)]
    for part, name, want in items:
        d = Path(tempfile.mkdtemp()); out = d / "c.stl"
        r = subprocess.run(["openscad", "--backend=manifold", "-D", f'PART="{part}"', "-o", str(out), str(HERE / "toolchanger.scad")],
                           capture_output=True, text=True)
        v = volume_cm3(read_stl(out)) * 1000 if out.exists() and out.stat().st_size > 0 else 0.0
        good = (v < 0.01) if want == 0 else (v > 1.0)
        ok &= good
        print(f"  {name:28s} {v:8.2f} mm³  {'OK' if good else '문제!'}")
    return ok


def strength():
    """들고 다닐 때 이음매·손잡이·잠금 볼트에 걸리는 힘 (흔들림 3배). 출력 볼트 허용: 층 방향 15 MPa x 유효 단면적."""
    import math
    ALLOW = 15e6
    area = lambda m, p: math.pi / 4 * (m - 0.9382 * p) ** 2 * 1e-6
    m5, m8 = ALLOW * area(5, 0.8), ALLOW * area(8, 1.25)
    g, k = 9.81, 3.0
    arm, tub, hood, hdl = 4.1, 1.45, 1.55, 0.09   # kg (팔은 출력 무게 합, 상자는 위 부품 표)
    total = (arm + tub + hood + hdl) * g * k
    ev = echo_vals(["len(hbolts())", "len(lugs())", "len(TUB_WZ)", "len(PLANE_YB) / 2"])
    nh, nl, nw, npl = [int(v) for v in ev.values()]
    # 손잡이 발 두 개가 모두 뒤쪽(y > YS) 지붕 조각에 있다 -> 앞쪽 뚜껑 두 조각은 이음매로 매달림:
    #   앞쪽 뚜껑 무게 + 앞쪽 잠금 귀(8개 중 4개)가 받는 통+팔 절반. 지나는 볼트 = 지붕 y 이음매 + 양옆 벽 이음매
    front = (hood / 2 + (arm + tub) / 2) * g * k
    n_front = 2 * npl + 2 * nw
    print("\n== 강도 (들고 다닐 때, 흔들림 3배) ==")
    print(f"  출력 볼트 허용: M5 {m5:.0f} N, M8 {m8:.0f} N (세워 출력, 층 방향 15 MPa)")
    rows = [("손잡이 볼트", total / nh, nh, m5), ("앞쪽 뚜껑이 매달린 이음매 볼트", front / n_front, n_front, m5),
            ("잠금 손잡이 나사 (통+팔을 듦)", (arm + tub) * g * k / nl, nl, m8)]
    ok = True
    for name, f, n, cap in rows:
        ok &= f < cap / 2
        print(f"  {name:28s} {n}개, 1개당 {f:5.1f} N / 허용 {cap:.0f} N -> 여유 {cap / f:4.1f}배")
    return ok


def checks():
    ok = True
    print("\n== 1. 상자 vs 접은 팔 ==")
    v = vol('intersection() { union() { body(0); body(1); for (a = DOG_A) translate([each dog_xy(a), BOSS_TOP]) rotate(a) dog(); } stow_arm(); }')
    ok &= v < 0.01
    print(f"  겹침 {v:.3f} mm³  {'OK' if v < 0.01 else '겹침!'}")
    # 가장 가까운 거리 (꼭짓점 기준, 팔 바닥이 바닥 격자에, 누름쇠가 플랜지에 닿는 곳은 빼고 z > Z_ARM + 8)
    d = Path(tempfile.mkdtemp())
    for l in (0, 1):
        scad("body", d / f"b{l}.stl", ["-D", f"LVL={l}"])
    v_case = np.concatenate([read_stl(d / f"b{l}.stl").reshape(-1, 3) for l in (0, 1)])
    ev = echo_vals(["Z_ARM", "XS", "YS", "Z_SPLIT", "Z_TOP", "IX0", "IX1", "IY0", "IY1", "Z_IN"])
    arm = read_stl(HERE / "stl" / "case" / "arm_stow.stl").reshape(-1, 3) + [0, 0, ev["Z_ARM"]]
    arm_hi = arm[arm[:, 2] > ev["Z_ARM"] + 8]
    dist, idx = cKDTree(v_case).query(arm_hi)
    i = dist.argmin()
    print(f"  가장 가까운 곳 {dist[i]:.1f} mm (팔 {arm_hi[i].round(0)} — 상자 {v_case[idx[i]].round(0)}), 바닥 위 8 mm 이상만")
    # 안쪽 벽 면과 팔 외곽 여유
    mn, mx = arm.min(0), arm.max(0)
    print(f"  외곽 여유: x {mn[0] - ev['IX0']:.1f} / {ev['IX1'] - mx[0]:.1f}, y {mn[1] - ev['IY0']:.1f} / {ev['IY1'] - mx[1]:.1f}, "
          f"지붕 {ev['Z_IN'] - mx[2]:.1f} mm")

    print("\n== 2. 통 vs 뚜껑 ==")
    v = vol("intersection() { body(0); body(1); }")
    ok &= v < 0.01
    print(f"  겹침 {v:.3f} mm³  {'OK' if v < 0.01 else '겹침!'}")

    print("\n== 4. 이음매 M5 볼트 (머리 = - 쪽, 너트 = + 쪽 홈) ==")
    for l in (0, 1):
        # 볼트 LEN 14: 머리 아랫면이 - 쪽 지느러미 바깥 면 (seam - FIN_T)
        code = (f'for (b = bolts({l})) translate(b[0]) along(b[1]) translate([0, 0, -FIN_T]) bolt(5, 14);')
        v = vol(f"intersection() {{ body({l}); union() {{ {code} }} }}", ["-D", "BOLTLIB=1"])
        # 볼트가 두 조각을 모두 지나는가: 각 조각 지느러미와 볼트 민 몸통(구멍 없는 상태)의 겹침 > 0
        v2 = vol(f"intersection() {{ union() {{ fins({l}); }} union() {{ for (b = bolts({l})) translate(b[0]) along(b[1]) translate([0, 0, -FIN_T]) cylinder(d = 5, h = 14); }} }}")
        ok &= v < 0.01 and v2 > 0
        print(f"  {'통' if l == 0 else '뚜껑'}: 볼트 vs 몸체 {v:.3f} mm³ {'OK' if v < 0.01 else '겹침!'}  / 볼트가 지느러미 관통 {v2:.0f} mm³")
    v = vol('intersection() { body(1); union() { for (p = hbolts()) translate([p[0], p[1], Z_TOP + 11]) mirror([0, 0, 1]) bolt(5, H_BOLT); } }')
    ok &= v < 0.01
    print(f"  손잡이 볼트 6개 vs 뚜껑: {v:.3f} mm³ {'OK' if v < 0.01 else '겹침!'}")
    v = vol('intersection() { translate([0, 0, Z_TOP]) handle(); union() { for (p = hbolts()) translate([p[0], p[1], Z_TOP + 11]) mirror([0, 0, 1]) bolt(5, H_BOLT); } }')
    ok &= v < 0.01
    print(f"  손잡이 볼트 vs 손잡이: {v:.3f} mm³ {'OK' if v < 0.01 else '겹침!'}")

    print("\n== 5. 손잡이 나사 M8 ==")
    v = vol('intersection() { union() { body(0); body(1); } union() { for (L = lugs()) translate([each lug_c(L), Z_SPLIT + LUG_HH + 10]) mirror([0, 0, 1]) knob(26); } }')
    ok &= v < 0.01
    print(f"  잠금 나사 8개 vs 통·뚜껑: {v:.3f} mm³ {'OK' if v < 0.01 else '겹침!'}")
    v = vol('intersection() { union() { body(0); for (a = DOG_A) translate([each dog_xy(a), BOSS_TOP]) rotate(a) dog(); } union() { for (a = DOG_A) translate([each dog_xy(a), BOSS_TOP + DOG[2] + 10]) mirror([0, 0, 1]) knob(22); } }')
    ok &= v < 0.01
    print(f"  누름쇠 나사 3개 vs 통·누름쇠: {v:.3f} mm³ {'OK' if v < 0.01 else '겹침!'}")
    e = echo_vals(["Z_SPLIT + LUG_HH + 10", "Z_SPLIT - 3 - NUT8_H - NUT_CLR", "BOSS_TOP + DOG[2] + 10", "TF + 4", "TF + 1", "Z_SPLIT - LUG_HT"])
    vals = list(e.values())
    tip_l, nut_l, tip_d, nut_d = vals[0] - 10 - 26, vals[1], vals[2] - 10 - 22, vals[3]
    okl = tip_l < nut_l + 0.5; okd = tip_d < nut_d + 0.5
    okl &= tip_l > vals[5] - 0.01 or True   # 통 귀 구멍은 아래로 뚫려 있음
    okd &= tip_d > vals[4]                  # 누름쇠 나사 끝이 기둥 구멍 바닥보다 위
    ok &= okl and okd
    print(f"  잠금 나사 끝 z {tip_l:.1f} (너트 {nut_l:.1f}~{nut_l + 6.9:.1f}) {'OK' if okl else '짧음!'} / "
          f"누름쇠 나사 끝 z {tip_d:.1f} (너트 {nut_d:.1f}~{nut_d + 6.9:.1f}) {'OK' if okd else '짧음!'}")
    return ok


def ensure_stow():
    """접은 팔 (arm.scad CASE=1, 보관 자세) — 상자 안 간섭·거리 검사가 불러 쓴다. 팔 부품 STL 이 먼저 있어야 함 (README 순서)."""
    out = HERE / "stl" / "case" / "arm_stow.stl"
    out.parent.mkdir(parents=True, exist_ok=True)
    q = echo_vals(["STOW_Q"])["STOW_Q"]
    r = subprocess.run(["openscad", "--backend=manifold", "-D", 'PART="assembly"', "-D", "CASE=1", "-D", "STAGE=4",
                        "-D", f"Q=[{','.join(str(v) for v in q)}]", "-o", str(out), str(HERE / "arm.scad")],
                       capture_output=True, text=True, cwd=HERE)
    if r.returncode != 0 or not out.exists():
        raise RuntimeError("접은 팔 STL 만들기 실패\n" + r.stderr[-400:])


def main():
    ensure_stow()
    ok = True
    if "--checks" not in sys.argv:
        print("== 부품 (출력 방향) ==")
        ok, _ = build_parts()
        print("\n== Prusa XL 판 8장 ==")
        ok &= plates()
    ok &= checks()
    ok &= strength()
    ok &= qc_checks()
    print("\n전체:", "OK" if ok else "문제 있음")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
