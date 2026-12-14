"""ARM-750 1:1 작동 모형(전기 없이 손으로 구동) 설계 계산.

전장과 그리스를 뺀 모든 부품 — 모터 내부, 볼트·너트, 베어링, 그리퍼 서보까지 — 을 PLA로 출력한다.
  1) 모형 질량과 관절별 중력 토크
  2) 모터 뒤 손잡이로 돌릴 때 필요한 힘, 자세를 유지하는 데 필요한 브레이크 토크 (브레이크 설계·검사는 cad/brake_build.py)
  3) 출력 부품 전체 목록 -> mockup_parts.csv

모터 내부 치수(회전자 지름, 적층 길이, 베어링)는 공개 도면이 없어 일반적인 하이브리드 스테퍼 구조를 바탕으로 한 추정값이다.
외곽 치수(플랜지, 파일럿, 장착 구멍, 축)는 NEMA 규격값이다.
모든 부품은 노즐 0.4 로 출력한다 (2026-11-30 아이메이커 0.4 노즐만 가능 -> NEMA17 치·서보 기어·M3 나사를 굵게 다시 설계).

실행: python3 mockup.py
"""
import csv
import math
from collections import Counter, defaultdict
from pathlib import Path

import sizing

G = 9.81
PLA_DENSITY = 1.24          # g/cm^3
PRINT_FILL = 0.45           # 벽+채움을 고려한 출력물 유효 밀도 비율
ETA_FWD, ETA_BACK = 0.60, 0.60  # 프린팅 감속기 정방향/역구동 효율 (역구동이 클수록 자세 유지에 불리 -> 보수적으로 같게)

# ---------------------------------------------------------------------------
# 1. 프린팅 모터 사양
#   외곽: NEMA 규격 / 내부: 추정값 (실물 분해 실측으로 보정 권장)
# ---------------------------------------------------------------------------
MOTORS = {
    # 이름: 플랜지 W, 길이 L, 축 지름, 파일럿 지름, 장착 구멍 간격, 회전자 지름(추정), 적층 길이(추정), 내부 베어링(추정)
    "NEMA23-76": dict(W=56.4, L=76, shaft=8.0, pilot=38.1, holes=47.14, rotor=36.0, stack=50, bearing="608 (8x22x7)"),
    "NEMA23-56": dict(W=56.4, L=56, shaft=8.0, pilot=38.1, holes=47.14, rotor=36.0, stack=30, bearing="608 (8x22x7)"),
    "NEMA17-60": dict(W=42.3, L=60, shaft=5.0, pilot=22.0, holes=31.0, rotor=22.0, stack=40, bearing="625 (5x16x5)"),
    "NEMA17-40": dict(W=42.3, L=40, shaft=5.0, pilot=22.0, holes=31.0, rotor=22.0, stack=20, bearing="625 (5x16x5)"),
    "NEMA17-34": dict(W=42.3, L=34, shaft=5.0, pilot=22.0, holes=31.0, rotor=22.0, stack=14, bearing="625 (5x16x5)"),
}
ROTOR_TEETH, STATOR_POLES, TEETH_PER_POLE = 50, 8, 6
AIR_GAP_PRINT = 0.4  # 회전자-고정자 반경 방향 틈 [mm] (실물은 약 0.05 mm, 출력 공차 때문에 키움)


def printed_motor_mass(m):
    vol_cm3 = m["W"] ** 2 * m["L"] * 0.85 / 1000  # 모서리 모따기·내부 공간을 뺀 대략 부피
    return vol_cm3 * PLA_DENSITY * PRINT_FILL / 1000  # kg


CAD_DIR = Path(__file__).with_name("cad")


def cad_motor_kg(motor_name):
    """CAD 부품 STL(cad/stl/<모터>/)로 잰 프린팅 모터 무게 [kg] — 손잡이·브레이크 포함. STL 이 없으면 대략식.
    대략식은 CAD 보다 절반 가까이 가볍게 나와(NEMA17-60: 51 g vs 94 g) 중력 토크를 작게 잡는다."""
    from cad.build import PARTS, filament_g, read_stl
    files = list((CAD_DIR / "stl" / motor_name.lower().replace("-", "_")).glob("*.stl"))
    if not files:
        return printed_motor_mass(MOTORS[motor_name])
    qty = {n: q for n, q, _ in PARTS}
    return sum(filament_g(read_stl(f)) * qty.get(f.stem, 1) for f in files) / 1000


def cad_gripper_kg():
    """CAD 부품 STL(cad/stl/gripper/)로 잰 그리퍼 + 서보 모형 무게 [kg]. STL 이 없으면 어림값 15 g."""
    import sys
    sys.path.insert(0, str(CAD_DIR))
    from cad.build import filament_g, read_stl
    from gripper_build import PARTS as GRIP
    d = CAD_DIR / "stl" / "gripper"
    if not all((d / f"{n}.stl").exists() for n, *_ in GRIP):
        return 0.015
    return sum(filament_g(read_stl(d / f"{n}.stl")) * q for n, q, *_ in GRIP) / 1000


# ---------------------------------------------------------------------------
# 2. 모형 질량 예산: 실제 모터 질량을 프린팅 모터로 바꾸고, 가반하중은 0
# ---------------------------------------------------------------------------
JOINT_MOTOR = {j: v[0] for j, v in {**sizing.JOINTS, **sizing.FULL_PRINT_JOINTS}.items()}
REAL_MOTOR_KG = {k: v[1] for k, v in sizing.MOTORS.items()}


def mock_masses():
    swap = {  # sizing.MASSES 항목 -> 그 안에 들어 있는 모터
        "J3 actuator @elbow": JOINT_MOTOR["J3"],
        "forearm_rear + J4 actuator": JOINT_MOTOR["J4"],
        "J5 actuator": JOINT_MOTOR["J5"],
        "J6 actuator + flange": JOINT_MOTOR["J6"],
    }
    out = []
    for name, m, x in sizing.MASSES:
        if name in swap:
            motor = swap[name]
            m = m - REAL_MOTOR_KG[motor] + cad_motor_kg(motor)
        elif name == "gripper":
            m = m - 0.055 + cad_gripper_kg()  # STS3215 실물 약 55 g -> 프린팅 서보 + 그리퍼 (CAD)
        elif name.startswith("payload"):
            m = 0.0
        out.append((name, m, x))
    return out


# ---------------------------------------------------------------------------
# 3. 손 구동과 자세 유지
# ---------------------------------------------------------------------------
# 모터 뒤 축 손잡이 유효 지름 [m] — NEMA23 은 반지름 40 mm 크랭크, NEMA17 은 Ø35 노브
KNOB_DIAMETER = {"NEMA23": 0.080, "NEMA17": 0.035}
BRAKE_RADIUS = {"NEMA23": 0.01438, "NEMA17": 0.0130}  # 브레이크 디스크 유효 마찰 반지름 [m] (motor_core.scad BK_FACE_R1..BK_DISC_R)
MU_PLA = 0.30           # PLA-PLA 마찰계수 (그리스 없는 브레이크 면)
HOLD_SF = 2.0


def hand_drive_table():
    sizing.MASSES[:] = mock_masses()
    loads = sizing.joint_loads()
    joints = {**sizing.JOINTS, **sizing.FULL_PRINT_JOINTS}
    rows = []
    for j, (motor, _, ratio, _, _) in joints.items():
        t_out = loads[j][0]
        t_hold_motor = t_out * ETA_BACK / ratio            # 팔 무게가 모터 축을 되돌리려는 토크
        brake = t_hold_motor * HOLD_SF                      # 브레이크가 버텨야 할 토크
        r = BRAKE_RADIUS[motor[:6]]
        spring_n = brake / (2 * MU_PLA * r) if brake > 0 else 0.0   # 디스크 양면 마찰 -> 스프링 합력
        t_turn = t_out / (ratio * ETA_FWD) + brake          # 팔을 들어 올리며 돌릴 때 손잡이 토크
        finger_n = t_turn / (KNOB_DIAMETER[motor[:6]] / 2)
        turns_per_10deg = ratio * 10 / 360
        rows.append((j, motor, ratio, t_out, t_hold_motor * 1000, brake * 1000, spring_n, t_turn * 1000, finger_n, turns_per_10deg))
    return rows


# ---------------------------------------------------------------------------
# 4. 출력 부품 목록
# ---------------------------------------------------------------------------
# 모터는 cad/motor_core.scad + nema*.scad 로 설계 완료 (치수는 cad/build.py 가 내보낸 STL 외곽, 출력 방향).
MOTOR_PARTS = [  # STL, 이름, 1대당 수량, 비고
    ("front_bell", "전면 엔드벨 (플랜지·파일럿·베어링 시트·장착 암나사) [CAD]", 1, ""),
    ("rear_bell", "후면 엔드벨 (베어링 시트·커넥터 일체) [CAD]", 1, "드라이버 모형은 추후"),
    ("stator", "고정자 코어 (8극 x 6치, 적층 무늬) [CAD]", 1, ""),
    ("rotor_cup_a", "회전자 철심 컵 A [CAD]", 1, ""),
    ("rotor_cup_b", "회전자 철심 컵 B (반 피치 어긋남) [CAD]", 1, ""),
    ("magnet", "영구자석 링 [CAD]", 1, "자력 없음"),
    ("shaft", "축 (D컷) [CAD]", 1, "눕혀서 출력"),
    ("bearing", "축 베어링 (프린트 인 플레이스) [CAD]", 2, ""),
    ("wave_washer", "웨이브 와셔 [CAD]", 1, ""),
    ("coil_front", "권선 코일 셸 앞 [CAD]", 8, "구리색 권장"),
    ("coil_rear", "권선 코일 셸 뒤 [CAD]", 8, "구리색 권장"),
    ("bolt", "관통 볼트 [CAD]", 4, ""),
    ("crank", "손 구동 크랭크 [CAD]", 1, "모형 전용"),
    ("knob", "손 구동 노브 [CAD]", 1, "모형 전용"),
    # 자세 유지 브레이크 (J2·J3·J4·J5 모터만 — cad/brake_build.py 가 힘·토크·간섭 검사)
    ("bk_flange", "브레이크 마찰판 (기둥 일체) [CAD]", 1, ""),
    ("bk_disc", "브레이크 디스크 [CAD]", 1, "양면 마찰"),
    ("bk_hub", "브레이크 허브 [CAD]", 1, ""),
    ("bk_armature", "브레이크 아마추어 [CAD]", 1, "마찰면이 바닥"),
    ("bk_coil", "브레이크 코일 형상 [CAD]", 1, "구리색 권장"),
    ("bk_field", "브레이크 필드 몸체 [CAD]", 1, ""),
    ("bk_spring", "브레이크 압축 스프링 [CAD]", 4, "PLA 크리프 — 조절 마개로 보정"),
    ("bk_plug", "브레이크 스프링 조절 마개 [CAD]", 4, ""),
    ("bk_ring", "브레이크 수동 해제 링 [CAD]", 1, ""),
]


def motor_parts(motor_name, qty):
    key = motor_name.lower().replace("-", "_")
    nozzle = "0.4"   # NEMA17 도 치 폭 0.9 mm (36치) 로 굵힘
    p = f"모터 {motor_name}"
    rows = []
    for stl, name, n, note in MOTOR_PARTS:
        rel = f"{key}/{stl}"
        dims = stl_dims(rel)
        if dims is None:          # 크랭크·노브·브레이크 중 그 모터에 없는 것
            continue
        CAD_STL[(p, name)] = rel
        rows.append((p, name, qty * n, dims, nozzle, note))
    return rows


# 사이클로이드 감속기는 cad/cycloid_core.scad + cycloid_j*.scad 로 설계 완료.
# 편심 베어링은 원판에, 크로스 롤러 내륜은 출력 플랜지에 일체. 치수는 cycloid_build.py 가 내보낸 STL 외곽(출력 방향).
REDUCERS = [  # 그룹, 파일 키, 대수, 크로스 롤러 수
    ("감속기 J1 (핀리스 사이클로이드 1:20)", "j1", 1, 68),
    ("감속기 J2 (핀리스 사이클로이드 1:60)", "j2", 1, 52),
    ("감속기 J3 (핀리스 사이클로이드 1:60)", "j3", 1, 40),
    ("감속기 J4·J5 (핀리스 사이클로이드 1:20)", "j45", 2, 40),
]
REDUCER_PARTS = [  # STL, 이름, 1대당 수량 (None = 롤러 수), 비고
    ("housing", "하우징 (치 일체) [CAD]", 1, "고정 볼트가 덮개와 함께 링크 벽에 조인다"),
    ("flange", "출력 플랜지 (핀·크로스 롤러 내륜·가운데 베어링 일체) [CAD]", 1, "출력면이 베드, 가운데 조각은 따로"),
    ("disc_a", "사이클로이드 원판 A (편심 베어링 일체) [CAD]", 1, "고리는 따로 (insert_disc_a)"),
    ("disc_b", "사이클로이드 원판 B (로브 반 피치 어긋남) [CAD]", 1, "고리는 따로 (insert_disc_b)"),
    ("cam", "편심 캠 (모터 축 D컷 직결) [CAD]", 1, ""),
    ("insert_disc_a", "원판 A 가운데 고리 (따로 끼움) [CAD]", 1, "원판 A 구멍에 넣음"),
    ("insert_disc_b", "원판 B 가운데 고리 (따로 끼움) [CAD]", 1, "원판 B 구멍에 넣음"),
    ("insert_flange", "출력 플랜지 가운데 조각 (캠 저널에 접착) [CAD]", 1, "순간접착제"),
    ("outer_race", "크로스 롤러 외륜 반쪽 [CAD]", 2, "위쪽은 뒤집어 조립"),
    ("cover", "덮개 [CAD]", 1, ""),
    ("roller", "크로스 롤러 [CAD]", None, "리테이너 없이 꽉 채움, 축 ±45° 교대"),
]
CAD_STL = {}   # (그룹, 이름) -> cad/stl 아래 STL (print_priority.py 가 무게를 잴 때 쓴다)


def stl_dims(rel):
    from cad.build import read_stl
    path = Path(__file__).with_name("cad") / "stl" / f"{rel}.stl"
    if not path.exists():
        return None
    pts = read_stl(path).reshape(-1, 3)
    return tuple(round(float(v), 1) for v in pts.max(0) - pts.min(0))


def reducer_parts():
    parts = []
    for group, key, n, rollers in REDUCERS:
        for stl, name, qty, note in REDUCER_PARTS:
            rel = f"cycloid_{key}/{stl}"
            CAD_STL[(group, name)] = rel
            parts.append((group, name, n * (rollers if qty is None else qty), stl_dims(rel) or (1, 1, 1), "0.4", note))
    return parts


# J6 은 cad/planetary_j6.scad 로 설계 완료. 캐리어(= 툴 플랜지)는 하우징 안에 프린트 인 플레이스, 출력 베어링 일체.
def planetary_parts():
    p = "감속기 J6 (유성기어 1:5)"
    rows = [("housing", "링기어 하우징 + 캐리어·툴 플랜지 (프린트 인 플레이스) [CAD]", 1, "툴 면이 베드"),
            ("sun", "태양기어 12T [CAD]", 1, "모터 축 D컷 직결"),
            ("planet", "유성기어 18T [CAD]", 3, "")]
    out = []
    for stl, name, qty, note in rows:
        CAD_STL[(p, name)] = f"planetary_j6/{stl}"
        out.append((p, name, qty, stl_dims(f"planetary_j6/{stl}") or (1, 1, 1), "0.4", note))
    return out


# [CAD] = cad/arm.scad 로 설계를 마친 부품 (치수는 출력 방향 외곽). J1~J4 모터 마운트는 링크 벽에 일체.
ARM = [
    ("팔 구조", "상완 (upper_arm) [CAD]", 1, (300, 60, 50, 50), "0.4", "Prusa XL 대각선 배치, J3 모터 마운트 일체"),
    ("팔 구조", "전완 앞 (forearm_front) [CAD]", 1, (236, 90, 131), "0.4", ""),
    ("팔 구조", "어깨 터렛 [CAD]", 1, (150, 150, 152), "0.4", "J2 모터 마운트 일체"),
    ("팔 구조", "베이스 스커트 [CAD]", 1, (232, 232, 92), "0.4", ""),
    ("팔 구조", "베이스 상판 [CAD]", 1, (200, 200, 10), "0.4", "J1 모터 마운트 일체"),
    ("팔 구조", "전완 뒤 (forearm_rear) [CAD]", 1, (96, 100, 96), "0.4", "J4 모터 마운트 일체"),
    ("팔 구조", "손목 몸체 [CAD]", 1, (96, 76, 117), "0.4", "J5·J6 모터 마운트 일체, 툴 플랜지는 J6 캐리어"),
    ("팔 구조", "책상 클램프 [CAD]", 2, (122, 116, 20), "0.4", "베이스 바닥 플랜지를 위에서 누른다"),
    ("팔 구조", "클램프 나사 M8x90 [CAD]", 2, (30, 30, 105), "0.4", ""),
    ("팔 구조", "클램프 너트 M8 [CAD]", 2, (13, 15, 6.5), "0.4", ""),
    ("팔 구조", "클램프 패드 [CAD]", 2, (24, 24, 6), "0.4", ""),
    # 덮개: 실물에서 배선이 지나는 열린 면. 탭이 테두리 안쪽에 끼워지는 마찰 고정 (링크에 구멍 추가 없음).
    #       손 구동 자리는 덮지 않는다 — 전완 뒤(J4 노브)는 열어 두고, 베이스 아치는 4곳 중 3곳만.
    ("팔 구조", "덮개 상완 바깥 J2 쪽 [CAD]", 1, (120, 214, 11), "0.4", "바깥면이 바닥"),
    ("팔 구조", "덮개 상완 바깥 J3 쪽 (모터 구멍) [CAD]", 1, (111, 235, 11), "0.4", "바깥면이 바닥"),
    ("팔 구조", "덮개 전완 앞 [CAD]", 1, (70, 122, 11), "0.4", "바깥면이 바닥"),
    ("팔 구조", "덮개 손목 (J5 모터 구멍) [CAD]", 1, (96, 117, 11), "0.4", "바깥면이 바닥"),
    ("팔 구조", "덮개 J5 볼 마개 [CAD]", 1, (64, 64, 8.5), "0.4", "출력 볼트 머리 4개를 가림"),
    ("팔 구조", "덮개 베이스 아치 [CAD]", 3, (19, 90, 58), "0.4", "세워서 출력, J1 크랭크용 1곳은 열어 둠"),
]

# 볼트·너트는 cad/fasteners.scad 로 설계 완료. 종류·수량은 cad/fasteners_build.py 가 모든 설계에서 모아 쓴 목록.
# (모터 관통 볼트 M4·M2.5, 서보 케이스 M2, 클램프 M8 은 각 부품 묶음에 들어 있다)
def fastener_parts():
    path = Path(__file__).with_name("cad") / "stl" / "fasteners" / "fasteners.csv"
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines()[1:]:
        stl, m, length, qty = line.split(",")
        name = f"M{m} 볼트 x {length} [CAD]" if stl.startswith("bolt") else f"M{m} 너트 [CAD]"
        CAD_STL[("체결", name)] = f"fasteners/{stl}"
        out.append(("체결", name, int(qty), stl_dims(f"fasteners/{stl}") or (1, 1, 1), "0.4", ""))
    return out

# 그리퍼는 cad/gripper.scad 로 설계 완료. 서보 속 기어는 2단 1:6 (실물 1:345 대신), 모듈 0.8 -> 노즐 0.4.
GRIPPER_ROWS = [  # 그룹, STL, 이름, 수량, 노즐, 비고
    ("그리퍼", "adapter", "툴 플랜지 어댑터 (ISO 9409-1-31.5-4) [CAD]", 1, "0.4", ""),
    ("그리퍼", "body", "평행 그리퍼 몸체 (서보 칸 + 랙 레일) [CAD]", 1, "0.4", ""),
    ("그리퍼", "pinion", "피니언 16T [CAD]", 1, "0.4", "서보 25T 스플라인"),
    ("그리퍼", "slider", "랙 슬라이더 [CAD]", 2, "0.4", ""),
    ("그리퍼", "finger", "손가락 [CAD]", 2, "0.4", ""),
    ("그리퍼 서보 STS3215 모형", "case_bottom", "케이스 아래 덮개 [CAD]", 1, "0.4", ""),
    ("그리퍼 서보 STS3215 모형", "case_mid", "케이스 가운데 틀 + 기어 판 [CAD]", 1, "0.4", ""),
    ("그리퍼 서보 STS3215 모형", "case_top", "케이스 위 덮개 [CAD]", 1, "0.4", ""),
    ("그리퍼 서보 STS3215 모형", "case_screw", "케이스 나사 M2.5x32 [CAD]", 4, "0.4", ""),
    ("그리퍼 서보 STS3215 모형", "idler_pin", "중간 축 핀 [CAD]", 1, "0.4", ""),
    ("그리퍼 서보 STS3215 모형", "motor_cap", "코어리스 모터 브러시 캡 [CAD]", 1, "0.4", ""),
    ("그리퍼 서보 STS3215 모형", "motor_can", "코어리스 모터 캔 + 자석 심 [CAD]", 1, "0.4", ""),
    ("그리퍼 서보 STS3215 모형", "motor_rotor", "코어리스 모터 회전자 [CAD]", 1, "0.4", ""),
    ("그리퍼 서보 STS3215 모형", "motor_pinion", "모터 피니언 9T [CAD]", 1, "0.4", ""),
    ("그리퍼 서보 STS3215 모형", "idler", "중간 기어 22T+9T [CAD]", 1, "0.4", ""),
    ("그리퍼 서보 STS3215 모형", "output", "출력 기어 22T + 25T 스플라인 축 [CAD]", 1, "0.4", ""),
    ("그리퍼 서보 STS3215 모형", "encoder_chip", "자기 엔코더 IC 형상 [CAD]", 1, "0.4", "형상만"),
]


def gripper_parts():
    out = []
    for group, stl, name, qty, nozzle, note in GRIPPER_ROWS:
        CAD_STL[(group, name)] = f"gripper/{stl}"
        out.append((group, name, qty, stl_dims(f"gripper/{stl}") or (1, 1, 1), nozzle, note))
    return out


# 원판 A·B 의 이름에 '(편심 베어링 일체)'가 남아 있지만, 2026-11-30 부터 고리는 따로 출력한다 (insert_disc_a/b).
# 이름을 바꾸지 않는 까닭: 이미 신청한 1회차 목록(plates/prusaxl/submitted.json)과 이름으로 대조하기 때문.


def all_parts():
    parts = list(ARM)
    parts += reducer_parts()
    parts += planetary_parts()
    for motor, qty in Counter(JOINT_MOTOR.values()).items():
        parts += motor_parts(motor, qty)
    parts += fastener_parts() + gripper_parts()
    return parts


def printer_for(dims):
    shape = "stadium" if len(dims) == 4 else "box"
    for p in sizing.PRINTERS:
        if sizing.fits(shape, dims, p):
            return p
    return "출력 불가"


def main():
    print("== 모형 질량 ==")
    for name, motor in MOTORS.items():
        print(f"  프린팅 {name}: {cad_motor_kg(name) * 1000:.0f} g (CAD, 대략식 {printed_motor_mass(motor) * 1000:.0f} g, 실물 {REAL_MOTOR_KG[name] * 1000:.0f} g)")
    print(f"  프린팅 그리퍼 + 서보: {cad_gripper_kg() * 1000:.0f} g (CAD)")
    mm = mock_masses()
    print(f"  J2 이후 모형 질량 {sum(m for _, m, _ in mm):.2f} kg (실물 설계 {sum(m for _, m, _ in sizing.MASSES):.2f} kg)")

    print("\n== 손 구동과 자세 유지 (팔을 수평으로 편 최악 자세) ==")
    print(f"  {'관절':4s} {'모터':10s} {'감속':>5s} {'중력토크':>8s} {'축 되돌림':>9s} {'브레이크':>8s} {'스프링 합':>7s} {'손잡이':>8s} {'손가락힘':>8s} {'10°당 회전':>9s}")
    for j, motor, ratio, t_out, t_back, brake, spring, t_turn, finger, turns in hand_drive_table():
        print(f"  {j:4s} {motor:10s} 1:{ratio:<3d} {t_out:6.2f}Nm {t_back:7.1f}mNm {brake:6.1f}mNm {spring:6.1f} N {t_turn:6.1f}mNm {finger:6.2f} N {turns:7.2f}회")

    parts = all_parts()
    out = Path(__file__).with_name("mockup_parts.csv")
    by_group, by_printer, by_nozzle = defaultdict(int), defaultdict(int), defaultdict(int)
    with out.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["그룹", "부품", "수량", "치수(mm)", "프린터", "노즐", "비고"])
        for group, name, qty, dims, nozzle, note in parts:
            printer = printer_for(dims)
            w.writerow([group, name, qty, " x ".join(f"{d:g}" for d in dims), printer, nozzle, note])
            by_group[group.split(" (")[0].split(" ")[0]] += qty
            by_printer[printer] += qty
            by_nozzle["0.25" if nozzle.startswith("0.25") else "0.4"] += qty
        w.writerow([])
        w.writerow(["구매", "그리스 (리튬 또는 PTFE)", 1, "", "", "", "프린팅 제외 품목"])
        w.writerow(["제외", "전장 일체 (전원, CAN, 비상정지, 배선, 퓨즈), 드라이버 모형", "", "", "", "", "드라이버 모형은 추후"])

    print(f"\n== 출력 부품 ==  설계 {len(parts)}종, 총 {sum(by_group.values())}개")
    for g, n in by_group.items():
        print(f"  {g:8s} {n:5d}개")
    print("  프린터별: " + ", ".join(f"{p} {n}" for p, n in by_printer.items()))
    print("  노즐별:   " + ", ".join(f"{k} mm {n}" for k, n in by_nozzle.items()))
    print(f"저장: {out.name}")


if __name__ == "__main__":
    main()
