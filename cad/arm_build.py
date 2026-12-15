"""arm.scad 빌드: 팔 구조 부품 STL, 크기·무게·출력 시간, 프린터 배정, 간섭·볼트·접촉 검사, 조립 렌더.

실행: python3 arm_build.py            (전체)
      python3 arm_build.py --checks   (검사만)
"""
import math
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import sizing  # noqa: E402
from build import filament_g, openscad, read_stl, volume_cm3  # noqa: E402

HERE = Path(__file__).parent
SCAD = HERE / "arm.scad"
STL_DIR = HERE / "stl" / "arm"
GRAMS_PER_HOUR = 12.0   # print_priority.py 와 같은 어림값

# 부품, 수량, 출력 메모
PARTS = [
    ("upper_arm", 1, "웹(J2·J3 면)이 바닥, 대각선 배치"),
    ("forearm_front", 1, "J5 볼 바깥면이 바닥"),
    ("turret", 1, "원판이 바닥"),
    ("base_skirt", 1, "바닥 플랜지가 바닥"),
    ("forearm_rear", 1, "J3 쪽 웹이 바닥"),
    ("base_deck", 1, "감속기 쪽 면이 바닥"),
    ("wrist", 1, "J6 벽 윗면이 바닥 (J5 벽·테두리가 세로)"),
    ("clamp", 2, "옆으로 눕혀 출력"),
    ("clamp_screw", 2, "M8 x 90, 손잡이가 바닥 (세워서 나사산 정밀)"),
    ("clamp_nut", 2, "M8"),
    ("clamp_pad", 2, ""),
    ("cover_ua_lo", 1, "상완 바깥 덮개 J2 쪽, 바깥면이 바닥"),
    ("cover_ua_hi", 1, "상완 바깥 덮개 J3 쪽 (모터 구멍), 바깥면이 바닥"),
    ("cover_ff", 1, "전완 앞 덮개, 바깥면이 바닥"),
    ("cover_wr", 1, "손목 덮개 (J5 모터 구멍), 바깥면이 바닥"),
    ("cap_j5", 1, "J5 볼 마개, 바깥면이 바닥"),
    ("arch_cover", 3, "베이스 아치 덮개 (4곳 중 3곳), 세워서 출력"),
]
LINKS = ["base_skirt", "base_deck", "clamp_a", "clamp_b", "turret", "upper_arm", "forearm_rear", "forearm_front", "wrist",
         "cover_ua_lo", "cover_ua_hi", "cover_ff", "cover_wr", "cap_j5", "arch_0", "arch_90", "arch_180", "arch_270"]
POSES = {  # 이름: [J1..J5] — 관절 한계(URDF) 안의 극단 자세 포함
    "영점": [0, 0, 0, 0, 0],
    "수평 뻗음": [45, 90, -90, 90, 60],
    "앞으로 접음": [-90, -100, 140, -90, -90],
    "뒤로 젖힘": [180, 60, -140, 45, 120],
}
SEATS = ["seat_j1_housing", "seat_j1_motor", "seat_j1_flange", "seat_deck", "seat_j2_housing", "seat_j2_motor",
         "seat_j2_flange", "seat_j3_housing", "seat_j3_motor", "seat_j3_flange", "seat_j4_housing", "seat_j4_motor",
         "seat_j4_flange", "seat_j5_flange", "seat_j5_housing", "seat_j5_motor", "seat_j6_housing", "seat_j6_motor",
         "seat_clamp_pad", "seat_cover_ua_lo", "seat_cover_ua_hi", "seat_cover_ff", "seat_cover_wr", "seat_cap_j5", "seat_arch"]
TMP = STL_DIR / "_check.stl"
STAGE_Q = [-30, 50, 50, 0, 40]   # 회차별 조립 그림 arm_stage{1~4}.png: 1회차만 / +2회차 / +3회차 / +덮개 (없는 부품은 옅은 파랑)
STAGE_CAM = {"a": "--camera=0,0,0,68,0,325,0", "b": "--camera=0,0,0,68,0,145,0"}   # 상완 바깥(-Y) 쪽 / 손목 덮개(+Y) 쪽


def q_arg(q):
    return ["-D", f"Q=[{','.join(str(v) for v in q)}]"]


def overlap(part, extra=()):
    """검사 형상의 부피 [mm³]. 비어 있으면 0."""
    if TMP.exists():
        TMP.unlink()
    code, log = openscad(part, TMP, ["-D", "BUMP=0", *extra], scad=SCAD)   # 덮개 탭의 혹(일부러 눌리는 간섭)은 빼고 검사
    if TMP.exists() and TMP.stat().st_size > 0:
        vol = volume_cm3(read_stl(TMP)) * 1000
        TMP.unlink()
        return vol
    if "empty" in log.lower():
        return 0.0
    raise RuntimeError(f"{part} 실행 오류\n{log}")


def bed_fit(tri):
    """출력 방향 그대로: 높이와 바닥 윤곽(볼록 껍질)을 0~90° 돌려 가며 들어가는 가장 작은 프린터."""
    pts = tri.reshape(-1, 3)
    h = pts[:, 2].max() - pts[:, 2].min()
    xy = np.unique(np.round(pts[:, :2], 2), axis=0)
    for name, (X, Y, Z) in sizing.PRINTERS.items():
        X, Y, Z = X - 2 * sizing.MARGIN, Y - 2 * sizing.MARGIN, Z - 2 * sizing.MARGIN
        if h > Z:
            continue
        for a in np.radians(np.arange(0, 90.5, 1)):
            c, s = math.cos(a), math.sin(a)
            r = xy @ np.array([[c, -s], [s, c]])
            w, d = r.max(0) - r.min(0)
            if (w <= X and d <= Y) or (w <= Y and d <= X):
                return name, round(math.degrees(a))
    return "출력 불가", None


def bolt_schedule():
    log = subprocess.run(["openscad", "-D", 'PART="bolt_schedule"', "-o", str(TMP), str(SCAD)],
                         capture_output=True, text=True).stderr
    TMP.unlink(missing_ok=True)
    return [(n, int(m), float(l), int(q)) for n, m, l, q in re.findall(r'BOLT\|([^|]+)\|(\d+)\|([\d.]+)\|(\d+)', log)]


def run_checks():
    ok = True
    print("== 간섭 검사 (링크 하나 vs 나머지 전부, 0 mm³ 이어야 정상) ==")
    for pose, q in POSES.items():
        bad = []
        for link in LINKS:
            v = overlap("clash", [*q_arg(q), "-D", f'LINK="{link}"'])
            if v >= 0.01:
                bad.append(f"{link} {v:.1f} mm³")
        ok &= not bad
        print(f"  {pose:8s} {q}  " + ("OK" if not bad else "겹침! " + ", ".join(bad)))

    v = overlap("bolts")
    ok &= v < 0.01
    print(f"\n== 볼트 구멍 검사 (볼트 몸통·머리 vs 링크) ==  {'OK' if v < 0.01 else '겹침!'}  ({v:.3f} mm³)")

    print("\n== 접촉 검사 (맞닿는 면을 0.2 mm 밀어 넣었을 때 겹침, 0 보다 커야 정상) ==")
    for s in SEATS:
        v = overlap(s)
        ok &= v > 1.0
        print(f"  {s:18s} {'OK' if v > 1.0 else '떠 있음!'}  ({v:8.1f} mm³)")
    return ok


def stage_sheets():
    """arm_stage{k}a/b.png 두 방향을 옆으로 붙이고 제목을 단다 -> arm_stage{k}.png"""
    from PIL import Image, ImageDraw, ImageFont
    titles = {1: "1회차만 — 볼트 없이 올려 본 모습", 2: "1·2회차 — 감속기 6개·J1·J2 모터·뼈대 조립",
              3: "1·2·3회차 — 모든 모터·그리퍼 서보 (덮개 없음)", 4: "덮개까지 — 상완·전완·손목 덮개, J5 마개, 베이스 아치 3곳"}
    font = next((ImageFont.truetype(f, 40) for f in ("/System/Library/Fonts/AppleSDGothicNeo.ttc", "/Library/Fonts/Arial Unicode.ttf")
                 if Path(f).exists()), ImageFont.load_default())
    from PIL import ImageChops
    imgs = {(k, s): Image.open(HERE / f"arm_stage{k}{s}.png").convert("RGB") for k in titles for s in "ab"}
    box = {}
    for s in "ab":   # 같은 방향 그림 4장의 내용 범위를 합쳐 똑같이 자른다 (회차끼리 겹쳐 비교되게)
        bg = Image.new("RGB", imgs[(1, s)].size, imgs[(1, s)].getpixel((2, 2)))
        bbs = [ImageChops.difference(imgs[(k, s)], bg).convert("L").point(lambda v: 255 if v > 12 else 0).getbbox() for k in titles]
        m = 30
        box[s] = (max(0, min(b[0] for b in bbs) - m), max(0, min(b[1] for b in bbs) - m),
                  min(bg.width, max(b[2] for b in bbs) + m), min(bg.height, max(b[3] for b in bbs) + m))
    for k, title in titles.items():
        a, b = (imgs[(k, s)].crop(box[s]) for s in "ab")
        sheet = Image.new("RGB", (a.width + b.width, max(a.height, b.height) + 80), a.getpixel((2, 2)))
        sheet.paste(a, (0, 80)); sheet.paste(b, (a.width, 80))
        d = ImageDraw.Draw(sheet)
        d.text((30, 20), title, fill=(30, 30, 30), font=font)
        if k < 3:
            d.text((sheet.width - 520, 20), "옅은 파랑 = 아직 없는 부품", fill=(70, 120, 190), font=font)
        sheet.save(HERE / f"arm_stage{k}.png")
        for s in "ab":
            (HERE / f"arm_stage{k}{s}.png").unlink()
        print(f"  arm_stage{k}.png: OK")


def ensure_qc():
    """빠른 교체 결합부 판 (toolchanger.scad qc_plates) — arm.scad 조립 장면·간섭 검사가 불러 쓴다 (QC = 1)."""
    out = HERE / "stl" / "toolchanger" / "qc_plates.stl"
    out.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(["openscad", "--backend=manifold", "-D", 'PART="qc_plates"', "-o", str(out), str(HERE / "toolchanger.scad")],
                       capture_output=True, text=True, cwd=HERE)
    if r.returncode != 0 or not out.exists():
        raise RuntimeError("qc_plates 만들기 실패 (gripper_build.py 를 먼저 돌렸는지 확인)\n" + r.stderr[-400:])


def main():
    ensure_qc()
    STL_DIR.mkdir(parents=True, exist_ok=True)
    if "--checks" not in sys.argv:
        print("== 부품 STL (출력 방향) ==")
        total_g = total_h = 0.0
        for name, qty, note in PARTS:
            out = STL_DIR / f"{name}.stl"
            code, log = openscad(name, out, scad=SCAD)
            if code != 0 or not out.exists():
                print(f"  {name}: 실패\n{log}")
                sys.exit(1)
            tri = read_stl(out)
            size = tri.reshape(-1, 3).max(0) - tri.reshape(-1, 3).min(0)
            g = filament_g(tri)
            printer, ang = bed_fit(tri)
            total_g += g * qty
            total_h += g * qty / GRAMS_PER_HOUR
            fit = f"{printer}" + (f" ({ang}° 돌림)" if ang else "")
            print(f"  {name:14s} x{qty}  {size[0]:5.0f} x {size[1]:5.0f} x {size[2]:4.0f} mm  "
                  f"{volume_cm3(tri):6.1f} cm³  {g:5.0f} g  {g / GRAMS_PER_HOUR:4.1f} h  {fit:22s} {note}")
        print(f"  합계 {total_g:.0f} g, 약 {total_h:.0f} 시간 (벽 3겹·채움 15% 기준)")

        print("\n== 볼트 목록 (이번 설계분) ==")
        for n, m, length, q in bolt_schedule():
            print(f"  {n:16s} M{m} x {math.ceil(length):3d}  {q}개")

    ok = run_checks()

    if "--checks" not in sys.argv:
        print("\n== 렌더 ==")
        views = (("zero", "assembly", [0, 0, 0, 0, 0], "--camera=0,0,0,75,0,35,0"),
                 ("pose", "assembly", [-30, 60, 45, 0, 45], "--camera=0,0,0,65,0,20,0"),
                 ("parts", "parts", [0, 0, 0, 0, 0], "--camera=0,0,0,40,0,10,0"),
                 ("wrist", "wrist_scene", [0, 0, 0, 0, 0], "--camera=0,0,0,70,0,140,0"),
                 *[(f"stage{k}{side}", "assembly", STAGE_Q, cam) for k in (1, 2, 3, 4) for side, cam in STAGE_CAM.items()])
        for view, part, q, cam in views:
            out = HERE / f"arm_{view}.png"
            stage = ["-D", f"STAGE={view[5]}"] if view.startswith("stage") else ["-D", "STAGE=3"]
            code, log = openscad(part, out, [*q_arg(q), *stage, "--imgsize=1600,1200", cam, "--viewall", "--autocenter",
                                             "--projection=p", "--colorscheme=Tomorrow"], scad=SCAD)
            print(f"  {out.name}: {'OK' if code == 0 else log}")
        stage_sheets()
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
