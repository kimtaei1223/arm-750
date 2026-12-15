"""크로스 롤러 베어링 (전부 PLA) 하중 개략 검산 — 6축·7축.

가정 (보수적이지 않은 '어림' 값이니 실제 조립 후 유격으로 확인할 것):
  - 롤러는 ±45° 번갈아, 기울이는 모멘트 M 은 롤러의 절반이 cos 분포로 받는다:  Q_M = 4 M / (n R cos45)
  - 지름·축 방향 힘 F 는 롤러 n/4 개가 나눠 받는다:                         Q_F = 4 F / (n cos45)
  - 롤러-궤도 접촉은 PLA-PLA 선접촉 (Hertz):  p = sqrt(Q E* / (pi L r)),  E* = E / (2 (1 - nu^2))
  - 허용 접촉 압력 40 MPa (PLA 압축 항복 약 60 MPa 의 2/3, 느린 손 구동 가정). 넘으면 궤도가 눌려 유격이 생길 수 있음.
  - 하중: 팔을 수평으로 편 최악 자세, 가반하중 0.5 kg 포함, 동적 계수 1.5 (sizing.SAFETY)
"""
import math
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import sizing as s

E, NU, P_ALLOW = 3.0e9, 0.35, 40e6
E_STAR = E / (2 * (1 - NU ** 2))
G = 9.81
# 크로스 롤러 [피치 반지름 m, 롤러 지름 m, 롤러 길이 m, 개수] (cad/cycloid_*.scad)
BIG = (0.045, 0.005, 0.0048, 52)        # J2 (cycloid_core 기본값)
J1 = (0.059, 0.005, 0.0048, 68)
SMALL = (0.029, 0.004, 0.0038, 40)      # J3·J4·J5 (RED_S)


def check(name, brg, M, F, k=None):
    R, d, L, n = brg
    c45 = math.cos(math.radians(45))
    q = (4 * M / (n * R * c45) + 4 * F / (n * c45)) * (s.SAFETY if k is None else k)
    p = math.sqrt(q * E_STAR / (math.pi * L * d / 2))
    return name, M, F, q, p / 1e6, P_ALLOW / p


def moment(masses, x0):
    return sum(m * G * (x - x0) for _, m, x in masses if x > x0), sum(m * G for _, m, x in masses if x > x0)


def main(bare=False):
    """bare = True: 가반하중 없이 손으로 천천히 (동적 계수 1)"""
    rows = []
    strip = (lambda ms: [x for x in ms if not x[0].startswith("payload")]) if bare else (lambda ms: ms)
    k = 1.0 if bare else None
    m6 = strip(s.MASSES)
    tau, w = moment(m6, 0.0)
    rows.append(check("J1 (베이스 회전)", J1, tau, w + 2.2 * G, k))                 # 팔 전체가 기울이는 모멘트 + 터렛
    rows.append(check("J2 (어깨) — 상완이 0.12 m 비켜 있음", BIG, w * 0.12, w, k))
    _, w3 = moment(m6, s.X_J3)
    rows.append(check("6축 J3 (팔꿈치) — 전완이 0.07 m 비켜 있음", SMALL, w3 * 0.07, w3, k))
    t4, w4 = moment(m6, s.X_J3 + 0.10)
    rows.append(check("6축 J4 (전완 비틀기)", SMALL, t4, w4, k))
    sys.path.insert(0, str(Path(__file__).resolve().parent / "arm7"))
    import sizing7 as s7   # noqa: E402  (실행하면 검산표를 먼저 찍는다)
    tr, wr = moment(strip(s7.MASSES), s7.X_ROLL)
    rows.append(check("7축 J3 (상완 비틀기)", SMALL, tr, wr, k))
    print("\n== 크로스 롤러 접촉 압력 (허용 40 MPa 가정) — " + ("빈손, 손으로 천천히 (동적 계수 1)" if bare else "가반하중 0.5 kg, 동적 계수 1.5") + " ==")
    for name, M, F, q, p, r in rows:
        print(f"  {name:34s} M {M:5.1f} Nm  F {F:5.1f} N  롤러 1개 {q:5.0f} N  접촉 {p:4.0f} MPa  여유 {r:4.2f}배  {'OK' if r >= 1 else '부족'}")
    return rows


if __name__ == "__main__":
    main()
    main(bare=True)
