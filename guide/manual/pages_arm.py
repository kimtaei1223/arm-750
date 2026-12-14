"""설명서 쪽: 팔 몸체 조립 (영점 자세, 팔이 위로 선 모습). 단계마다 새 부품은 주황, 이미 달린 것은 회색, 화살표 = 넣는 방향."""
import numpy as np
from mlib import Page, fig, center, NEW, OLD, PW

A = lambda n: f"arm/{n}"
RED_OUT = "#8a96a3"


def grid_steps(p, steps, cols=3, top=140, ph=None, text_h=260):
    """steps: [(제목, items, labels, arrows, az, el)]"""
    rows = (len(steps) + cols - 1) // cols
    W = (PW - 40 - 20 * (cols - 1)) // cols
    H = ph or (1700 - top - text_h - 20) // rows
    for i, st in enumerate(steps):
        cap, items, labs, arr, az, el = st[:6]
        tag = st[6] if len(st) > 6 else None
        x, y = 20 + (i % cols) * (W + 20), top + (i // cols) * H
        p.panel(x, y, W, H, fig(items, (W, H - 50), az=az, el=el, labels=labs, arrows=arr, margin=60, lab_size=22), cap, i + 1, tag)
    return top + rows * H


def o(n, v=(0, 0, 0)): return (A(n), OLD, v)
def nw(n, v=(0, 0, 0)): return (A(n), NEW, v)
def c(n, v=(0, 0, 0)): return center(A(n), v)
def arr(n, v, k=0.75):
    """부품 n 이 v 만큼 떨어져 있다가 제자리로 들어가는 화살표"""
    a = c(n, v); return (a + np.asarray(v) * 0.15, a - np.asarray(v) * (k - 0.15))


def base(no):
    p = Page("팔 ① 베이스와 J1 (책상 위 회전)", "볼트는 모두 출력 볼트. 손으로 돌다 멈추면 1/4바퀴만 더 — 세게 조이면 나사산이 뭉개진다", no)
    z = lambda h: (0, 0, h)
    steps = [
        ("스커트 <- 상판", [o("base_skirt"), nw("base_deck", z(70))],
         [(c("base_skirt"), "베이스 스커트"), (c("base_deck", z(70)), "베이스 상판")], [arr("base_deck", z(70))], -35, 58, "M5x15 x8 + 너트 8"),
        ("J1 모터를 상판 아래에", [o("base_skirt"), o("base_deck"), nw("motor_j1", z(-60))],
         [(c("motor_j1", z(-60)), "J1 모터 NEMA23-56\n(크랭크가 아래)")], [arr("motor_j1", z(-60))], -35, 58, "M5x15 x4 (모터 암나사)"),
        ("J1 감속기를 상판 위에 쌓기", [o("base_skirt"), o("base_deck"), o("motor_j1"), nw("red_j1_fixed", z(70)), (A("red_j1_out"), RED_OUT, z(70))],
         [(c("red_j1_fixed", z(70)), "J1 감속기 (쌓는 법은\n감속기 쪽)")], [arr("red_j1_fixed", z(70))], -35, 58, "M5x60 x8 + 너트 8"),
        ("어깨 터렛 <- J1 출력", [o("base_skirt"), o("base_deck"), o("red_j1_fixed"), o("red_j1_out"), nw("turret", z(90))],
         [(c("turret", z(90)), "어깨 터렛")], [arr("turret", z(90))], -35, 58, "M5x14 x8 + 너트 8"),
    ]
    y = grid_steps(p, steps, cols=4, text_h=420)
    p.text(40, y + 10, [
        "1  너트 8개(M5)를 스커트 안쪽 턱의 홈에 아래에서 밀어 넣는다 -> 상판을 얹고 M5x15 8개를 위에서 조인다.",
        "2  J1 모터를 스커트 안으로 넣어 상판 아랫면에 대고, M5x15 4개를 상판 위(감속기 자리)에서 모터 앞 암나사로 조인다. 머리는 상판에 묻힌다.",
        "3  모터 축을 가운데로 오게 하고 감속기를 상판 위에서 쌓는다 (9쪽 감속기 6단계). 덮개까지 얹은 뒤 M5x60 8개: 덮개 -> 하우징 -> 상판 -> 아래 너트.",
        "4  J1 출력 플랜지 옆 홈 8곳에 M5 너트를 밀어 넣는다 -> 터렛을 얹고 M5x14 8개를 터렛 위에서 너트로.",
        "!확인: 아치 창으로 손을 넣어 J1 크랭크를 돌리면 터렛이 천천히 돈다 (크랭크 20바퀴 = 터렛 1바퀴).",
    ], size=25, width=PW - 100)
    return p


def shoulder(no):
    p = Page("팔 ② 어깨 J2 와 상완", "J2 축은 옆(앞뒤) 방향. 모터는 터렛 벽 뒤, 감속기는 벽 앞, 상완은 감속기 바깥에 붙는다", no)
    y_ = lambda h: (0, h, 0)
    steps = [
        ("J2 모터를 터렛 벽 뒤에", [o("base_skirt"), o("base_deck"), o("red_j1_fixed"), o("turret"), nw("motor_j2", y_(90))],
         [(c("motor_j2", y_(90)), "J2 모터 NEMA23-76\n(브레이크 달린 것)")], [arr("motor_j2", y_(90))], -150, 70, "M5x15 x4 (모터 암나사)"),
        ("J2 감속기를 벽 앞에 쌓기", [o("base_deck"), o("red_j1_fixed"), o("turret"), o("motor_j2"), nw("red_j2_fixed", y_(-80)), (A("red_j2_out"), RED_OUT, y_(-80))],
         [(c("red_j2_fixed", y_(-80)), "J2 감속기 1:60")], [arr("red_j2_fixed", y_(-80))], -40, 70, "M5x60 x6 + 너트 6"),
        ("상완 <- J2 출력", [o("base_deck"), o("red_j1_fixed"), o("turret"), o("motor_j2"), o("red_j2_fixed"), o("red_j2_out"), nw("upper_arm", y_(-90))],
         [(c("upper_arm", y_(-90)), "상완")], [arr("upper_arm", y_(-90))], -40, 70, "M5x10 x6 + 너트 6"),
    ]
    y = grid_steps(p, steps, cols=3, text_h=380)
    p.text(40, y + 10, [
        "1  J2 모터(브레이크·크랭크까지 단 것)를 터렛 벽 뒤에 대고, M5x15 4개를 벽 앞(감속기 쪽)에서 모터 앞 암나사로.",
        "2  벽 앞에 감속기를 쌓는다 (9쪽 감속기 6단계, 롤러 52개). 덮개까지 얹고 M5x60 6개: 덮개 -> 하우징 -> 벽 -> 모터 쪽 너트.",
        "3  J2 출력 플랜지 옆 홈 6곳에 M5 너트 -> 상완의 둥근 끝을 플랜지에 대고 M5x10 6개를 상완 안쪽에서.",
        "!상완이 무겁다: 브레이크를 잠근 상태로 작업하고, 상완을 단 뒤에는 손으로 받치면서 해제 링을 돌린다.",
    ], size=25, width=PW - 100)
    return p


def elbow(no):
    p = Page("팔 ③ 팔꿈치 J3 · 전완 J4", "J3: 상완 끝 (옆 방향 축) / J4: 전완 뒤 위쪽 (팔 길이 방향 축, 전완을 비튼다)", no)
    y_ = lambda h: (0, h, 0)
    z = lambda h: (0, 0, h)
    steps = [
        ("J3 모터를 상완 바깥에", [o("upper_arm"), nw("motor_j3", y_(-80))], [(c("motor_j3", y_(-80)), "J3 모터 NEMA17-60")],
         [arr("motor_j3", y_(-80))], -40, 72, "M3x13 x4 (모터 암나사)"),
        ("J3 감속기를 상완 안쪽에", [o("upper_arm"), o("motor_j3"), nw("red_j3_fixed", y_(70)), (A("red_j3_out"), RED_OUT, y_(70))],
         [(c("red_j3_fixed", y_(70)), "J3 감속기 1:60")], [arr("red_j3_fixed", y_(70))], -40, 72, "M5x48 x6 + 너트 6"),
        ("전완 뒤 <- J3 출력", [o("upper_arm"), o("motor_j3"), o("red_j3_fixed"), o("red_j3_out"), nw("forearm_rear", y_(90))],
         [(c("forearm_rear", y_(90)), "전완 뒤")], [arr("forearm_rear", y_(90))], -40, 72, "M5x10 x4 + 너트 4"),
        ("J4 모터를 전완 뒤 안에", [o("forearm_rear"), nw("motor_j4", z(-90))], [(c("motor_j4", z(-90)), "J4 모터 NEMA17-40")],
         [arr("motor_j4", z(-90))], -35, 62, "M3x13 x4 (모터 암나사)"),
        ("J4 감속기를 전완 뒤 위에", [o("forearm_rear"), o("motor_j4"), nw("red_j4_fixed", z(60)), (A("red_j4_out"), RED_OUT, z(60))],
         [(c("red_j4_fixed", z(60)), "J4 감속기 1:20")], [arr("red_j4_fixed", z(60))], -35, 62, "M5x48 x6 + 너트 6"),
        ("전완 앞 <- J4 출력", [o("forearm_rear"), o("red_j4_fixed"), o("red_j4_out"), nw("forearm_front", z(70))],
         [(c("forearm_front", z(70)), "전완 앞")], [arr("forearm_front", z(70))], -35, 62, "M5x10 x4 + 너트 4"),
    ]
    y = grid_steps(p, steps, cols=3, text_h=330)
    p.text(40, y + 10, [
        "1  J3 모터: 상완 바깥에서 대고 M3x13 4개를 상완 안쪽(감속기 쪽)에서.   2  J3 감속기 (롤러 40개) -> M5x48 6개 + 너트 (모터 쪽).",
        "3  J3 출력 플랜지 옆 홈에 너트 4개 -> 전완 뒤를 대고 M5x10 4개.   4  J4 모터를 전완 뒤 아래에서 넣어 벽 아랫면에 -> M3x13 4개를 벽 위에서.",
        "5  J4 감속기를 벽 위에 쌓기 (고리 A 가 모터 앞면에 얹히는지 확인) -> M5x48 6개 + 너트.   6  J4 플랜지 홈에 너트 4개 -> 전완 앞을 얹고 M5x10 4개.",
        "!J3 감속기를 쌓는 동안 상완이 돌지 않게 J2 브레이크를 잠가 둔다.",
    ], size=24, width=PW - 100)
    return p


def wrist(no):
    p = Page("팔 ④ 손목 J5 · J6 와 그리퍼", "손목 하나에 J5(옆 방향 축)와 J6(손목 끝 회전) 모터 2개가 들어간다. 손목을 먼저 따로 꾸린 뒤 전완 앞에 단다", no)
    y_ = lambda h: (0, h, 0)
    z = lambda h: (0, 0, h)
    W = ["wrist", "motor_j5", "red_j5_fixed", "red_j5_out", "motor_j6", "red_j6"]
    steps = [
        ("J5 모터를 손목 안에", [o("wrist"), nw("motor_j5", y_(90))], [(c("motor_j5", y_(90)), "J5 모터 NEMA17-40")], [arr("motor_j5", y_(90))], -150, 68, "M3x13 x4 (모터 암나사)"),
        ("J5 감속기를 손목 J5 벽 바깥에", [o("wrist"), o("motor_j5"), nw("red_j5_fixed", y_(-70)), (A("red_j5_out"), RED_OUT, y_(-70))],
         [(c("red_j5_fixed", y_(-70)), "J5 감속기 1:20")], [arr("red_j5_fixed", y_(-70))], -40, 68, "M5x48 x6 + 너트 6"),
        ("J6 모터 + 유성기어", [o("wrist"), o("motor_j5"), o("red_j5_fixed"), nw("motor_j6", y_(90)), nw("red_j6", z(50))],
         [(c("motor_j6", y_(90)), "J6 모터 NEMA17-34"), (c("red_j6", z(50)), "J6 유성기어 1:5")], [arr("motor_j6", y_(90)), arr("red_j6", z(50))], -150, 64, "M3x13 x4 · M5x11 x4"),
        ("손목 묶음 -> 전완 앞", [o("forearm_front"), o("red_j4_out")] + [nw(n, y_(110)) for n in W],
         [(c("wrist", y_(110)), "손목 묶음 (모터 2·감속기 2)")], [arr("wrist", y_(110), 0.6)], -150, 66, "M5x10 x4 + 너트 4"),
        ("결합부 -> 그리퍼", [o("forearm_front")] + [o(n) for n in W] + [nw("qc", z(40)), (A("g_frame"), "#f07020", z(90)),
                                                                            (A("g_servo"), "#3a3a3e", z(90)), (A("g_move"), "#c8c8cc", z(90))],
         [(c("qc", z(40)), "빠른 교체 결합부"), (c("g_frame", z(90)), "그리퍼")], [arr("qc", z(40))], -40, 64, "M5x10 x4 · M3x9.5 x4"),
    ]
    y = grid_steps(p, steps, cols=3, text_h=300)
    p.text(40, y + 10, [
        "1  J5 모터를 손목의 열린 쪽에서 넣어 J5 벽 안쪽에 대고, M3x13 4개를 벽 바깥에서.   2  J5 감속기를 벽 바깥에 쌓기 (롤러 40개) -> M5x48 6개 + 너트.",
        "3  J6 모터를 열린 쪽에서 넣어 J6 벽 아래에 대고 M3x13 4개 (위에서) -> J6 유성기어 (10쪽 순서) -> M5x11 4개 (벽 아래에서).",
        "4  J5 플랜지 옆 홈에 너트 4개 -> 손목 묶음을 전완 앞 끝 볼 자리에 대고 M5x10 4개를 전완 앞 바깥에서 (머리는 J5 마개로 가림).",
        "5  결합부 J6 판 -> 그리퍼 도구 판에 그리퍼 -> 밀어 넣고 손잡이 나사 (10쪽 참고).",
    ], size=24, width=PW - 100)
    return p


def finish(no):
    p = Page("팔 ⑤ 덮개 · 책상 고정 · 처음 움직여 보기", "덮개는 안쪽 탭이 눌려 끼워지는 방식 (볼트 없음). 책상 클램프 2개로 베이스 바닥 테를 누른다", no)
    y_ = lambda h: (0, h, 0)
    x_ = lambda h: (h, 0, 0)
    body = ["base_skirt", "base_deck", "red_j1_fixed", "red_j1_out", "turret", "motor_j2", "red_j2_fixed", "red_j2_out", "upper_arm",
            "motor_j3", "red_j3_fixed", "red_j3_out", "forearm_rear", "red_j4_fixed", "red_j4_out", "forearm_front", "wrist", "motor_j5",
            "red_j5_fixed", "red_j5_out", "red_j6", "qc", "g_frame", "g_move"]
    W2 = (PW - 60) // 2
    covers = [nw("cover_ua_lo", y_(-60)), nw("cover_ua_hi", y_(-60)), nw("cover_ff", y_(60)), nw("cover_wr", y_(60)), nw("cap_j5", y_(-60)), nw("arch", (0, 0, 0))]
    a = fig([o(n) for n in body] + covers, (W2, 1100), az=-150, el=72,
            labels=[(c("cover_ua_lo", y_(-60)), "상완 덮개 (J2 쪽)"), (c("cover_ua_hi", y_(-60)), "상완 덮개 (J3 쪽, 모터 구멍)"),
                    (c("cover_ff", y_(60)), "전완 앞 덮개"), (c("cover_wr", y_(60)), "손목 덮개 (J5 모터 구멍)"),
                    (c("cap_j5", y_(-60)), "J5 마개"), (c("arch"), "아치 덮개 3개 (한 곳은 J1 크랭크용으로 비움)")], margin=60, lab_size=22)
    p.panel(20, 140, W2, 1150, a, "덮개 끼우기", 1)
    b = fig([(A("desk"), "#c9a36b", (0, 0, 0)), o("base_skirt"), o("base_deck"), nw("clamp_a", x_(60)), nw("clamp_b", x_(60)),
             (A("pads"), "#4a4a4a", x_(60)), (A("screws"), "#4a4a4a", (60, 0, -40))], (W2, 1100), az=-55, el=62,
            labels=[(c("clamp_a", x_(60)), "책상 클램프 x2"), (c("pads", x_(60)), "누름 패드"), (c("screws", (60, 0, -40)), "M8 클램프 나사 (손잡이)"),
                    (c("desk"), "책상 (두께 25 mm 기준)")], arrows=[arr("clamp_a", x_(60))], margin=60, lab_size=22)
    p.panel(40 + W2, 140, W2, 1150, b, "책상에 고정", 2)
    p.text(40, 1310, [
        "1  덮개: 가장자리를 맞추고 손바닥으로 눌러 '딸깍' 끼운다. 뺄 때는 틈에 얇은 자를 넣어 들어 올린다.",
        "2  클램프: M8 너트를 클램프 옆 홈에 밀어 넣고 나사를 아래에서 끼워 패드를 끝에 얹는다 -> 클램프 위 팔을 베이스 바닥 테 위에, 아래 팔을 책상 밑에 -> 손잡이를 돌려 조인다.",
        "!처음 움직여 보기: 브레이크를 모두 해제 -> J1 크랭크부터 J6(그리퍼를 손으로 돌림)까지 한 관절씩 천천히. 걸리면 그 관절 볼트를 반 바퀴 풀고 다시.",
        "작업 뒤에는 브레이크를 다시 잠그고, 보관할 때는 접은 자세(J2 -10°, J3 140°, J5 90°)로 상자에.",
    ], size=24, width=PW - 100)
    return p
