"""설명서용: 팔 조립 장면의 부품을 하나씩 STL 로 (영점 자세, 팔 좌표 그대로). arm.scad SOLO."""
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent
SCAD = HERE.parent.parent / "cad" / "arm.scad"
OUT = HERE / "stl" / "arm"
COMPS = ["base_skirt", "base_deck", "turret", "upper_arm", "forearm_rear", "forearm_front", "wrist", "clamp_a", "clamp_b",
         "motor_j1", "motor_j2", "motor_j3", "motor_j4", "motor_j5", "motor_j6",
         "red_j1_fixed", "red_j1_out", "red_j2_fixed", "red_j2_out", "red_j3_fixed", "red_j3_out",
         "red_j4_fixed", "red_j4_out", "red_j5_fixed", "red_j5_out", "red_j6", "g_frame", "g_servo", "g_move", "qc",
         "screws", "pads", "cover_ua_lo", "cover_ua_hi", "cover_ff", "cover_wr", "cap_j5", "arch", "desk"]
# 7축 (AX7 = 1) 에서 새로 생기거나 바뀌는 부품 -> stl/arm7
COMPS7 = ["upper_rear", "upper_front", "cover_uf", "motor_jr", "red_jr_fixed", "red_jr_out"]
OUT7 = HERE / "stl" / "arm7"
def run(job):
    c, out, extra = job
    r = subprocess.run(["openscad", "--backend=manifold", "-D", 'PART="assembly"', "-D", f'SOLO="{c}"', "-D", "Q=[0,0,0,0,0]", *extra,
                        "-o", str(out / f"{c}.stl"), str(SCAD)], capture_output=True, text=True, cwd=SCAD.parent)
    return c, r.returncode, [l for l in r.stderr.splitlines() if "WARNING" in l][:2]
OUT.mkdir(parents=True, exist_ok=True); OUT7.mkdir(parents=True, exist_ok=True)
import sys
jobs = ([] if "--7" in sys.argv else [(c, OUT, []) for c in COMPS]) + [(c, OUT7, ["-D", "AX7=1"]) for c in COMPS7]
with ThreadPoolExecutor(8) as ex:
    for c, code, w in ex.map(run, jobs):
        if code or w: print(c, code, w)
print("done", len(list(OUT.glob("*.stl"))), "+ 7축", len(list(OUT7.glob("*.stl"))))
