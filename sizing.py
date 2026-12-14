"""ARM-750 설계 계산 스크립트.

6축 3D 프린팅 로봇팔(작업 반경 750 mm)의
  1) 기구 치수, 2) 질량 예산과 관절 토크, 3) 모터·감속기 선정 검증,
  4) PLA 링크 처짐, 5) 크리에이티브팩토리 프린터별 출력 가능 여부
를 계산한다. 모든 값은 개략 설계용 가정값이므로 실제 부품 무게와 모터 데이터시트로 갱신해서 다시 돌린다.

실행: python3 sizing.py               (구매 베어링·강철 핀을 쓰는 원안)
      python3 sizing.py --full-print  (기구 부품을 모두 PLA로 출력하는 안)
"""
import math
import sys

G = 9.81

# ---------------------------------------------------------------------------
# 1. 기구 치수 [m]  (산업용 6축 구조: J1 요, J2 어깨, J3 팔꿈치, J4 전완 롤, J5 손목 피치, J6 손목 롤)
# ---------------------------------------------------------------------------
GEOM = {
    "base_h": 0.16,    # 책상 ~ J1 회전면 (J1 모터·크랭크가 베이스 상판 아래에 들어가는 높이, cad/arm.scad)
    "d1": 0.08,        # J1 회전면 ~ J2 축  (책상 ~ J2 축 = 0.24 그대로)
    "a2": 0.30,        # 상완: J2 축 ~ J3 축
    "d4_rear": 0.10,   # J3 축 ~ J4 출력 플랜지
    "d4_front": 0.20,  # J4 출력 플랜지 ~ J5 축  (J3 ~ 손목 중심 = 0.30)
    "d6": 0.09,        # J5 축 ~ 툴 플랜지
    "tcp": 0.06,       # 툴 플랜지 ~ 그리퍼 끝(TCP)
}
REACH_FLANGE = GEOM["a2"] + GEOM["d4_rear"] + GEOM["d4_front"] + GEOM["d6"]
REACH_TCP = REACH_FLANGE + GEOM["tcp"]

# ---------------------------------------------------------------------------
# 2. 질량 예산 [kg]  — 팔을 수평으로 편 자세에서 J2 축으로부터의 수평 거리 [m]
# ---------------------------------------------------------------------------
X_J3 = GEOM["a2"]
X_J5 = X_J3 + GEOM["d4_rear"] + GEOM["d4_front"]
MASSES = [
    # 이름,                      질량,  J2 축에서의 거리
    ("upper_arm (PLA)",           0.60, X_J3 / 2),
    ("J3 actuator @elbow",        1.00, X_J3),
    ("forearm_rear + J4 actuator", 0.70, X_J3 + 0.07),
    ("forearm_front (PLA)",       0.35, X_J3 + GEOM["d4_rear"] + 0.08),
    ("J5 actuator",               0.45, X_J5),
    ("J6 actuator + flange",      0.30, X_J5 + 0.05),
    ("gripper",                   0.30, X_J5 + GEOM["d6"] + 0.03),
    ("payload (rated)",           0.50, X_J5 + GEOM["d6"] + GEOM["tcp"]),
]
PAYLOAD_ECCENTRICITY = 0.03  # J6 축에서 물체 무게중심이 벗어난 거리 가정

# ---------------------------------------------------------------------------
# 3. 모터·감속기 후보 (일반적인 하이브리드 스테퍼 카탈로그 값)
# ---------------------------------------------------------------------------
MOTORS = {
    #            유지토크[Nm], 질량[kg], 회전자 관성[kg m^2]
    "NEMA23-76": (1.90, 1.15, 4.8e-5),
    "NEMA23-56": (1.26, 0.70, 2.8e-5),
    "NEMA17-60": (0.65, 0.50, 1.0e-5),
    "NEMA17-48": (0.55, 0.36, 0.82e-5),
    "NEMA17-40": (0.40, 0.28, 0.54e-5),
    "NEMA17-34": (0.26, 0.22, 0.34e-5),
}
ETA = {"cycloidal": 0.70, "planetary": 0.80}  # 3D 프린팅 감속기 효율 가정


def speed_derate(rpm):
    """스테퍼는 회전수가 오르면 토크가 떨어진다 (24~48V 폐루프 드라이버 기준 개략 곡선)."""
    return max(0.35, 0.80 - 0.0005 * rpm)


JOINTS = {
    # 관절: 모터, 감속기 종류, 감속비, 목표 관절속도[deg/s], 가속 시간[s]
    "J1": ("NEMA23-56", "cycloidal", 20, 90, 0.4),
    "J2": ("NEMA23-76", "cycloidal", 50, 60, 0.4),
    "J3": ("NEMA17-60", "cycloidal", 50, 60, 0.4),
    "J4": ("NEMA17-40", "cycloidal", 20, 120, 0.3),
    "J5": ("NEMA17-40", "cycloidal", 20, 120, 0.3),
    "J6": ("NEMA17-34", "planetary", 5, 180, 0.3),    # 손목 안 길이 제약으로 1단 1:5 (cad/planetary_j6.scad)
}
SAFETY = 1.5  # 요구 토크에 곱하는 안전계수

# 완전 프린팅안: 강철 링 핀·롤러·볼 베어링 대신 PLA 일체형 치형과 미끄럼 접촉을 쓰므로 효율이 떨어진다.
# 이를 J2·J3 감속비 상향(1:60)과 속도 하향(45°/s)으로 보상한다.
FULL_PRINT_ETA = {"cycloidal": 0.60, "planetary": 0.80}
FULL_PRINT_JOINTS = {
    "J2": ("NEMA23-76", "cycloidal", 60, 45, 0.4),
    "J3": ("NEMA17-60", "cycloidal", 60, 45, 0.4),
}
# 출력 핀(감속기 출력 플랜지와 일체 출력한 PLA 핀): 핀 수, 피치 반지름[m], 지름[m], 굽힘 레버[m]
OUTPUT_PINS = {"J2": (8, 0.030, 0.010, 0.006), "J3": (8, 0.020, 0.008, 0.004)}
PLA_ALLOWABLE = 20e6  # 반복 하중을 고려한 PLA 허용 굽힘응력 [Pa] (인장강도 약 50 MPa의 40%)


def output_pin_stress():
    """핀 절반이 동시에 하중을 나눠 받는다고 보고, 각 핀을 외팔보로 계산한 굽힘응력."""
    loads = joint_loads()
    out = []
    for j, (n, r, d, lever) in OUTPUT_PINS.items():
        tau_s, inertia = loads[j]
        _, _, ratio, vel_deg, t_acc = JOINTS[j]
        torque = tau_s + inertia * math.radians(vel_deg) / t_acc
        force = torque / (r * n / 2)
        stress = force * lever / (math.pi * d ** 3 / 32)
        out.append((j, torque, n, d * 1000, force, stress / 1e6, PLA_ALLOWABLE / stress))
    return out


def static_and_inertia(masses, x0):
    """x0보다 바깥쪽 질량들의 (중력 모멘트, 관성모멘트) — 점질량 근사."""
    tau, inertia = 0.0, 0.0
    for _, m, x in masses:
        if x > x0:
            tau += m * G * (x - x0)
            inertia += m * (x - x0) ** 2
    return tau, inertia


def joint_loads():
    loads = {}
    # J2, J3: 팔을 수평으로 편 최악 자세
    loads["J2"] = static_and_inertia(MASSES, 0.0)
    loads["J3"] = static_and_inertia(MASSES, X_J3)
    # J5: 손목 이후 질량
    loads["J5"] = static_and_inertia(MASSES, X_J5 - 1e-9)
    # J4: 손목을 90도 꺾었을 때 J5와 같은 레버가 J4 축에 걸린다
    loads["J4"] = loads["J5"]
    # J1: 중력 부하는 없고, 팔을 편 상태의 회전 관성만 (터렛 관성 0.02 가정)
    _, i1 = static_and_inertia(MASSES, 0.0)
    loads["J1"] = (0.0, i1 + 0.02)
    # J6: 편심된 물체 + 그리퍼 롤 관성
    m_pay = MASSES[-1][1]
    loads["J6"] = (m_pay * G * PAYLOAD_ECCENTRICITY, 0.002 + m_pay * PAYLOAD_ECCENTRICITY ** 2)
    return loads


def check_joints():
    loads = joint_loads()
    rows = []
    for j, (motor, kind, ratio, vel_deg, t_acc) in JOINTS.items():
        hold, _, rotor_j = MOTORS[motor]
        omega = math.radians(vel_deg)
        alpha = omega / t_acc
        rpm = vel_deg / 6.0 * ratio
        tau_s, inertia = loads[j]
        # 모터 회전자 관성도 감속비^2 배로 관절에 반영
        tau_dyn = (inertia + rotor_j * ratio ** 2) * alpha
        req = (tau_s + tau_dyn) * SAFETY
        cap = hold * speed_derate(rpm) * ratio * ETA[kind]
        rows.append((j, motor, f"{kind} 1:{ratio}", vel_deg, rpm, tau_s, tau_dyn, req, cap, cap / req))
    return rows


# ---------------------------------------------------------------------------
# 4. PLA 링크 처짐 (사각 중공 단면 외팔보, 링크 굽힘만 — 감속기 백래시·비틀림은 제외)
# ---------------------------------------------------------------------------
E_PLA = 3.0e9  # 출력 PLA 탄성계수 [Pa], 벽 4겹 이상·채움 40% 이상 가정


def rect_tube_I(b, h, t):
    return (b * h ** 3 - (b - 2 * t) * (h - 2 * t) ** 3) / 12.0


def tcp_deflection():
    # 상완: 폭 60, 높이(굽힘 방향) 80, 벽 4 mm
    ei_u = E_PLA * rect_tube_I(0.060, 0.080, 0.004)
    # 전완(앞): 폭 50, 높이 60, 벽 3.5 mm
    ei_f = E_PLA * rect_tube_I(0.050, 0.060, 0.0035)
    L_u = GEOM["a2"]
    L_f = GEOM["d4_front"]

    # 상완 끝(J3)에 걸리는 전단력과 모멘트
    f_u = sum(m for _, m, x in MASSES if x > X_J3) * G
    m_u, _ = static_and_inertia(MASSES, X_J3)
    d_u = f_u * L_u ** 3 / (3 * ei_u) + m_u * L_u ** 2 / (2 * ei_u)
    th_u = f_u * L_u ** 2 / (2 * ei_u) + m_u * L_u / ei_u
    lever_u = REACH_TCP - L_u

    # 전완(앞) 끝(J5)에 걸리는 전단력과 모멘트
    f_f = sum(m for _, m, x in MASSES if x >= X_J5) * G
    m_f, _ = static_and_inertia(MASSES, X_J5 - 1e-9)
    d_f = f_f * L_f ** 3 / (3 * ei_f) + m_f * L_f ** 2 / (2 * ei_f)
    th_f = f_f * L_f ** 2 / (2 * ei_f) + m_f * L_f / ei_f
    lever_f = GEOM["d6"] + GEOM["tcp"]

    return (d_u + th_u * lever_u) * 1000, (d_f + th_f * lever_f) * 1000


# ---------------------------------------------------------------------------
# 5. 프린터 출력 가능 여부
#   경북대 지산학연협력기술연구소 시작품제작터(복현캠퍼스 506동) 장비 상세 기준, 2026-10-30 확인.
#   https://www.dganchor.kr/page/apply/equipList.do — Prusa XL 은 2노즐(2색). 노즐 지름은 공개돼 있지 않음.
# ---------------------------------------------------------------------------
PRINTERS = {  # 이름: (X, Y, Z) [mm]
    "Prusa MK4": (250, 210, 220),
    "Bambu": (250, 250, 250),        # 모델명 미표기, 장비 상세의 최대 제작 크기
    "Prusa XL": (360, 360, 360),
}
MARGIN = 10  # 베드 가장자리 여유 [mm/변]

PARTS = [
    # 이름, 형상, 치수 [mm]
    #   box:     (길이, 폭, 높이)
    #   stadium: (축간 거리 c, 한쪽 끝 반지름 r1, 다른 쪽 끝 반지름 r2, 두께 h) — 양 끝이 둥근 링크
    # 팔 구조는 cad/arm.scad 의 출력 방향 외곽 치수
    ("upper_arm",        "stadium", (300, 60, 50, 50)),
    ("forearm_front",    "box",     (236, 90, 131)),
    ("shoulder_turret",  "box",     (150, 150, 152)),
    ("base_skirt",       "box",     (232, 232, 92)),
    ("base_deck",        "box",     (200, 200, 10)),
    ("forearm_rear",     "box",     (96, 100, 96)),
    ("wrist_body",       "box",     (110, 80, 80)),
    ("J2 cycloid housing", "box",   (130, 130, 46)),   # cad/cycloid_j2.scad
    ("cycloid disc",     "box",     (93, 93, 8)),
    ("tool_flange",      "box",     (63, 63, 15)),
    # 완전 프린팅안에서 추가되는 부품
    ("J1 printed cross-roller ring", "box", (170, 170, 30)),
    ("desk clamp",       "box",     (122, 116, 20)),
]


def fits(shape, dims, printer):
    X, Y, Z = (v - 2 * MARGIN for v in PRINTERS[printer])
    if shape == "box":
        l, w, h = dims
        # 눕힐 수 있는 모든 방향 중 하나라도 들어가면 OK. 얇은 판(두께가 짧은 변의 1/10 이하)은 눕혀서만 출력.
        flat_only = h <= 0.1 * min(l, w)
        for a, b, c in ((l, w, h),) if flat_only else ((l, w, h), (l, h, w), (w, h, l)):
            if (a <= X and b <= Y or a <= Y and b <= X) and c <= Z:
                return "flat"
        return None
    c, r1, r2, h = dims
    if h > Z:
        return None
    if c + r1 + r2 <= max(X, Y) and 2 * max(r1, r2) <= min(X, Y):
        return "flat"
    # 대각선 배치: 두 끝 원의 중심을 베드 대각선 위 양 모서리 쪽에 둔다
    diag_c = math.hypot(X - r1 - r2, Y - r1 - r2)
    if c <= diag_c:
        return f"diagonal (max c={diag_c:.0f})"
    return None


def assign_printers():
    out = []
    for name, shape, dims in PARTS:
        choice = None
        for p in PRINTERS:  # 작은 프린터부터 시도
            how = fits(shape, dims, p)
            if how:
                choice = (p, how)
                break
        out.append((name, shape, dims, choice))
    return out


def main():
    full_print = "--full-print" in sys.argv
    if full_print:
        ETA.update(FULL_PRINT_ETA)
        JOINTS.update(FULL_PRINT_JOINTS)
        print("[완전 프린팅안] 사이클로이드 효율 0.60, J2·J3 = 1:60 / 45°/s\n")

    print("== 1. 기구 치수 ==")
    for k, v in GEOM.items():
        print(f"  {k:9s} {v * 1000:5.0f} mm")
    print(f"  작업 반경: 플랜지 {REACH_FLANGE * 1000:.0f} mm / TCP {REACH_TCP * 1000:.0f} mm (J2 축 기준)")
    total = sum(m for _, m, _ in MASSES)
    print(f"\n== 2. 질량 예산 ==  J2 이후 합계 {total:.2f} kg (정격 가반하중 {MASSES[-1][1]} kg 포함)")

    print("\n== 3. 관절 토크 검증 ==  (요구 = (정적 + 가속) x 안전계수 1.5)")
    print(f"  {'관절':4s} {'모터':10s} {'감속':15s} {'속도':>7s} {'모터rpm':>7s} {'정적':>6s} {'가속':>6s} {'요구':>6s} {'가용':>6s} {'여유':>5s}")
    ok = True
    for j, motor, red, vel, rpm, ts, td, req, cap, margin in check_joints():
        flag = "OK" if margin >= 1.0 else "부족"
        ok &= margin >= 1.0
        print(f"  {j:4s} {motor:10s} {red:15s} {vel:5.0f}°/s {rpm:7.0f} {ts:6.2f} {td:6.2f} {req:6.2f} {cap:6.2f} {margin:5.2f} {flag}")
    print("  => 모든 관절 통과" if ok else "  => 부족한 관절 있음: 감속비나 모터를 키울 것")

    if full_print:
        print("\n  PLA 출력 핀 굽힘 (안전계수 제외 실하중)")
        for j, torque, n, d_mm, force, mpa, margin in output_pin_stress():
            flag = "OK" if margin >= 1.0 else "부족"
            print(f"  {j}: 토크 {torque:5.1f} Nm, 핀 {n}개 Ø{d_mm:.0f} -> 핀당 {force:5.0f} N, "
                  f"{mpa:5.1f} MPa (허용 대비 {margin:.2f}배) {flag}")

    du, df = tcp_deflection()
    print(f"\n== 4. PLA 링크 처짐 (TCP 기준) ==  상완 {du:.2f} mm + 전완 {df:.2f} mm = {du + df:.2f} mm")

    print("\n== 5. 부품별 프린터 배정 ==  (여유 10 mm/변)")
    for name, shape, dims, choice in assign_printers():
        where = f"{choice[0]} [{choice[1]}]" if choice else "출력 불가 — 분할 필요"
        print(f"  {name:20s} {str(dims):22s} -> {where}")


if __name__ == "__main__":
    main()
