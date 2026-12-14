"""7축 개념 설계 검산 (ARM-750 의 계산식 sizing.py 를 그대로 씀, 완전 프린팅안 기준).

관절 배치 (어깨 3 - 팔꿈치 1 - 손목 3, 사람 팔과 같음):
  J1 베이스 회전 / J2 어깨 / J3 상완 비틀기 (새 축) / J4 팔꿈치 / J5 전완 비틀기 / J6 손목 꺾기 / J7 손목 회전
상완 300 mm 를 '뒤 100 + 비틀기 관절 + 앞 200' 으로 나눈다 (전완과 같은 구성) -> 도달 거리 750 mm 그대로.
"""
import math
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import sizing as s

s.ETA = s.FULL_PRINT_ETA
G = s.G
X_ROLL = 0.11            # J2 축 ~ J3(비틀기) 출력면
X_ELBOW = 0.30           # J2 축 ~ J4(팔꿈치) 축
X_WRIST = X_ELBOW + 0.30
MASSES = [  # 실구동 기준 질량 [kg], J2 축에서 거리 [m] (팔을 수평으로 편 자세)
    ("upper_rear (PLA)",            0.30, 0.04),
    ("J3 roll actuator",            1.00, 0.08),    # NEMA17-60 + 사이클로이드 1:60 (팔꿈치와 같은 급)
    ("upper_front (PLA)",           0.40, 0.20),
    ("J4 elbow actuator",           1.00, X_ELBOW),
    ("forearm_rear + J5 actuator",  0.70, X_ELBOW + 0.07),
    ("forearm_front (PLA)",         0.35, X_ELBOW + 0.18),
    ("J6 actuator",                 0.45, X_WRIST),
    ("J7 actuator + flange",        0.30, X_WRIST + 0.05),
    ("gripper",                     0.30, X_WRIST + 0.12),
    ("payload (rated)",             0.50, X_WRIST + 0.15),
]
JOINTS = {  # 모터, 감속기, 감속비, 속도 [deg/s], 가속 시간 [s]
    "J1": ("NEMA23-56", "cycloidal", 20, 90, 0.4),
    "J2": ("NEMA23-76", "cycloidal", 60, 45, 0.4),
    "J3": ("NEMA17-60", "cycloidal", 60, 45, 0.4),   # 새 축: 상완 비틀기
    "J4": ("NEMA17-60", "cycloidal", 60, 45, 0.4),
    "J5": ("NEMA17-40", "cycloidal", 20, 120, 0.3),
    "J6": ("NEMA17-40", "cycloidal", 20, 120, 0.3),
    "J7": ("NEMA17-34", "planetary", 5, 180, 0.3),
}
si = s.static_and_inertia
loads = {"J2": si(MASSES, 0.0), "J4": si(MASSES, X_ELBOW)}
loads["J3"] = loads["J4"]                      # 팔꿈치를 90° 굽혀 옆으로 든 자세: 팔꿈치와 같은 레버가 비틀기 축에 걸린다
loads["J6"] = si(MASSES, X_WRIST - 1e-9)
loads["J5"] = loads["J6"]
loads["J1"] = (0.0, si(MASSES, 0.0)[1] + 0.02)
loads["J7"] = (0.5 * G * 0.03, 0.002 + 0.5 * 0.03 ** 2)
OLD = {"J2": s.static_and_inertia(s.MASSES, 0.0)[0]}
print("== 7축 관절 검산 (완전 프린팅, 안전계수 1.5 포함) ==")
ok = True
for j, (motor, kind, ratio, vel, t_acc) in JOINTS.items():
    hold, _, rotor_j = s.MOTORS[motor]
    alpha = math.radians(vel) / t_acc
    rpm = vel / 6.0 * ratio
    tau_s, inertia = loads[j]
    req = (tau_s + (inertia + rotor_j * ratio ** 2) * alpha) * s.SAFETY
    cap = hold * s.speed_derate(rpm) * ratio * s.ETA[kind]
    ok &= cap >= req
    print(f"  {j} {motor:10s} {kind} 1:{ratio:<3d} 정적 {tau_s:5.2f} Nm  필요 {req:5.2f}  가능 {cap:5.2f}  여유 {cap / req:4.2f}배 {'OK' if cap >= req else '부족'}")
print(f"  J2 정적 토크: 6축 {OLD['J2']:.2f} -> 7축 {loads['J2'][0]:.2f} Nm (+{loads['J2'][0] - OLD['J2']:.2f})")
print(f"  움직이는 질량(J2 이후): {sum(m for _, m, _ in MASSES):.2f} kg, 도달 거리 TCP {X_WRIST + 0.15:.2f} m")
print("전체:", "OK" if ok else "부족한 관절 있음")
