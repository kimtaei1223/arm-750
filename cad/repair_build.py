"""따로 출력해 끼우는 가운데 조각 검사 (감속기 4종).
실행: python3 repair_build.py
  원판 A·B 고리(insert_disc), 출력 플랜지 가운데 조각(insert_flange).
  검사: 이웃과 겹침 0 / 위·아래로 0.25 mm 밀면 이웃에 닿음(빠지지 않음) / 플랜지 조각은 저널에 붙는 면."""
import sys
from pathlib import Path
from build import openscad, read_stl, volume_cm3
HERE = Path(__file__).parent
TMP = HERE / "stl" / "_ins_check.stl"
def vol(part, scad):
    TMP.unlink(missing_ok=True)
    code, log = openscad(part, TMP, scad=scad)
    v = volume_cm3(read_stl(TMP)) * 1000 if TMP.exists() and TMP.stat().st_size > 200 else 0.0
    TMP.unlink(missing_ok=True)
    if code != 0 and "empty" not in log.lower() and "no top level" not in log.lower():
        raise RuntimeError(log)
    return v
ok = True
for j in ("j1", "j2", "j3", "j45"):
    scad = HERE / f"cycloid_{j}.scad"
    rows = []
    for name, down_what, up_what in (("disc1", "하우징 바닥", "캠 칼라"), ("disc2", "캠 칼라", "플랜지 캐리어"), ("flange", "캠 로브 2", None)):
        c, dn = vol(f"ins_{name}_clash", scad), vol(f"ins_{name}_down", scad)
        if up_what:
            up = vol(f"ins_{name}_up", scad); good = c < 0.01 and dn > 0.05 and up > 0.05
            txt = f"아래 {down_what} {dn:.1f} / 위 {up_what} {up:.1f} mm³"
        else:
            g = vol("ins_flange_glue", scad); good = c < 0.01 and dn > 0.05 and g > 1.0
            txt = f"아래 {down_what} {dn:.1f} mm³ / 위는 접착 (저널과 붙는 면 {g:.1f} mm³)"
        ok &= good
        rows.append(f"{name:6s} 겹침 {c:.3f} | {txt} -> {'OK' if good else '문제!'}")
    print(f"  {j}:"); [print("     " + r) for r in rows]
print("전체:", "통과" if ok else "실패")
sys.exit(0 if ok else 1)
