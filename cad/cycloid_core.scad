// ARM-750 1:1 작동 모형 — 핀리스 사이클로이드 감속기 (공통 설계, 기본값 = J2)
//
// 핀리스: 링 핀 대신 하우징 안쪽에 반원 치(N개)를 일체로 출력한다. 원판(로브 N-1개) 2장이 180° 위상차로 돈다.
// 모터 축(D컷) -> 편심 캠 -> 원판 2장 -> 출력 핀 -> 출력 플랜지. 출력 플랜지는 크로스 롤러 베어링으로 하우징에 지지.
// 베어링은 모두 PLA: 원판·플랜지 속 베어링은 V홈 프린트 인 플레이스(모터 608 형상과 같은 방식), 크로스 롤러는 원통 롤러.
//
// 관절별 파일(cycloid_j1/j2/j3/j45.scad)이 이 파일을 include 한 뒤 아래 '관절별 값'만 다시 정한다.
// 좌표 = arm.scad 의 R 프레임: z=0 이 하우징 고정면(링크 벽 면), 하우징 z 0..H, 출력면 z=H+P.
// 접속 규격 RED 는 arm.scad 의 RED_* 와 같아야 한다 (cycloid_build.py 가 확인).
//
// 사용: openscad -D 'PART="disc_a"' -o disc_a.stl cycloid_j2.scad
//   PART = assembly | section | exploded | <부품 이름> | coupon_* | asm_* | clash | mesh_tight | envelope | bolts

PART = "section";
PHI = 0;          // 캠(모터) 회전각 [deg] — 출력은 -PHI/(N-1)
BODY = "flange";  // clash 검사 대상
TEST_CLR = 0.25;  // 치형 시험편 검사에서 쓸 원판 공차

$fn = 96;
EPS = 0.01;

/* ================= 관절별 값 (기본 = J2) ================= */
RED = [130, 50, 106, 8, 118, 6, 0, 92, 6, 0];   // 접속 규격 (arm.scad RED_J2)
SHAFT_D = 8;  SHAFT_FLAT = 0.5;  SHAFT_TOP = 11;  MOTOR_WALL = 10;  // 모터 축 지름·D컷 깊이, 축 끝 높이, 모터를 받는 벽 두께
// 사이클로이드: 치 수(로브 = N-1, 감속비 N-1), 치 중심 원, 치 반지름, 편심량, 원판 윤곽 공차
N = 61;  R = 48;  RP = 2.0;  E = 0.6;  CLR = 0.25;   // 1회차 J2 원판 A(0.15)가 빡빡함 -> 0.25
DISC_T = 8;
PIN_N = 8;  PIN_R = 30;  PIN_D = 10;  LIGHT_D = 8;
// 캠: 로브 반지름·D컷, 아래 슬리브, 칼라(두 고리를 잡는 턱), 위 저널
LOBE_R = 12.45;  LOBE_FLAT = 11.45;  SLEEVE_R = 8;  COLLAR_R = 14.2;  JOURNAL_R = 7;  JOURNAL_FLAT = 6.2;
// V홈 베어링 [안쪽 고리 바깥 r, 돌기 끝 r, 바깥쪽 면 r, 홈 바닥 r] — 원판 속(DB) / 플랜지 가운데(JB)
DB = [15.2, 16.5, 15.55, 16.9];
JB = [9.2, 10.5, 9.55, 10.9];  JB_H = 5.5;
// 크로스 롤러: 피치 반지름, 롤러, 외륜 바깥 반지름·높이, 덮개 두께
RP_X = 45;  ROLLER_D = 5;  ROLLER_L = 4.8;  ROLLER_N = 52;  OR_OUT = 52;  OR_H = 14;  COVER_T = 4;

/* ================= 공통 상수 ================= */
STEPS = 2400;
FLOOR_T = 3;
RACE_GAP = 0.25;   // 내륜·외륜 사이 틈 (반지름)
BORE_CLR = 0.15;  RACE_OD_TRIM = 0.1;   // 하우징 외륜 자리 틈 + 외륜 바깥을 깎는 양 (합 0.25, 하우징은 1회차에 출력됨)
BOLT_CLR = 0.5;  NUT_AF = 8;  NUT_H = 4;

/* ================= 유도값 ================= */
H_OUT = RED[1] + RED[3];                                   // 출력면
HOUSING_R = RED[0] / 2;
DISC_Z = [FLOOR_T + 0.5, FLOOR_T + 0.5 + DISC_T + 1];      // 원판 1·2 아랫면 (사이 1 mm = 캠 칼라)
CARRIER_Z = DISC_Z[1] + DISC_T + 0.5;                      // 출력 핀 뿌리
PIN_TIP_Z = FLOOR_T + 1;
PIN_HOLE_D = PIN_D + 2 * E + 0.4;                          // 반지름 틈 0.2
RING_BORE = LOBE_R + 0.1;  RING_FLAT = LOBE_FLAT + 0.1;
JB_Z = [CARRIER_Z + 0.5, CARRIER_Z + 0.5 + JB_H];
CAM_TOP = JB_Z[1];
JB_BORE = JOURNAL_R + 0.1;  JB_FLAT = JOURNAL_FLAT + 0.1;
CH_S = ROLLER_D + 0.2;  CH_HD = CH_S / sqrt(2);            // 정사각 홈(45° 돌림) 한 변, 반 대각선
COVER_Z = [RED[1] - COVER_T, RED[1]];
OR_Z = [COVER_Z[0] - OR_H, COVER_Z[0]];                    // 외륜 (가운데에서 2분할)
ZC_X = (OR_Z[0] + OR_Z[1]) / 2;
COVER_IN = RP_X + 1.6;
FL_R = [min(R - RP - 0.4, RP_X - RACE_GAP - 0.15), RP_X - RACE_GAP, RP_X + 1.2, RED[2] / 2];  // 핀 판 / 내륜 / 덮개 안 / 돌출부
FL_STEP_Z = COVER_Z[0] + 0.5;  FL_TOP_Z0 = RED[1] + 0.3;  NUT_Z = RED[1] + 1;
FLOOR_HOLE_R = SLEEVE_R + 5.5;
POCKET_R = [OR_OUT + BORE_CLR + 2.7, HOUSING_R - 2];

/* ================= 2D 도구 ================= */
function cyc_pt(t, rp) = let(psi = atan2(sin((1 - N) * t), R / (E * N) - cos((1 - N) * t)))
    [R * cos(t) - rp * cos(t + psi) - E * cos(N * t), -R * sin(t) + rp * sin(t + psi) + E * sin(N * t)];
module cycloid2d(rp = RP + CLR) polygon([for (i = [0:STEPS - 1]) cyc_pt(360 * i / STEPS, rp)]);

// D컷: 원 r 에서 +Y 쪽을 flat 거리에서 자른다
module d_cut(r, flat) intersection() { circle(r = r); translate([-r - 1, -r - 1]) square([2 * r + 2, r + 1 + flat]); }

module ring_teeth2d() difference() {
    circle(r = HOUSING_R);
    difference() { circle(r = R, $fn = 360); for (k = [0:N - 1]) rotate(360 * k / N) translate([R, 0]) circle(r = RP, $fn = 32); }
}
module diamond(rc, zc, hd) polygon([[rc - hd, zc], [rc, zc - hd], [rc + hd, zc], [rc, zc + hd]]);
function pin_xy(k) = PIN_R * [cos(360 * k / PIN_N), sin(360 * k / PIN_N)];
function bolt_xy(pcd, n, a0, k) = pcd / 2 * [cos(a0 + 360 * k / n), sin(a0 + 360 * k / n)];

// V홈 미끄럼 베어링 단면: 안쪽 고리 돌기 / 바깥 홈 (높이 h, 가운데 z=h/2)
module v_inner2d(r0, b, h) polygon([[r0, 0], [b[0], 0], [b[0], h / 2 - 2], [b[1], h / 2], [b[0], h / 2 + 2], [b[0], h], [r0, h]]);
module v_outer_cut2d(b, h) polygon([[0, -1], [b[2], -1], [b[2], h / 2 - 2.2], [b[3], h / 2], [b[2], h / 2 + 2.2], [b[2], h + 1], [0, h + 1]]);

/* ================= 부품 ================= */
module housing() difference() {
    union() {
        cylinder(r = HOUSING_R, h = FLOOR_T);
        translate([0, 0, FLOOR_T - EPS]) linear_extrude(OR_Z[0] - FLOOR_T + EPS, convexity = 10) ring_teeth2d();
        translate([0, 0, OR_Z[0] - EPS]) difference() {   // 외륜 자리 둘레
            cylinder(r = HOUSING_R, h = COVER_Z[0] - OR_Z[0] + EPS);
            translate([0, 0, -1]) cylinder(r = OR_OUT + BORE_CLR, h = 30, $fn = 180);
        }
    }
    translate([0, 0, -1]) cylinder(r = FLOOR_HOLE_R, h = FLOOR_T + 2);                  // 캠 통과
    translate([0, 0, OR_Z[0]]) cylinder(r = OR_OUT + BORE_CLR, h = 30, $fn = 180);      // 외륜 자리
    for (k = [0:RED[5] - 1]) translate(concat(bolt_xy(RED[4], RED[5], RED[6], k), -1)) cylinder(d = 5 + BOLT_CLR, h = 60, $fn = 24);
    // 고정 볼트 사이를 위에서 비운다 (덮개가 덮음 — 받침 없이 출력)
    pw = 360 / RED[5] - 20;
    for (k = [0:RED[5] - 1]) rotate(RED[6] + 360 * (k + 0.5) / RED[5] - pw / 2) translate([0, 0, 6])
        rotate_extrude(angle = pw, $fn = 120) translate([POCKET_R[0], 0]) square([POCKET_R[1] - POCKET_R[0], 50]);
}
module cover() translate([0, 0, COVER_Z[0]]) difference() {
    cylinder(r = HOUSING_R, h = COVER_Z[1] - COVER_Z[0]);
    translate([0, 0, -1]) cylinder(r = COVER_IN, h = 10, $fn = 180);
    for (k = [0:RED[5] - 1]) translate(concat(bolt_xy(RED[4], RED[5], RED[6], k), -1)) cylinder(d = 5 + BOLT_CLR, h = 10, $fn = 24);
}
// 외륜 반쪽 (아래쪽). 위쪽은 같은 부품을 뒤집어 쓴다.
module outer_race() rotate_extrude($fn = 180) difference() {
    translate([RP_X + RACE_GAP, OR_Z[0]]) square([OR_OUT - RACE_OD_TRIM - RP_X - RACE_GAP, ZC_X - OR_Z[0]]);
    diamond(RP_X, ZC_X, CH_HD);
}
module outer_race_upper() translate([0, 0, 2 * ZC_X]) mirror([0, 0, 1]) outer_race();
module rollers() for (k = [0:ROLLER_N - 1]) rotate(360 * k / ROLLER_N) translate([RP_X, 0, ZC_X])
    rotate([0, k % 2 == 0 ? 45 : -45, 0]) cylinder(d = ROLLER_D, h = ROLLER_L, center = true, $fn = 40);
module roller() cylinder(d = ROLLER_D, h = ROLLER_L, $fn = 40);

// 원판: 몸체(로브·핀 구멍·V홈) + 안쪽 고리(캠 로브에 D컷으로 물림)를 한 번에 출력
// which=1: 로브 위상 0 / which=2: 로브를 반 피치 돌림 — 반대쪽 편심에서 출력 핀과 같은 각도로 맞물린다
module disc_body(which, clr = CLR) difference() {
    linear_extrude(DISC_T, convexity = 10) rotate(which == 2 ? -180 / (N - 1) : 0) cycloid2d(RP + clr);
    rotate_extrude() v_outer_cut2d(DB, DISC_T);
    for (k = [0:PIN_N - 1]) translate(concat(pin_xy(k), -1)) cylinder(d = PIN_HOLE_D, h = DISC_T + 2, $fn = 48);
}
module disc_ring() difference() {
    rotate_extrude() v_inner2d(0, DB, DISC_T);
    translate([0, 0, -1]) linear_extrude(DISC_T + 2) d_cut(RING_BORE, RING_FLAT);
}
module disc_part(which, clr = CLR) { disc_body(which, clr); disc_ring(); }

// 편심 캠: 모터 축 D컷에 끼움. 로브 1(+E)·로브 2(-E), 사이 칼라가 두 원판 고리를 위아래로 잡는다.
module cam() difference() {
    union() {
        intersection() {   // 슬리브 + 로브 1 (아래는 45° 원뿔 — 받침 없이 출력)
            union() {
                translate([0, 0, 0.5]) cylinder(r = SLEEVE_R, h = DISC_Z[0] - 0.5 + EPS);
                translate([0, 0, DISC_Z[0]]) linear_extrude(DISC_T + EPS) translate([E, 0]) d_cut(LOBE_R, LOBE_FLAT);
            }
            translate([0, 0, -1]) cylinder(r1 = SLEEVE_R, r2 = SLEEVE_R + 40, h = 40);
        }
        translate([0, 0, DISC_Z[0] + DISC_T]) cylinder(r = COLLAR_R, h = DISC_Z[1] - DISC_Z[0] - DISC_T);
        translate([0, 0, DISC_Z[1] - EPS]) linear_extrude(DISC_T + EPS) translate([-E, 0]) d_cut(LOBE_R, LOBE_FLAT);
        translate([0, 0, DISC_Z[1] + DISC_T - EPS]) linear_extrude(CAM_TOP - DISC_Z[1] - DISC_T + EPS) d_cut(JOURNAL_R, JOURNAL_FLAT);
    }
    translate([0, 0, -1]) linear_extrude(SHAFT_TOP + 1.5) rotate(180) d_cut(SHAFT_D / 2 + 0.1, SHAFT_D / 2 - SHAFT_FLAT + 0.1);
}
module motor_shaft() translate([0, 0, -MOTOR_WALL]) linear_extrude(SHAFT_TOP + MOTOR_WALL) rotate(180) d_cut(SHAFT_D / 2, SHAFT_D / 2 - SHAFT_FLAT);

// 출력 플랜지: 출력 핀 일체 + 크로스 롤러 내륜 일체 + 가운데 저널 베어링 바깥 홈. 위(출력면)를 베드에 두고 출력.
module flange_body() difference() {
    union() {
        rotate_extrude($fn = 180) polygon([
            [JB[2], CARRIER_Z], [FL_R[0], CARRIER_Z], [FL_R[0], OR_Z[0]], [FL_R[1], OR_Z[0]], [FL_R[1], FL_STEP_Z],
            [FL_R[2], FL_STEP_Z], [FL_R[2], FL_TOP_Z0], [FL_R[3], FL_TOP_Z0], [FL_R[3], H_OUT], [JB[2], H_OUT]]);
        for (k = [0:PIN_N - 1]) translate(concat(pin_xy(k), PIN_TIP_Z)) cylinder(d = PIN_D, h = CARRIER_Z - PIN_TIP_Z + EPS, $fn = 48);
    }
    rotate_extrude($fn = 180) diamond(RP_X, ZC_X, CH_HD);
    translate([0, 0, JB_Z[0]]) rotate_extrude() v_outer_cut2d(JB, JB_H);
    for (k = [0:PIN_N - 1]) rotate(180 / PIN_N) translate(concat(pin_xy(k), CARRIER_Z - 1)) cylinder(d = LIGHT_D, h = 50, $fn = 48);
    // 출력 볼트: 상완 쪽에서 들어와 플랜지 안 너트로. 너트는 옆 홈으로 밀어 넣는다.
    for (k = [0:RED[8] - 1]) rotate(RED[9] + 360 * k / RED[8]) {
        translate([RED[7] / 2, 0, NUT_Z - 2]) cylinder(d = 5 + BOLT_CLR, h = 20, $fn = 24);
        hull() for (x = [RED[7] / 2, RED[7] / 2 + 12]) translate([x, 0, NUT_Z])
            rotate(90) cylinder(d = (NUT_AF + 0.3) / cos(30), h = NUT_H + 0.2, $fn = 6);
    }
}
module flange_ring() translate([0, 0, JB_Z[0]]) difference() {
    rotate_extrude() v_inner2d(0, JB, JB_H);
    translate([0, 0, -1]) linear_extrude(10) d_cut(JB_BORE, JB_FLAT);
}
module flange() { flange_body(); flange_ring(); }

/* ---------- 따로 출력해 끼우는 가운데 조각 (2026-11-30) ----------
   원래는 원판 고리·플랜지 가운데 조각을 V자 띠로 몸체 안에 '끼워진 채' 출력했지만, 출력 센터 슬라이서가 STL 을
   객체로 나누면서 조각이 따로 떨어져 나왔다 (1회차 5개 전부). 띠 없는 D자 구멍 원통을 따로 출력해 넣는 방식으로 바꾼다.
   몸체의 V홈은 그대로 둔다 (1회차에 이미 출력한 몸체와 같은 모양, 홈은 비어 있을 뿐).
   반지름 방향: 몸체 구멍(V홈 위아래 원통 면)과 반지름 틈 INS_CLR. 축 방향은 이웃이 잡는다 (조립 좌표, 캠 각도 0):
     원판 A 고리: 아래 = 하우징 바닥 (FLOOR_T) — 단, 고리가 바닥 구멍보다 작으면(J3·J4·J5) 고리를 아래로 늘려
                 벽을 지나 모터 앞 파일럿 면에 얹는다 (MOTOR_WALL 아래 PILOT_UP 위, 실물·모형 모터 모두 같은 면)
                 위 = 캠 칼라 아랫면 (DISC_Z[0] + DISC_T)
     원판 B 고리: 아래 = 캠 칼라 윗면 (DISC_Z[1]),
                 위 = 출력 플랜지 캐리어 아랫면 (CARRIER_Z) — 단, 플랜지 조각과 반지름이 겹치면(J3·J4·J5) 그 조각 아랫면
                      (조각은 캠에 접착되어 고리와 함께 돈다 — 미끄럼 없음)
     플랜지 조각: 아래 = 캠 로브 2 윗면, 위는 막는 것이 없다 (구멍이 출력면까지 뚫림, J1 터렛 Ø40·J5 볼 Ø20 구멍도 통과)
                 -> 캠 저널에 끼워 로브 2 윗면에 얹고 순간접착제로 붙인다 (캠과 한 몸 — 원래도 캠과 함께 도는 조각)
   고리·조각은 모두 캠과 D자로 물려 함께 돈다. */
INS_CLR = 0.25;   // 반지름 틈 (1회차 실측: 0.15 는 빡빡함)
PILOT_UP = 2;                                                    // 모터 앞면에서 파일럿이 튀어나온 높이 (NEMA17 실물·모형 2 mm)
INS_ZF = [DISC_Z[1] + DISC_T + 0.1, JB_Z[1] + 0.8];               // 플랜지 조각 z 범위 (저널 끝 0.8 위까지)
RING_ON_FLOOR = DB[2] - INS_CLR > FLOOR_HOLE_R + E + 0.3;         // 원판 A 고리가 하우징 바닥에 얹히는가 (J1·J2)
RING_B_UNDER_INS = RING_BORE - E < JB[2] - INS_CLR;               // 원판 B 고리 위에 플랜지 조각이 걸리는가 (J3·J4·J5)
INS_ZD = [[RING_ON_FLOOR ? FLOOR_T + 0.1 : -MOTOR_WALL + PILOT_UP + 0.1, DISC_Z[0] + DISC_T - 0.05],
          [DISC_Z[1] + 0.05, RING_B_UNDER_INS ? INS_ZF[0] - 0.05 : CARRIER_Z - 0.1]];   // 원판 A·B 고리 z 범위
module motor_face() translate([0, 0, -MOTOR_WALL + PILOT_UP - 1]) cylinder(r = 11, h = 1);   // 검사용: 모터 파일럿 앞면
module ring_insert2d() difference() { circle(r = DB[2] - INS_CLR, $fn = 180); d_cut(RING_BORE, RING_FLAT); }
module flange_insert2d() difference() { circle(r = JB[2] - INS_CLR, $fn = 120); d_cut(JB_BORE, JB_FLAT); }
module insert_disc(i = 1) translate([i == 1 ? E : -E, 0, INS_ZD[i - 1][0]])                    // 캠 각도 0 위치
    linear_extrude(INS_ZD[i - 1][1] - INS_ZD[i - 1][0], convexity = 4) ring_insert2d();
module insert_flange() translate([0, 0, INS_ZF[0]]) linear_extrude(INS_ZF[1] - INS_ZF[0], convexity = 4) flange_insert2d();
// 검사 (캠 각도 0): 이웃과 겹침 0 / 아래·위로 0.25 밀면 이웃에 닿음(>0 = 빠지지 않음) / 플랜지 조각은 저널과 붙는 면
module insert_check(name) {
    if (name == "ins_disc1_clash") intersection() { insert_disc(1); union() {
        translate(concat(E * [1, 0], DISC_Z[0])) disc_body(1); housing(); cam(); translate(concat(E * [-1, 0], DISC_Z[1])) disc_body(2); insert_disc(2);
        flange_body(); motor_shaft(); } }
    else if (name == "ins_disc1_down") intersection() { translate([0, 0, -0.25]) insert_disc(1); union() { housing(); motor_face(); } }
    else if (name == "ins_disc1_up") intersection() { translate([0, 0, 0.25]) insert_disc(1); cam(); }
    else if (name == "ins_disc2_clash") intersection() { insert_disc(2); union() {
        translate(concat(E * [-1, 0], DISC_Z[1])) disc_body(2); cam(); flange_body(); translate(concat(E * [1, 0], DISC_Z[0])) disc_body(1); insert_flange(); } }
    else if (name == "ins_disc2_down") intersection() { translate([0, 0, -0.25]) insert_disc(2); cam(); }
    else if (name == "ins_disc2_up") intersection() { translate([0, 0, 0.25]) insert_disc(2); union() { flange_body(); insert_flange(); } }
    else if (name == "ins_flange_clash") intersection() { insert_flange(); union() {
        flange_body(); cam(); translate(concat(E * [-1, 0], DISC_Z[1])) disc_body(2); } }
    else if (name == "ins_flange_down") intersection() { translate([0, 0, -0.25]) insert_flange(); cam(); }
    else if (name == "ins_flange_glue") intersection() { insert_flange();
        translate([0, 0, -1]) linear_extrude(100) offset(delta = 0.12) d_cut(JOURNAL_R, JOURNAL_FLAT); }
}

/* ================= 조립 (캠 각도 PHI) ================= */
function disc_ctr(i) = E * [cos(PHI + (i == 2 ? 180 : 0)), sin(PHI + (i == 2 ? 180 : 0))];
OUT = -PHI / (N - 1);
BODIES = ["housing", "cover", "outer_race_lo", "outer_race_up", "rollers", "flange_body", "flange_ring",
          "disc_body_1", "disc_ring_1", "disc_body_2", "disc_ring_2", "cam", "motor_shaft"];
module body(n) {
    if (n == "housing") housing();
    else if (n == "cover") cover();
    else if (n == "outer_race_lo") outer_race();
    else if (n == "outer_race_up") outer_race_upper();
    else if (n == "rollers") rotate(OUT / 2) rollers();      // 롤러 케이지는 출력의 절반 속도
    else if (n == "flange_body") rotate(OUT) flange_body();
    else if (n == "flange_ring") rotate(PHI) insert_flange();                                 // 따로 출력해 저널에 접착한 조각
    else if (n == "disc_body_1") translate(concat(disc_ctr(1), DISC_Z[0])) rotate(OUT) disc_body(1);
    else if (n == "disc_body_2") translate(concat(disc_ctr(2), DISC_Z[1])) rotate(OUT) disc_body(2);
    else if (n == "disc_ring_1") translate(concat(disc_ctr(1), INS_ZD[0][0])) rotate(PHI) linear_extrude(INS_ZD[0][1] - INS_ZD[0][0]) ring_insert2d();
    else if (n == "disc_ring_2") translate(concat(disc_ctr(2), INS_ZD[1][0])) rotate(PHI) linear_extrude(INS_ZD[1][1] - INS_ZD[1][0]) ring_insert2d();
    else if (n == "cam") rotate(PHI) cam();
    else if (n == "motor_shaft") rotate(PHI) motor_shaft();
}

// arm.scad 조립 장면용 (R 프레임 그대로 STL 로 내보내 import 한다): 고정부 / 출력부 / 속(캠 0°)
module asm_fixed() { housing(); cover(); outer_race(); outer_race_upper(); }
module asm_output() flange_body();
module asm_inside() { rollers(); for (i = [1, 2]) { translate(concat(E * [i == 1 ? 1 : -1, 0], DISC_Z[i - 1])) disc_body(i); insert_disc(i); }
                      cam(); insert_flange(); }

/* ================= 치형 시험편 =================
   실제 감속기를 뽑기 전에 치형·공차·백래시를 확인하는 작은 모형.
   얇은 치 고리(바닥 + 치 띠) + 원판 1장(공차 3가지) + 캠(손잡이로 돌림) + 출력 핀 판(바늘) + 눈금 날개.
   - 공차: 손잡이를 돌려 걸림 없이 도는 원판 중 공차가 가장 작은 것을 고른다.
   - 백래시: 손잡이를 잡고 바늘을 좌우로 흔들어 눈금(1°)을 읽는다.
   - 감속비: 손잡이 1바퀴에 바늘이 360/(N-1)° 움직이는지 본다. */
CP_TOP = FLOOR_T + DISC_T + 1;                 // 치 띠 윗면
CP_RING_R = R + 6;
CP_SCALE = [R + 18, R + 30];                   // 눈금 날개 반지름 범위
CP_PLATE_Z = CP_TOP + 0.5;  CP_PLATE_T = 4;
CP_CLRS = [CLR - 0.05, CLR, CLR + 0.05];
module coupon_ring() difference() {
    union() {
        cylinder(r = CP_RING_R, h = FLOOR_T);
        translate([0, 0, FLOOR_T - EPS]) linear_extrude(CP_TOP - FLOOR_T + EPS, convexity = 10) intersection() {
            ring_teeth2d(); circle(r = CP_RING_R, $fn = 180); }
        // 눈금 날개 (+Y 쪽 ±14°)
        rotate(90 - 14) rotate_extrude(angle = 28, $fn = 120) translate([CP_RING_R - 1, 0]) square([CP_SCALE[1] + 2 - CP_RING_R, CP_TOP]);
    }
    translate([0, 0, -1]) cylinder(r = SLEEVE_R + 0.25, h = FLOOR_T + 2);   // 캠 저널 (미끄럼 베어링)
    for (a = [-10:10]) rotate(90 + a) translate([a % 5 == 0 ? CP_SCALE[0] : CP_SCALE[0] + 5, -0.25, CP_TOP - 0.6])
        cube([a % 5 == 0 ? 12 : 7, 0.5, 1]);
    rotate(90) translate([CP_SCALE[0] - 4, -1.5, CP_TOP - 0.6]) cube([3, 3, 1]);   // 0° 표시
}
module coupon_cam() {
    translate([0, 0, -9]) linear_extrude(8.5 + EPS) d_cut(SLEEVE_R, SLEEVE_R - 1);              // 손잡이 D컷
    translate([0, 0, -0.5]) cylinder(r = SLEEVE_R, h = DISC_Z[0] + 0.5 + EPS);                  // 바닥을 지나는 저널
    intersection() {   // 로브 (아래 45° 원뿔 — 받침 없이 출력)
        translate([0, 0, DISC_Z[0]]) linear_extrude(DISC_T) translate([E, 0]) d_cut(LOBE_R, LOBE_FLAT);
        translate([0, 0, -1]) cylinder(r1 = SLEEVE_R, r2 = SLEEVE_R + 40, h = 40);
    }
    translate([0, 0, DISC_Z[0] + DISC_T - EPS]) cylinder(r = JOURNAL_R, h = CP_PLATE_Z + CP_PLATE_T + 2 - DISC_Z[0] - DISC_T + EPS);   // 판 위로 2 mm
}
module coupon_knob() difference() {   // 로컬: 윗면 z=0 이 바닥 아래 0.5 mm
    translate([0, 0, -8]) cylinder(d = 40, h = 8);
    for (k = [0:11]) rotate(30 * k) translate([21, 0, -9]) cylinder(d = 5, h = 10, $fn = 16);
    translate([0, 0, -9]) linear_extrude(10) offset(delta = 0.1) d_cut(SLEEVE_R, SLEEVE_R - 1);
    translate([12, -1, -1]) cube([6, 2, 2]);    // 회전 수 세는 표시
}
module coupon_carrier() difference() {
    union() {
        translate([0, 0, CP_PLATE_Z]) cylinder(r = R - RP - E - 1.5, h = CP_PLATE_T);
        translate([0, 0, CP_PLATE_Z]) linear_extrude(CP_PLATE_T)   // 바늘 (+Y)
            polygon([[-4, 0], [4, 0], [1.5, CP_SCALE[1] - 2], [0, CP_SCALE[1] + 1], [-1.5, CP_SCALE[1] - 2]]);
        for (k = [0:PIN_N - 1]) translate(concat(pin_xy(k), PIN_TIP_Z)) cylinder(d = PIN_D, h = CP_PLATE_Z - PIN_TIP_Z + EPS, $fn = 48);
    }
    translate([0, 0, CP_PLATE_Z - 1]) cylinder(r = JOURNAL_R + 0.2, h = CP_PLATE_T + 2);
}
CP_BODIES = ["coupon_ring", "coupon_cam", "coupon_knob", "coupon_carrier", "coupon_disc", "coupon_disc_ring"];
module cp_body(n) {
    c = E * [cos(PHI), sin(PHI)];
    if (n == "coupon_ring") coupon_ring();
    else if (n == "coupon_cam") rotate(PHI) coupon_cam();
    else if (n == "coupon_knob") rotate(PHI) translate([0, 0, -0.5]) coupon_knob();
    else if (n == "coupon_carrier") rotate(OUT) coupon_carrier();
    else if (n == "coupon_disc") translate(concat(c, DISC_Z[0])) rotate(OUT) disc_body(1, TEST_CLR);
    else if (n == "coupon_disc_ring") translate(concat(c, DISC_Z[0])) rotate(PHI) disc_ring();
}
module coupon_scene() {
    color("#5a6470") cp_body("coupon_ring");
    color("#d98a1f") { cp_body("coupon_cam"); cp_body("coupon_knob"); }
    color("#7f8fa6") cp_body("coupon_carrier");
    color("#d0d0d0") cp_body("coupon_disc");
    color("#e8a33c") cp_body("coupon_disc_ring");
}

// 단면은 부품마다 따로 잘라 색을 유지한다
module piece(c, cut) color(c) if (cut) intersection() { children(); translate([-100, 0, -100]) cube([200, 100, 300]); } else children();
module scene(explode = 0, cut = false) {
    e = explode;
    piece("#5a6470", cut) housing();
    piece("#9aa4ae", cut) translate([0, 0, 110 * e]) outer_race();
    piece("#c9b27c", cut) translate([0, 0, 140 * e]) rotate(OUT / 2) rollers();
    piece("#9aa4ae", cut) translate([0, 0, 165 * e]) outer_race_upper();
    piece("#5a6470", cut) translate([0, 0, 300 * e]) cover();
    piece("#8a96a3", cut) translate([0, 0, 230 * e]) rotate(OUT) flange_body();
    piece("#e8a33c", cut) translate([0, 0, 230 * e]) rotate(PHI) flange_ring();
    for (i = [1, 2]) translate([0, 0, (i == 1 ? 55 : 80) * e]) {
        piece(i == 1 ? "#d7d7d7" : "#bdbdbd", cut) translate(concat(disc_ctr(i), DISC_Z[i - 1])) rotate(OUT) disc_body(i);
        piece("#e8a33c", cut) translate(concat(disc_ctr(i), DISC_Z[i - 1])) rotate(PHI) disc_ring();
    }
    piece("#d98a1f", cut) translate([0, 0, 30 * e]) rotate(PHI) cam();
    piece("WhiteSmoke", cut) translate([0, 0, -40 * e]) rotate(PHI) motor_shaft();
}

/* ================= 출력 방향 ================= */
module print_part(name) {
    if (name == "housing") housing();
    else if (name == "cover") translate([0, 0, -COVER_Z[0]]) cover();
    else if (name == "outer_race") translate([0, 0, -OR_Z[0]]) outer_race();
    else if (name == "roller") roller();
    else if (name == "disc_a") disc_body(1);       // 고리는 따로 (insert_disc)
    else if (name == "disc_b") disc_body(2);
    else if (name == "cam") translate([0, 0, -0.5]) cam();
    else if (name == "flange") translate([0, 0, H_OUT]) rotate([180, 0, 0]) flange_body();   // 가운데 조각은 따로 (insert_flange)
    else if (name == "insert_disc_a") translate([-E, 0, -INS_ZD[0][0]]) insert_disc(1);   // 원판 A 고리
    else if (name == "insert_disc_b") translate([E, 0, -INS_ZD[1][0]]) insert_disc(2);    // 원판 B 고리
    else if (name == "insert_flange") translate([0, 0, -INS_ZF[0]]) insert_flange();
    else if (name == "asm_fixed") asm_fixed();
    else if (name == "asm_output") asm_output();
    else if (name == "asm_inside") asm_inside();
    else if (name == "coupon_ring") coupon_ring();
    else if (name == "coupon_cam") translate([0, 0, 9]) coupon_cam();
    else if (name == "coupon_knob") translate([0, 0, 8]) coupon_knob();
    else if (name == "coupon_carrier") translate([0, 0, CP_PLATE_Z + CP_PLATE_T]) rotate([180, 0, 0]) coupon_carrier();
    else if (name == "coupon_disc_lo") disc_part(1, CP_CLRS[0]);
    else if (name == "coupon_disc_mid") disc_part(1, CP_CLRS[1]);
    else if (name == "coupon_disc_hi") disc_part(1, CP_CLRS[2]);
}

/* ================= 검사 =================
   clash      : BODY 와 나머지 모든 물체의 교집합 (PHI 각도에서, 0 이어야 함)
   mesh_tight : 원판을 0.25 mm 키우면 치에 닿아야 함 (> 0 — 원판과 치 사이 최대 틈이 0.25 mm 미만)
   envelope   : 접속 규격 외곽(하우징 Ø130x50 + 플랜지 Ø106x8) 밖으로 나간 부피 (0 이어야 함)
   bolts      : 고정 볼트(벽~덮개)·출력 볼트(상완~너트) 몸통과 부품의 교집합 (0 이어야 함) */
module check(name) {
    if (name == "clash") intersection() { body(BODY); union() { for (n = BODIES) if (n != BODY) body(n); } }
    else if (name == "mesh_tight") intersection() {
        union() for (i = [1, 2]) translate(concat(disc_ctr(i), DISC_Z[i - 1])) rotate(OUT)
            linear_extrude(DISC_T) offset(delta = CLR + 0.1) rotate(i == 2 ? -180 / (N - 1) : 0) cycloid2d();
        housing();
    }
    else if (name == "envelope") difference() {
        union() { for (n = BODIES) if (n != "motor_shaft") body(n); }
        translate([0, 0, -EPS]) cylinder(r = HOUSING_R + 0.05, h = RED[1] + 2 * EPS, $fn = 360);
        translate([0, 0, -EPS]) cylinder(r = RED[2] / 2 + 0.05, h = H_OUT + 2 * EPS, $fn = 360);
        // J3·J4·J5 원판 A 고리는 일부러 하우징 아래로 내려가 링크 벽의 모터 파일럿 구멍(NEMA17 Ø22+1 = Ø23, arm.scad wall_cut)을
        // 지나 모터 앞면에 얹힌다 — 그 구멍 안은 외곽으로 친다
        if (!RING_ON_FLOOR) translate([0, 0, -MOTOR_WALL - EPS]) cylinder(r = 11.5 - 0.1, h = MOTOR_WALL + 2 * EPS, $fn = 180);
    }
    else if (name == "bolts") intersection() {
        union() for (n = BODIES) if (n != "motor_shaft") body(n);
        union() {
            for (k = [0:RED[5] - 1]) translate(concat(bolt_xy(RED[4], RED[5], RED[6], k), -10)) cylinder(d = 5, h = 10 + RED[1]);
            // 출력 볼트 M5x10: 머리 아래(상완 판 안 2.7 mm) ~ 출력면 아래 7.3 mm
            rotate(OUT) for (k = [0:RED[8] - 1]) translate(concat(bolt_xy(RED[7], RED[8], RED[9], k), H_OUT - 7.3)) cylinder(d = 5, h = 10);
        }
    }
}

if (PART == "assembly") scene(0);
else if (PART == "exploded") scene(1);
else if (PART == "section") scene(0, true);
else if (PART == "sec2d") projection(cut = true) rotate([90, 0, 0]) body(BODY);   // XZ 단면 (y=0)
else if (PART == "clash" || PART == "mesh_tight" || PART == "envelope" || PART == "bolts") check(PART);
else if (len(PART) > 4 && PART[0] == "i" && PART[1] == "n" && PART[2] == "s" && PART[3] == "_") insert_check(PART);
else if (PART == "coupon") coupon_scene();
else if (PART == "coupon_clash") intersection() { cp_body(BODY); union() { for (n = CP_BODIES) if (n != BODY) cp_body(n); } }
else if (PART == "coupon_mesh_tight") intersection() {
    translate(concat(E * [cos(PHI), sin(PHI)], DISC_Z[0])) rotate(OUT) linear_extrude(DISC_T) offset(delta = TEST_CLR + 0.1) cycloid2d(RP + TEST_CLR);
    coupon_ring();
}
else print_part(PART);
