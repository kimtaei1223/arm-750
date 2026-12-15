"""설명서 쪽: 7축으로 만들 때만 — 상완 비틀기 J3 (cad/arm.scad AX7 = 1, 영점 자세)."""
from mlib import Page, PW
from pages_arm import grid_steps, o, nw, c, arr, RED_OUT, A
from mlib import center, NEW, OLD
import numpy as np

S = lambda n: f"arm7/{n}"
def o7(n, v=(0, 0, 0)): return (S(n), OLD, v)
def n7(n, v=(0, 0, 0)): return (S(n), NEW, v)
def c7(n, v=(0, 0, 0)): return center(S(n), v)
def arr7(n, v, k=0.75):
    a = c7(n, v); return (a + np.asarray(v) * 0.15, a - np.asarray(v) * (k - 0.15))


def roll(no):
    p = Page("7축으로 만들 때만 — 상완 비틀기 관절 J3", "6축 상완(13쪽 3단계) 대신 이 쪽 1~6. 그다음은 15쪽 3단계(전완 뒤)부터 그대로. 상완 뒤 상자는 J3 노브 때문에 덮지 않는다", no)
    y_ = lambda h: (0, h, 0)
    z = lambda h: (0, 0, h)
    base = [o("turret"), o("red_j2_fixed"), o("motor_j2"), o("red_j2_out")]
    steps = [
        ("상완 뒤 <- J2 출력", base + [n7("upper_rear", y_(-90))], [(c7("upper_rear", y_(-90)), "상완 뒤")],
         [arr7("upper_rear", y_(-90))], -40, 70, "M5x10 x6 + 너트 6"),
        ("J3 모터를 상완 뒤 상자 안에", [o7("upper_rear"), n7("motor_jr", y_(-90))], [(c7("motor_jr", y_(-90)), "J3 모터 NEMA17-60\n(브레이크·노브 단 것)")],
         [arr7("motor_jr", y_(-90))], -40, 64, "M3x13 x4 (모터 암나사)"),
        ("J3 감속기를 상완 뒤 벽 위에", [o7("upper_rear"), o7("motor_jr"), n7("red_jr_fixed", z(70)), (S("red_jr_out"), RED_OUT, z(70))],
         [(c7("red_jr_fixed", z(70)), "J3 감속기 1:60\n(롤러 40개)")], [arr7("red_jr_fixed", z(70))], -40, 64, "M5x48 x6 + 너트 6"),
        ("상완 앞 <- J3 출력", [o7("upper_rear"), o7("red_jr_fixed"), o7("red_jr_out"), n7("upper_front", z(90))],
         [(c7("upper_front", z(90)), "상완 앞")], [arr7("upper_front", z(90))], -40, 64, "M5x10 x4 + 너트 4"),
        ("팔꿈치(J4) 모터·감속기를 상완 앞에", [o7("upper_front"), nw("motor_j3", y_(-80)), nw("red_j3_fixed", y_(70)), (A("red_j3_out"), RED_OUT, y_(70))],
         [(c("motor_j3", y_(-80)), "팔꿈치 모터 NEMA17-60"), (c("red_j3_fixed", y_(70)), "팔꿈치 감속기 1:60")],
         [arr("motor_j3", y_(-80)), arr("red_j3_fixed", y_(70))], -40, 70, "M3x13 x4 · M5x48 x6 + 너트 6"),
        ("상완 앞 덮개", [o7("upper_front"), o("motor_j3"), o("red_j3_fixed"), n7("cover_uf", y_(-60))],
         [(c7("cover_uf", y_(-60)), "상완 앞 덮개")], [arr7("cover_uf", y_(-60))], -40, 70, "볼트 없음 (눌러 끼움)"),
    ]
    y = grid_steps(p, steps, cols=3, text_h=330)
    p.text(40, y + 10, [
        "1  J2 출력 플랜지 옆 홈에 너트 6개 -> 상완 뒤의 둥근 판을 대고 M5x10 6개를 상자 안쪽에서.   2  J3 모터를 열린 -Y 쪽으로 넣어 벽 아랫면에 대고 M3x13 4개를 벽 위에서.",
        "3  벽 위에 감속기를 쌓는다 (9쪽 6단계, 고리 A 가 모터 앞면에 얹힘) -> 덮개 -> M5x48 6개 + 너트(모터 쪽).   4  J3 플랜지 홈에 너트 4개 -> 상완 앞 끝판을 얹고 M5x10 4개를 끝판 위에서.",
        "5  팔꿈치는 6축의 J3 와 같은 부품·순서 (15쪽 1·2단계) — 상완 대신 상완 앞의 벽에 단다.   6  덮개는 가장자리를 맞추고 손바닥으로 눌러 끼운다.",
        "!7축에서는 관절 이름이 하나씩 밀린다: J3 = 상완 비틀기(새 축), J4 = 팔꿈치, J5 = 전완 비틀기, J6 = 손목 꺾기, J7 = 손목 회전. 이 쪽 밖의 설명서는 6축 이름.",
        "!상완 비틀기(J3) 베어링은 작은 감속기라, 상완을 수평으로 오래 눕혀 두면 궤도가 눌린다. 쉬거나 보관할 때는 상완을 세워 둔다 (bearing_check.py).",
    ], size=23, width=PW - 100)
    return p
