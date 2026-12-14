"""설명서용: 감속기·모형 모터·J6·서보·그리퍼·결합부 부품을 조립 위치 그대로 STL 로 (부품마다 하나)."""
import subprocess, uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent
CAD = HERE.parent.parent / "cad"
OUT = HERE / "stl"
JOBS = []
def add(group, scad, name, code, extra=""):
    JOBS.append((group, scad, name, code, extra))
# 사이클로이드 감속기 J2 (캠 각도 0)
for n in ["housing", "cover", "outer_race_lo", "outer_race_up", "rollers", "flange_body", "flange_ring",
          "disc_body_1", "disc_ring_1", "disc_body_2", "disc_ring_2", "cam", "motor_shaft"]:
    add("red", "cycloid_j2.scad", n, f'body("{n}");')
# 롤러 몇 개만 (번갈아 끼우는 그림)
add("red", "cycloid_j2.scad", "rollers_few", 'for (k = [0:5]) rotate(360 * k / ROLLER_N) translate([RP_X, 0, ZC_X]) rotate([0, k % 2 == 0 ? 45 : -45, 0]) cylinder(d = ROLLER_D, h = ROLLER_L, center = true, $fn = 40);')
WEDGE = "rotate(-8) rotate_extrude(angle = 50, $fn = 80) translate([30, -10]) square([30, 80]);"
add("red", "cycloid_j2.scad", "race_arc", f'intersection() {{ body("outer_race_lo"); {WEDGE} }}')
add("red", "cycloid_j2.scad", "inner_arc", f'intersection() {{ body("flange_body"); {WEDGE} translate([0, 0, 30]) cylinder(r = 60, h = 20); }}')
# 모형 모터 NEMA17-40 (J4·J5, 브레이크 있음)
M = {"front_bell": "front_bell();", "bearing_f": "translate([0, 0, CAP - BRG_W]) bearing();", "coils_f": "coils(true);",
     "stator": "stator();", "coils_r": "coils(false);", "cup_a": "translate([0, 0, CAP + ROTOR_END_GAP]) rotor_cup(false);",
     "magnet": "translate([0, 0, CAP + ROTOR_END_GAP + CUP_L]) magnet();",
     "cup_b": "translate([0, 0, CAP + ROTOR_END_GAP + CUP_L + MAG_T]) rotor_cup(true, PITCH / 2);", "shaft": "shaft();",
     "bearing_r": "translate([0, 0, CAP + STACK]) bearing();", "washer": "translate([0, 0, CAP + STACK + BRG_W]) wave_washer();",
     "rear_bell": "rear_bell();", "bolts": "for (k = [0:3]) translate(concat(diag(k), THREAD_Z0)) bolt();",
     "hand": "translate([0, 0, HD_Z]) hand_drive();"}
for b in ["bk_flange", "bk_disc", "bk_hub", "bk_armature", "bk_coil", "bk_field", "bk_plugs", "bk_springs", "bk_ring", "bk_rel_bolts", "bk_screws"]:
    M[b] = f'bk_body("{b}", 0);'
for n, c in M.items():
    add("m17", "nema17_40.scad", n, c)
add("m17", "nema17_40.scad", "bearing_tabs", "bearing(); bearing_tabs();")
# J6 유성기어
for n in ["housing", "carrier", "sun", "planet_0", "planet_1", "planet_2", "motor_shaft"]:
    add("j6", "planetary_j6.scad", n, f'body("{n}");')
# 서보 모형 (모터 각 0)
for n in ["case_bottom", "case_mid", "case_top", "case_screws", "idler_pin", "motor_cap", "motor_can", "motor_rotor", "motor_pinion", "idler", "output", "encoder_chip"]:
    add("servo", "gripper.scad", n, f'servo_body("{n}", 0);')
# 그리퍼 (G 좌표, 손가락 사이 30)
for n in ["body", "pinion", "slider_a", "slider_b", "finger_a", "finger_b"]:
    add("grip", "gripper.scad", n, f'grip_body("{n}");')
add("grip", "gripper.scad", "servo", 'translate([G_SERVO_X, 0, G_SERVO_Z]) servo_scene(tm_for_output(PIN_ROT));')
# 빠른 교체 결합부
for n, c in {"master": "master();", "tool": "tool_gripper();", "blank": "tool_blank();", "knob": "knob_placed();",
             "bolts": "for (k = [0:3]) rotate(45 + 90 * k) translate([TOOL_PCD / 2, 0, FLOOR_Z - M5_HEAD[1] + 5]) mirror([0, 0, 1]) bolt(5, M5_LEN);"}.items():
    add("qc", "toolchanger.scad", n, c)

def run(j):
    group, scad, name, code, extra = j
    (OUT / group).mkdir(parents=True, exist_ok=True)
    tmp = CAD / f"_mx_{uuid.uuid4().hex[:8]}.scad"
    tmp.write_text(f'include <{scad}>\nPART = "none";\n{code}\n')
    r = subprocess.run(["openscad", "--backend=manifold", "-o", str(OUT / group / f"{name}.stl"), str(tmp)], capture_output=True, text=True, cwd=CAD)
    tmp.unlink()
    w = [l for l in r.stderr.splitlines() if "WARNING" in l or "ERROR" in l]
    return f"{group}/{name}", r.returncode, w[:2]
import sys
if len(sys.argv) > 1: JOBS = [j for j in JOBS if j[2] in sys.argv[1:]]
with ThreadPoolExecutor(8) as ex:
    for n, code, w in ex.map(run, JOBS):
        if code or w: print(n, code, w)
print("done", len(JOBS))
