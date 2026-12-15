// ARM-750 1:1 작동 모형 — 팔 구조
//   베이스(스커트·상판), 책상 클램프, 어깨 터렛, 상완, 전완 뒤, 전완 앞
//
// 좌표 (영점 자세: 모든 관절 0°, 팔이 위로 곧게 선 자세)
//   책상 윗면 z=0, J1 축 = Z.  J1 회전면 z=160, J2 축 z=240 (sizing.GEOM 과 같은 값).
//   전완·손목의 중심면은 y=0 (J1 축이 지나는 면). 상완은 바깥쪽(-Y)으로 비켜 있다.
//   J2·J3 축이 Y 방향이라 이 비킴은 TCP 위치를 바꾸지 않는다 (URDF 그대로).
//
// 감속기·모터는 외곽(자리)만 둔다. 감속기 상세 설계는 아래 접속 규격 RED_* 를 지켜야 한다.
//   - 감속기 하우징 고정면은 링크의 '벽'에 붙고, 모터는 같은 벽 반대쪽에 붙는다 (벽 = 모터 마운트).
//   - 고정 볼트: 하우징을 관통해 벽 뒤(모터 쪽) 너트 자리로.
//   - 모터 볼트: 감속기 쪽에서 넣어 모터 전면 엔드벨 암나사로. 머리는 벽에 묻혀 하우징 아래 가려진다.
//   - 출력 볼트: 다음 링크 판의 안쪽에서 넣어 출력 플랜지 안 너트로.
//
// 출력: 모든 부품을 받침(서포트) 없이 출력하도록 방향을 잡았다.
//   가로 구멍은 위쪽을 뾰족하게(물방울), 너트 자리는 꼭짓점을 위로, 처마는 45° 이하.
//
// 사용: openscad -D 'PART="upper_arm"' -o upper_arm.stl arm.scad
//   PART = assembly | <부품 이름> | clash | bolts | seat_* | bolt_schedule
//   Q = [J1, J2, J3, J4, J5] 관절 각도 [deg],  LINK = clash 검사 대상 링크

PART = "assembly";
Q = [0, 0, 0, 0, 0];
LINK = "upper_arm";

$fn = 64;
EPS = 0.01;

/* ---------- 기구 치수 ---------- */
BASE_H = 160;  D1 = 80;  A2 = 300;  D4R = 100;  D4F = 200;

/* ---------- 감속기 접속 규격 ----------
   [0 하우징 지름, 1 하우징 높이, 2 출력 플랜지 지름, 3 플랜지 돌출,
    4 고정 볼트 PCD, 5 개수, 6 첫 각도, 7 출력 볼트 PCD, 8 개수, 9 첫 각도]   볼트는 모두 M5 */
RED_J1 = [160, 50, 136, 8, 148, 8, 0, 122, 8, 22.5];
RED_J2 = [130, 50, 106, 8, 118, 6, 0,  92, 6, 0];
RED_S  = [ 90, 40,  66, 8,  78, 6, 30, 52, 4, 45];   // J3, J4, J5
// J6 유성기어 (planetary_j6.scad): [하우징 지름, 높이(벽 윗면~툴 면), 고정 볼트 수, PCD, 첫 각도] — M5, 벽 아래에서 하우징 암나사로
RED_J6 = [70, 21, 4, 60, 0];
function stack(r) = r[1] + r[3];                     // 고정면 ~ 출력면

/* ---------- 모터 외곽 ----------
   [0 플랜지 한 변, 1 몸체 길이, 2 파일럿 지름, 3 장착 구멍 간격, 4 장착 볼트 M,
    5 축 지름, 6 축 앞 돌출, 7 크랭크·노브가 도는 반지름, 8 크랭크·노브 높이,
    9 자세 유지 브레이크 길이 (motor_core BK_LEN, 해제 상태 볼트 머리까지 — brake_build.py 가 일치 검사)] */
M23_76 = [56.4, 76, 38.1, 47.14, 5, 8, 21, 48, 30, 42.4];   // 크랭크 팔 끝 반지름 48 (motor_core crank)
M23_56 = [56.4, 56, 38.1, 47.14, 5, 8, 21, 48, 30, 0];      // J1: 수직 축이라 중력 토크가 없어 브레이크 없음
M17_60 = [42.3, 60, 22.0, 31.0, 3, 5, 24, 17.5, 11, 33.4];   // 노브 높이 10 (motor_core knob) + 1
M17_40 = [42.3, 40, 22.0, 31.0, 3, 5, 24, 17.5, 11, 33.4];
M17_34 = [42.3, 34, 22.0, 31.0, 3, 5, 24, 0, 0, 0];         // J6: 뒤에 노브·브레이크 자리가 없다 (J5 모터와 겹침), 툴 축이라 중력 토크도 없음
CRANK_GAP = 2;
MOTOR_ENGAGE = [[3, 8], [5, 10]];                   // 모터 엔드벨 암나사에 물리는 길이

/* ---------- 체결 ---------- */
T23 = 10;  T17 = 8;   // NEMA23 / NEMA17 을 받는 벽 두께
PLATE = 8;            // 출력 플랜지가 붙는 링크 판 두께
BOLT_CLR = 0.5;  CB_CLR = 0.6;  NUT_CLR = 0.3;
function head_d(m) = m == 3 ? 5.5 : m == 5 ? 8.5 : 13;
function head_h(m) = m == 3 ? 3 : m == 5 ? 5 : 8;
function nut_af(m) = m == 3 ? 5.5 : m == 5 ? 8 : 13;
function nut_h(m)  = m == 3 ? 2.4 : m == 5 ? 4 : 6.5;
function cb_depth(m) = head_h(m) + 0.3;
function engage(m) = MOTOR_ENGAGE[search(m, MOTOR_ENGAGE)[0]][1];

/* ---------- 링크 치수 ---------- */
RIM = 3.2;   RIB = 2.5;
// 베이스
SK_R = 100;  SK_T = 4;  FL_R = 116;  FL_H = 6;        // 스커트 반지름·벽, 바닥 플랜지(클램프가 누르는 곳)
LIP_Z = 70;  SEAT_R = 80;                             // 상판 받침 안쪽 턱 (45° 경사로 시작)
DECK_Z = BASE_H - stack(RED_J1) - T23;                // 상판 아랫면 92
DECK_BOLT_R = 90;
ARCH_W = 84;  ARCH_TOP = 60;                          // 크랭크에 손이 들어가는 아치 창
// 터렛
TD_T = 12;  TD_R = 75;  TW_R = 72;
// 상완 (채널: 안쪽 웹 + 테두리, 바깥쪽이 열림)
UA_R1 = 60;  UA_R2 = 50;  UA_WEB = 4;
Y_UA_IN = -96;                                        // 상완 웹 안쪽 면 = J2 출력면 = J3 고정면
Y_UA_OUT = Y_UA_IN - 50;
// 전완 뒤 (상자: J3 쪽 웹 + 테두리 + J4 벽, +Y 쪽이 열림)
Y_FR = Y_UA_IN + stack(RED_S);                        // -48
FR_HW = 48;  FR_WEB = 4;  FR_BOSS_R = 40;
FR_WALL_Z = D4R - stack(RED_S);                       // J4 고정면 52
/* 7축 (AX7 = 1, 2026-12-14): 상완을 '상완 뒤 + J3 비틀기 관절 + 상완 앞' 으로 바꾼다. 전완부터 끝까지는 그대로.
   관절 이름은 7축 기준으로 J3 = 상완 비틀기(새 축), J4 = 팔꿈치(기존 J3 모듈), J5~J7 = 기존 J4~J6. 코드 안 이름(red_j3 …)은 6축 그대로 두고
   새 축만 'jr' (roll) 로 부른다. 비틀기 축은 상완 방향(L2 의 z)과 나란하고 y = Y_ROLL 을 지난다 — 팔꿈치 벽(y = Y_UA_IN)이 상완 앞의 +Y 끝. */
AX7 = 0;  QR = 0;                            // QR = 상완 비틀기 각도 [deg]
D_ROLL = 110;                                // J2 축 ~ 비틀기 출력면 (모터 NEMA17-60 + 브레이크 + 노브 106 이 벽 아래 상자 안에 들어감)
UR_HW = 48;  UR_R = 58;                      // 상완 뒤: 윗벽 반폭 (RED_S Ø90), J2 쪽 둥근 끝 (J2 플랜지 Ø106)
Y_ROLL = Y_UA_IN - UR_HW;                    // 비틀기 축 y -144
UR_WALL_Z = D_ROLL - stack(RED_S);           // 비틀기 감속기 고정면 62
UF_HW = 48;  UF_R = 50;  UF_DISC_R = 45;     // 상완 앞: 채널 반폭, 팔꿈치 둥근 끝, J3 출력 끝판 원판
// 전완 앞 (채널: -Y 웹이 끝에서 J5 볼이 된다)
Y_CHEEK = -78;                                        // J5 출력면
FF_HW = 35;  FF_TOP = 10;  FF_END = 130;  FF_DISC_R = 45;  CHEEK_R = 36;
// 손목 (L5: 원점 = J5 축 위, +Z = J6 축·툴 방향). J5 벽(-Y) + 테두리 + J6 벽, +Y 쪽이 열려 J5 노브에 손이 닿는다.
D6 = 90;
WR_R = 48;  WR_HW = 38;  WR_TOP_Y = 38;
Y_WR = Y_CHEEK + stack(RED_S);                        // 손목 J5 벽의 감속기 쪽 면 -26
J6_WALL_Z = D6 - RED_J6[1];                           // J6 벽 윗면 69 (툴 면이 J5 축에서 90)
// 책상 클램프 (로컬: 책상 끝 x=0, 책상 쪽 +x, 책상 윗면 z=0)
CL_W = 20;  CL_SP = 20;  CL_END = 100;  CL_BAR = [8, 32];
CL_LOW = [-84, -62];  CL_LOW_LEN = 50;  CL_SCREW_X = 30;
CL_PAD_X = [94, 102];                                 // 누름 발 (스커트 플랜지 위)
X_E = 195;  Y_CL = 50;  DESK_T = 25;                  // 조립 장면: 책상 끝 위치, 클램프 간격, 책상 두께
M8_PITCH = 1.25;  M8_E = 0.35;  SCREW_L = 90;  PAD_D = 24;  PAD_T = 6;

/* ================= 도구 ================= */
module chamfer_square(w, c) {
    h = w / 2;
    polygon([[-h + c, -h], [h - c, -h], [h, -h + c], [h, h - c],
             [h - c, h], [-h + c, h], [-h, h - c], [-h, -h + c]]);
}
module teardrop(d) hull() { circle(d = d); translate([0, d / 2 * sqrt(2) - 0.01]) square(0.02, center = true); }
// XZ 평면 2D 를 y0..y1 두께로 세운다
module slab_xz(y0, y1) translate([0, y1, 0]) rotate([90, 0, 0]) linear_extrude(y1 - y0, convexity = 8) children();
module bolt_hole(m, h) cylinder(d = m + BOLT_CLR, h = h, $fn = 24);
module cbore(m, h) cylinder(d = head_d(m) + CB_CLR, h = h, $fn = 32);
module nut_pocket(m, h) rotate(90) cylinder(d = (nut_af(m) + NUT_CLR) / cos(30), h = h, $fn = 6);
function bolt_xy(pcd, n, a0, k) = pcd / 2 * [cos(a0 + 360 * k / n), sin(a0 + 360 * k / n)];
function mount_xy(m, k) = m[3] / 2 * [k % 2 == 0 ? 1 : -1, k < 2 ? 1 : -1];

// 한 줄 나사 (편심 원을 비틀어 돌출) — nema23_76.scad 와 같은 방식
module thread_rod(d, pitch, len, e) {
    linear_extrude(height = len, twist = -360 * len / pitch, slices = ceil(len / pitch * 16), convexity = 6)
        translate([e, 0]) circle(d = d - 2 * e, $fn = 32);
}

/* ================= 감속기·모터 자리 =================
   R 프레임: z=0 이 하우징 고정면(벽 면), 하우징 z 0..H, 출력 플랜지 z H..H+P. 벽은 z -T..0.
   O 프레임: z=0 이 출력면, 링크 판은 z 0..T, 플랜지는 z -P..0. */
module red_housing(r) cylinder(d = r[0], h = r[1], $fn = 96);
module red_flange_O(r) translate([0, 0, -r[3]]) cylinder(d = r[2], h = r[3], $fn = 96);

module motor_env(m) {      // 모터 프레임: z=0 플랜지 면, 몸체 +z
    linear_extrude(m[1] + m[9]) chamfer_square(m[0], m[0] > 50 ? 5 : 4);                // 몸체 + 브레이크
    translate([0, 0, -1.6]) cylinder(d = m[2], h = 1.6 + EPS);
    translate([0, 0, -m[6]]) cylinder(d = m[5], h = m[6] + m[1] + m[9] + CRANK_GAP);
    if (m[8] > 0) translate([0, 0, m[1] + m[9] + CRANK_GAP]) {   // 크랭크·노브가 도는 공간
        if (m[0] > 50) cylinder(r = m[7], h = m[8]);                                  // 크랭크: 손잡이 핀이 도는 원통
        else { cylinder(r = m[7], h = 6.5); cylinder(r = 6.5, h = m[8]); }            // 노브: Ø35 x 6 원판 + Ø12 허브 (motor_core knob)
    }
    cap = m[0] > 50 ? 13 : 10;
    translate([m[0] / 2 - 1, -8, m[1] - cap + 3]) cube([7, 16, 7]);                     // 후면 커넥터 (motor_core rear_bell, +x 쪽)
}
module motor_R(m, T) translate([0, 0, -T]) rotate([180, 0, 0]) motor_env(m);

// tear: 출력할 때 위쪽이 +y_R 이면 1, -y_R 이면 -1 (가로 구멍의 물방울 꼭짓점 방향)
module wall_cut(r, m, T, tear = 1) {
    translate([0, 0, -T - 1]) linear_extrude(T + 2) rotate(tear > 0 ? 0 : 180) teardrop(m[2] + 1);   // 파일럿·축
    for (k = [0:3]) translate(mount_xy(m, k)) {
        translate([0, 0, -T - 1]) bolt_hole(m[4], T + 2);
        translate([0, 0, -cb_depth(m[4])]) cbore(m[4], cb_depth(m[4]) + 1);
    }
    for (k = [0:r[5] - 1]) translate(bolt_xy(r[4], r[5], r[6], k)) {
        translate([0, 0, -T - 1]) bolt_hole(5, T + 2);
        translate([0, 0, -T - 1]) nut_pocket(5, nut_h(5) + 0.2 + 1);
    }
}
module wall_rods(r, m, T) {
    for (k = [0:3]) translate(mount_xy(m, k)) {
        translate([0, 0, -T]) cylinder(d = m[4], h = T - cb_depth(m[4]));
        translate([0, 0, -cb_depth(m[4])]) cylinder(d = head_d(m[4]), h = head_h(m[4]));
    }
    for (k = [0:r[5] - 1]) translate(bolt_xy(r[4], r[5], r[6], k)) {
        translate([0, 0, -T + nut_h(5) + 0.2]) cylinder(d = 5, h = T - nut_h(5) - 0.2 + r[1]);
        translate([0, 0, r[1]]) cylinder(d = head_d(5), h = head_h(5));
    }
}
module out_cut(r, Tp) for (k = [0:r[8] - 1]) translate(bolt_xy(r[7], r[8], r[9], k)) {
    translate([0, 0, -1]) bolt_hole(5, Tp + 2);
    translate([0, 0, Tp - cb_depth(5)]) cbore(5, cb_depth(5) + 1);
}
module out_rods(r, Tp) for (k = [0:r[8] - 1]) translate(bolt_xy(r[7], r[8], r[9], k)) {
    translate([0, 0, -(r[3] - 1)]) cylinder(d = 5, h = r[3] - 1 + Tp - cb_depth(5));
    translate([0, 0, Tp - cb_depth(5)]) cylinder(d = head_d(5), h = head_h(5));
}

/* ================= 프레임 (관절 각도 Q 반영) ================= */
module F_R1() translate([0, 0, BASE_H - stack(RED_J1)]) children();
module F_L1() translate([0, 0, BASE_H]) rotate([0, 0, Q[0]]) children();
module F_R2() translate([0, Y_UA_IN + stack(RED_J2), D1]) rotate([90, 0, 0]) children();      // L1 안
module F_L2() F_L1() translate([0, 0, D1]) rotate([0, Q[1], 0]) children();
module F_O2() translate([0, Y_UA_IN, 0]) rotate([90, 0, 0]) children();                        // L2 안
module F_R3() translate([0, Y_UA_IN, A2]) rotate([-90, 0, 0]) children();                      // L2 안
module F_LR() F_L2() translate([0, Y_ROLL, 0]) rotate([0, 0, QR]) translate([0, -Y_ROLL, 0]) children();   // 7축: 비틀기 뒤 (QR = 0 이면 L2 와 같음)
module F_U() { if (AX7 == 1) F_LR() children(); else F_L2() children(); }                      // 팔꿈치 모듈이 붙는 상완 쪽 프레임
module F_RR() translate([0, Y_ROLL, UR_WALL_Z]) children();                                    // L2 안: 비틀기 감속기 R 프레임
module F_OR() translate([0, Y_ROLL, D_ROLL]) children();                                       // LR 안: 비틀기 출력면
module F_L3() F_U() translate([0, 0, A2]) rotate([0, Q[2], 0]) children();
module F_O3() translate([0, Y_FR, 0]) rotate([-90, 0, 0]) children();                          // L3 안
module F_R4() translate([0, 0, FR_WALL_Z]) children();                                         // L3 안
module F_L4() F_L3() translate([0, 0, D4R]) rotate([0, 0, Q[3]]) children();
module F_O5() translate([0, Y_CHEEK, D4F]) rotate([90, 0, 0]) children();                      // L4 안
module F_R5() translate([0, 0, D4F]) rotate([0, Q[4], 0])
    translate([0, Y_CHEEK + stack(RED_S), 0]) rotate([90, 0, 0]) children();                   // L4 안, 손목 쪽
module F_L5() F_L4() translate([0, 0, D4F]) rotate([0, Q[4], 0]) children();
module F_R5w() translate([0, Y_WR, 0]) rotate([90, 0, 0]) children();                         // L5 안 (= F_R5)
module F_R6() translate([0, 0, J6_WALL_Z]) children();                                          // L5 안
module F_CL(s) translate([X_E, s * Y_CL, 0]) rotate([0, 0, 180]) children();

/* ================= 부품 ================= */

// 베이스 스커트: 바로 세워 출력 (바닥 플랜지가 베드). 상판 받침 턱은 45° 경사.
module base_skirt() difference() {
    rotate_extrude($fn = 180) polygon([
        [SK_R - SK_T, 0], [FL_R, 0], [FL_R, FL_H], [SK_R, FL_H], [SK_R, DECK_Z],
        [SEAT_R, DECK_Z], [SEAT_R, DECK_Z - 6], [SK_R - SK_T, LIP_Z]]);
    // 크랭크·볼트에 손이 닿는 뾰족 아치 4개 (꼭대기 45° — 받침 없이 출력)
    for (a = [0:90:270]) rotate(a) rotate([90, 0, 90]) linear_extrude(SK_R + 30)
        polygon([[-ARCH_W / 2, FL_H], [ARCH_W / 2, FL_H], [ARCH_W / 2, ARCH_TOP - ARCH_W / 2],
                 [0, ARCH_TOP], [-ARCH_W / 2, ARCH_TOP - ARCH_W / 2]]);
    for (k = [0:7]) rotate(22.5 + 45 * k) translate([DECK_BOLT_R, 0, 0]) {
        translate([0, 0, LIP_Z - 10]) bolt_hole(5, DECK_Z - LIP_Z + 11);
        translate([0, 0, LIP_Z - 10]) nut_pocket(5, DECK_Z - 6 - (LIP_Z - 10));   // 아래에서 너트를 밀어 넣는다
    }
}

// 베이스 상판: J1 벽 (감속기 위, 모터 아래). 윗면을 베드에 두고 출력.
module base_deck() difference() {
    translate([0, 0, DECK_Z]) cylinder(r = SK_R, h = T23, $fn = 180);
    F_R1() wall_cut(RED_J1, M23_56, T23);
    for (k = [0:7]) rotate(22.5 + 45 * k) translate([DECK_BOLT_R, 0, DECK_Z - 1]) {
        bolt_hole(5, T23 + 2);
        translate([0, 0, T23 + 1 - cb_depth(5)]) cbore(5, cb_depth(5) + 1);
    }
    // 하우징 아래, 볼트가 없는 고리 구간을 비운다
    for (k = [0:5]) rotate(60 * k) translate([0, 0, DECK_Z - 1]) linear_extrude(T23 + 2)
        offset(r = 4) offset(delta = -4) intersection() {
            difference() { circle(r = 65, $fn = 120); circle(r = 41, $fn = 120); }
            polygon([[0, 0], [100 * cos(-20), 100 * sin(-20)], [100, 0], [100 * cos(20), 100 * sin(20)]]);
        }
}

// 어깨 터렛: 원판(J1 출력) + J2 벽 + 받침 리브. 원판을 베드에 두고 출력.
module turret() difference() {
    union() {
        cylinder(r = TD_R, h = TD_T, $fn = 120);
        F_R2() translate([0, 0, -T23]) linear_extrude(T23)
            hull() { circle(r = TW_R, $fn = 120); translate([-TW_R, -D1]) square([2 * TW_R, 1]); }
        y_w = Y_UA_IN + stack(RED_J2) + T23;   // 벽의 모터 쪽 면 (-28)
        for (x = [-60, 52]) translate([x, 0, 0]) rotate([90, 0, 90]) linear_extrude(8)
            polygon([[y_w - 1, TD_T - EPS], [15, TD_T - EPS], [y_w - 1, TD_T + 44]]);
        translate([-4, 0, 0]) rotate([90, 0, 90]) linear_extrude(8)
            polygon([[y_w - 1, TD_T - EPS], [28, TD_T - EPS], [-8, 48], [y_w - 1, 48]]);
    }
    F_R2() wall_cut(RED_J2, M23_76, T23);
    translate([0, 0, -1]) out_cut(RED_J1, TD_T + 1);
    translate([0, 0, -1]) cylinder(d = 40, h = TD_T + 2);   // 배선 통로
}

// 상완: 웹(안쪽 면)을 베드에 두고 출력. 바깥쪽(-Y)으로 열린 채널 + 워런 트러스 리브.
module ua_outline(off = 0) offset(delta = off) hull() { circle(r = UA_R1, $fn = 120); translate([0, A2]) circle(r = UA_R2, $fn = 120); }
UA_RIB_Z = [70, 113, 156, 199, 242];
module ua_ribs2d() intersection() {
    ua_outline();
    for (i = [0:len(UA_RIB_Z) - 2]) hull() {
        translate([(i % 2 == 0 ? -1 : 1) * 60, UA_RIB_Z[i]]) circle(d = RIB, $fn = 12);
        translate([(i % 2 == 0 ? 1 : -1) * 60, UA_RIB_Z[i + 1]]) circle(d = RIB, $fn = 12);
    }
}
module ua_windows() offset(r = 3) offset(delta = -3) difference() {
    intersection() { ua_outline(-RIM - 5); translate([-100, 66]) square([200, 180]); }
    offset(delta = 5) ua_ribs2d();
}
module upper_arm() difference() {
    union() {
        slab_xz(Y_UA_IN - UA_WEB, Y_UA_IN) difference() { ua_outline(); ua_windows(); }
        slab_xz(Y_UA_IN - PLATE, Y_UA_IN) { circle(r = UA_R1, $fn = 120); translate([0, A2]) circle(r = UA_R2, $fn = 120); }
        slab_xz(Y_UA_OUT, Y_UA_IN - EPS) { difference() { ua_outline(); ua_outline(-RIM); } ua_ribs2d(); }
    }
    F_O2() out_cut(RED_J2, PLATE);
    F_R3() wall_cut(RED_S, M17_60, T17);
}

// ---- 7축 상완 뒤: J2 쪽 웹을 베드에 두고 출력. -Y 쪽이 열린 상자 (J2 쪽 웹 + 테두리 + 비틀기 벽) — 비틀기 모터 노브에 손이 닿는다.
module ur_outline() hull() { circle(r = UR_R, $fn = 120); translate([-UR_HW, 0]) square([2 * UR_HW, UR_WALL_Z]); }
module upper_rear() difference() {
    union() {
        slab_xz(Y_UA_IN - FR_WEB, Y_UA_IN) ur_outline();
        slab_xz(Y_UA_IN - PLATE, Y_UA_IN) circle(r = UR_R, $fn = 120);
        slab_xz(Y_ROLL - UR_HW, Y_UA_IN - FR_WEB + EPS) difference() { ur_outline(); offset(delta = -RIM) ur_outline(); }
        translate([-UR_HW, Y_ROLL - UR_HW, UR_WALL_Z - T17]) cube([2 * UR_HW, 2 * UR_HW, T17]);
    }
    F_O2() out_cut(RED_J2, PLATE);
    F_RR() wall_cut(RED_S, M17_60, T17, -1);
}
// ---- 7축 상완 앞: 팔꿈치 웹을 베드에 두고 출력. 비틀기 출력 끝판 + 팔꿈치 웹 채널 (-Y 쪽이 열려 팔꿈치 모터가 지나간다).
module uf_web2d() hull() { translate([-UF_HW, D_ROLL]) square([2 * UF_HW, A2 - D_ROLL]); translate([0, A2]) circle(r = UF_R, $fn = 120); }
module upper_front() difference() {
    union() {
        translate([0, 0, D_ROLL]) linear_extrude(PLATE) union() {   // 비틀기 출력 끝판: 원판 + 웹까지 잇는 사각
            translate([0, Y_ROLL]) circle(r = UF_DISC_R, $fn = 120);
            translate([-UF_HW, Y_UA_OUT]) square([2 * UF_HW, Y_UA_IN - Y_UA_OUT]);
        }
        slab_xz(Y_UA_IN - UA_WEB, Y_UA_IN) difference() {
            uf_web2d();
            for (s = [-1, 1]) hull() { translate([s * 22, D_ROLL + 32]) circle(r = 11); translate([s * 22, A2 - 78]) circle(r = 11); }
        }
        slab_xz(Y_UA_IN - PLATE, Y_UA_IN) translate([0, A2]) circle(r = UF_R, $fn = 120);
        slab_xz(Y_UA_OUT, Y_UA_IN - EPS) difference() { uf_web2d(); offset(delta = -RIM) uf_web2d(); }
        // 가운데 리브: 끝판의 바깥쪽 원판을 웹으로 잇는다 (빗변 45°)
        translate([-1.5, 0, 0]) rotate([90, 0, 90]) linear_extrude(3)
            polygon([[Y_ROLL - UF_DISC_R + 2, D_ROLL + PLATE - EPS], [Y_UA_IN - EPS, D_ROLL + PLATE - EPS],
                     [Y_UA_IN - EPS, D_ROLL + PLATE + (Y_UA_IN - Y_ROLL + UF_DISC_R - 2)]]);
    }
    F_OR() out_cut(RED_S, PLATE);
    F_R3() wall_cut(RED_S, M17_60, T17);
}

// 전완 뒤: J3 쪽 웹을 베드에 두고 출력. +Y 쪽이 열린 상자 — J4 모터 노브에 손이 닿는다.
module fr_outline() hull() { circle(r = FR_HW, $fn = 120); translate([-FR_HW, 0]) square([2 * FR_HW, FR_WALL_Z]); }
module forearm_rear() difference() {
    union() {
        slab_xz(Y_FR, Y_FR + FR_WEB) fr_outline();
        slab_xz(Y_FR, Y_FR + PLATE) circle(r = FR_BOSS_R);
        slab_xz(Y_FR + FR_WEB - EPS, FR_HW) difference() { fr_outline(); offset(delta = -RIM) fr_outline(); }
        translate([-FR_HW, Y_FR, FR_WALL_Z - T17]) cube([2 * FR_HW, FR_HW - Y_FR, T17]);
    }
    F_O3() out_cut(RED_S, PLATE);
    F_R4() wall_cut(RED_S, M17_40, T17);
}

// 전완 앞: J5 볼 바깥면을 베드에 두고 출력. J4 끝판 + -Y 웹 채널, 끝은 볼만 남아 손목이 꺾일 자리를 비운다.
module ff_web2d() hull() { translate([-FF_HW, 0]) square([2 * FF_HW, FF_END]); translate([0, D4F]) circle(r = CHEEK_R, $fn = 96); }
module forearm_front() difference() {
    union() {
        linear_extrude(PLATE) union() {
            circle(r = FF_DISC_R, $fn = 120);
            translate([-FF_HW, Y_CHEEK - PLATE]) square([2 * FF_HW, FF_TOP - Y_CHEEK + PLATE]);
        }
        slab_xz(Y_CHEEK - PLATE, Y_CHEEK) difference() {
            ff_web2d();
            for (s = [-1, 1]) hull() { translate([s * 17.5, 22]) circle(r = 10); translate([s * 17.5, 112]) circle(r = 10); }
        }
        for (x = [-FF_HW, FF_HW - RIM]) translate([x, Y_CHEEK - EPS, 0]) cube([RIM, FF_TOP - Y_CHEEK + EPS, FF_END]);
        translate([-FF_HW, Y_CHEEK - EPS, FF_END - RIM]) cube([2 * FF_HW, FF_TOP - Y_CHEEK + EPS, RIM]);
        // 가운데 리브: J4 끝판의 위쪽 원판을 웹으로 잇는다 (빗변 45°)
        translate([-1.5, 0, 0]) rotate([90, 0, 90]) linear_extrude(3)
            polygon([[FF_DISC_R - 2, PLATE - EPS], [Y_CHEEK, PLATE - EPS], [Y_CHEEK, PLATE + FF_DISC_R - 2 - Y_CHEEK]]);
    }
    out_cut(RED_S, PLATE);
    F_O5() { out_cut(RED_S, PLATE); translate([0, 0, -1]) cylinder(d = 20, h = PLATE + 2); }
}

// 손목: J6 벽 윗면을 베드에 두고 출력 (J5 벽·테두리가 세로로 선다).
module wr_outline() hull() { circle(r = WR_R, $fn = 120); translate([-WR_HW, 0]) square([2 * WR_HW, J6_WALL_Z]); }
function j6_bolt_xy(k) = RED_J6[3] / 2 * [cos(RED_J6[4] + 360 * k / RED_J6[2]), sin(RED_J6[4] + 360 * k / RED_J6[2])];
module j6_wall_cut() {   // R6 프레임, 벽 z -T..0
    translate([0, 0, -T17 - 1]) cylinder(d = M17_34[2] + 1, h = T17 + 2);
    for (k = [0:3]) translate(mount_xy(M17_34, k)) {   // 모터 볼트: 유성기어 쪽에서 모터 엔드벨 암나사로
        translate([0, 0, -T17 - 1]) bolt_hole(3, T17 + 2);
        translate([0, 0, -cb_depth(3)]) cbore(3, cb_depth(3) + 1);
    }
    for (k = [0:RED_J6[2] - 1]) translate(j6_bolt_xy(k)) {   // 하우징 볼트: 모터 쪽에서 하우징 암나사로
        translate([0, 0, -T17 - 1]) bolt_hole(5, T17 + 2);
        translate([0, 0, -T17 - 1]) cbore(5, cb_depth(5) + 1);
    }
}
module j6_rods() {
    for (k = [0:3]) translate(mount_xy(M17_34, k)) {
        translate([0, 0, -T17]) cylinder(d = 3, h = T17 - cb_depth(3));
        translate([0, 0, -cb_depth(3)]) cylinder(d = head_d(3), h = head_h(3));
    }
    for (k = [0:RED_J6[2] - 1]) translate(j6_bolt_xy(k)) {
        translate([0, 0, -T17 + cb_depth(5) - head_h(5)]) cylinder(d = head_d(5), h = head_h(5));
        translate([0, 0, -T17 + cb_depth(5)]) cylinder(d = 5, h = T17 - cb_depth(5) + 8);
    }
}
module wrist() difference() {
    union() {
        slab_xz(Y_WR, Y_WR + T17) wr_outline();
        slab_xz(Y_WR + T17 - EPS, WR_TOP_Y) difference() { wr_outline(); offset(delta = -RIM) wr_outline(); }
        translate([-WR_HW, -WR_HW, J6_WALL_Z - T17]) cube([2 * WR_HW, WR_TOP_Y + WR_HW, T17]);
    }
    F_R5w() wall_cut(RED_S, M17_40, T17, tear = -1);
    F_R6() j6_wall_cut();
}

// 책상 클램프: 옆으로 눕혀 출력. 위 팔 끝의 누름 발이 베이스 바닥 플랜지를 누르고, 아래 팔의 M8 나사가 책상 밑을 민다.
module clamp2d() {
    translate([-CL_SP, CL_LOW[0]]) square([CL_SP, CL_BAR[1] - CL_LOW[0]]);
    translate([-CL_SP, CL_LOW[0]]) square([CL_SP + CL_LOW_LEN, CL_LOW[1] - CL_LOW[0]]);
    translate([-CL_SP, CL_BAR[0]]) square([CL_SP + CL_END, CL_BAR[1] - CL_BAR[0]]);
    for (c = [[CL_BAR[0], -1], [CL_LOW[1], 1]])   // 안쪽 모서리 필릿 r6
        difference() {
            translate([0, c[1] > 0 ? c[0] : c[0] - 6]) square(6);
            translate([6, c[0] + 6 * c[1]]) circle(r = 6);
        }
}
module clamp() difference() {
    union() {
        slab_xz(-CL_W / 2, CL_W / 2) clamp2d();
        // 누름 발: 위 팔 끝 아래, 폭 10 (출력할 때 아래로 2 mm 처마)
        translate([CL_PAD_X[0], -5, FL_H]) cube([CL_PAD_X[1] - CL_PAD_X[0], 10, CL_BAR[0] - FL_H + EPS]);
    }
    translate([CL_SCREW_X, 0, CL_LOW[0] - 1]) cylinder(d = 8 + 0.6, h = CL_LOW[1] - CL_LOW[0] + 2);
    nz = (CL_LOW[0] + CL_LOW[1]) / 2 - (nut_h(8) + 0.3) / 2;
    hull() for (y = [0, CL_W]) translate([CL_SCREW_X, y, nz]) nut_pocket(8, nut_h(8) + 0.3);   // +Y 면에서 너트를 밀어 넣는다
}
module clamp_screw() {   // 로컬: 손잡이 아랫면 z=0
    difference() {
        cylinder(d = 30, h = 10, $fn = 64);
        for (k = [0:9]) rotate(36 * k) translate([16, 0, -1]) cylinder(d = 5, h = 12, $fn = 16);
    }
    translate([0, 0, 10 - EPS]) thread_rod(8, M8_PITCH, SCREW_L, M8_E);
    translate([0, 0, 10 + SCREW_L - EPS]) cylinder(d = 6, h = 5, $fn = 32);
}
module clamp_nut() difference() {
    rotate(90) cylinder(d = nut_af(8) / cos(30), h = nut_h(8), $fn = 6);
    translate([0, 0, -1]) thread_rod(8 + 0.4, M8_PITCH, nut_h(8) + 2, M8_E);
}
module clamp_pad() difference() {
    cylinder(d = PAD_D, h = PAD_T, $fn = 64);
    translate([0, 0, -1]) cylinder(d = 6.4, h = 5, $fn = 32);
}
SCREW_Z = -DESK_T - PAD_T + 4 - 5 - SCREW_L - 10;   // 조립 장면: 패드가 책상 밑면에 닿는 위치
module clamp_set() {
    color("SteelBlue") clamp();
    color("DimGray") translate([CL_SCREW_X, 0, SCREW_Z]) clamp_screw();
    color("DimGray") translate([CL_SCREW_X, 0, -DESK_T - PAD_T]) clamp_pad();
}

/* ================= 덮개 =================
   실물에서 배선이 지나는 열린 면을 닫는다. 링크는 이미 출력 신청했으므로 링크에 구멍을 더하지 않고,
   덮개 안쪽의 얇은 탭이 테두리·리브 안쪽 면에 끼워져 마찰로 붙는다 (탭 끝 혹이 벽면을 0.2 mm 넘어 눌림).
   손 구동 자리(크랭크·노브·브레이크 해제 링)는 덮지 않는다: 전완 뒤(J4 노브)는 열어 두고,
   베이스 아치는 4곳 중 3곳만 막아 J1 크랭크에 손이 들어갈 1곳을 남긴다 (어느 곳을 열지는 조립 때 고름).
   모든 덮개는 바깥면을 베드에 두고 받침 없이 출력 (아치 덮개만 세워서). */
CV_T = 3;  CV_C = 0.2;  CV_LIP = [1.2, 8];  CV_BUMP = 0.2;  CV_MOT = 1.5;   // 판 두께, 탭 틈, 탭 두께·깊이, 혹이 벽면을 넘는 양, 모터 구멍 여유
// 탭 휨: 혹 위치 a≈6.4 mm 에서 0.4 mm -> 변형률 1.5·t·δ/a² ≈ 1.8 % (PLA 항복 ~3 % 아래)
CV_BAND = [12, 30];                                                          // 탭 길이, 간격
BUMP = 1;   // 검사(clash)에서는 0 — 혹은 일부러 눌려 끼우는 간섭

// 띠 무늬: 열린 면 둘레 고리와 겹치는 곳만 탭이 된다
module cv_bands(h = true, v = true, lo = -400, hi = 400) {
    if (h) for (k = [0:floor((hi - lo) / CV_BAND[1])]) translate([lo, lo + k * CV_BAND[1]]) square([hi - lo, CV_BAND[0]]);
    if (v) for (k = [0:floor((hi - lo) / CV_BAND[1])]) translate([lo + k * CV_BAND[1], lo]) square([CV_BAND[0], hi - lo]);
}
// 덮개 로컬: 2D (u, v) 평면, 맞닿는 면 w=0, 판은 w -CV_T..0, 탭은 w 0..CV_LIP[1].
// children(0) 바깥 윤곽, children(1) 열린 면(탭이 안쪽 면에 닿는 구멍), children(2) 뚫을 구멍, children(3) 탭 띠 무늬
module cv_generic() {
    difference() {
        translate([0, 0, -CV_T]) linear_extrude(CV_T) children(0);
        translate([0, 0, -CV_T - 1]) linear_extrude(CV_T + 2) children(2);
    }
    difference() {
        union() {
            linear_extrude(CV_LIP[1]) intersection() {
                difference() { offset(delta = -CV_C) children(1); offset(delta = -CV_C - CV_LIP[0]) children(1); }
                children(3);
            }
            if (BUMP == 1) for (b = [[CV_LIP[1] - 3, 1.4, CV_BUMP], [CV_LIP[1] - 1.6, 1.6, CV_BUMP / 2]])   // 혹 [깊이, 높이, 벽 넘는 양] — 끝 쪽은 반만 (끼울 때 미끄러져 들어감)
                translate([0, 0, b[0]]) linear_extrude(b[1]) intersection() {
                    difference() { offset(delta = b[2]) children(1); offset(delta = -CV_C - EPS) children(1); }
                    children(3);
                }
        }
        translate([0, 0, -1]) linear_extrude(CV_LIP[1] + 2) offset(delta = 1) children(2);
    }
}
// 모델 좌표의 물체를 XZ 평면으로 투영 (y 범위 y0..y1 만)
module xz_shadow(y0, y1) mirror([0, 1]) projection() rotate([90, 0, 0])
    intersection() { children(); translate([-500, y0, -500]) cube([1000, y1 - y0, 1500]); }

// 상완 바깥(-Y) 채널 덮개: 2조각, 이음매는 두 번째 리브(113 -> 156) 중심선 위
UA_SEAM = [[-60, 156], [60, 113]];   // 왼쪽 -> 오른쪽 (법선이 위를 향하게)
module ua_half2d(k) {   // k=0 아래(J2 쪽), 1 위(J3 쪽). 이음매 틈 0.3
    d = UA_SEAM[1] - UA_SEAM[0];  n = [-d[1], d[0]] / norm(d);    // 이음매 법선 (위쪽)
    m = (UA_SEAM[0] + UA_SEAM[1]) / 2 + n * (k == 0 ? -0.15 : 0.15);
    a = atan2(d[1], d[0]);
    translate(m) rotate(a) translate([-500, k == 0 ? -1000 : 0]) square([1000, 1000]);
}
module ua_cover(k) {
    y0 = Y_UA_OUT;
    translate([0, y0, 0]) rotate([90, 0, 0]) mirror([0, 0, 1])  // 로컬 w = +Y (상완 안쪽 방향), (u, v) = (x, z)
        cv_generic() {
            intersection() { ua_outline(); ua_half2d(k); }
            difference() { ua_outline(-RIM); ua_ribs2d(); }
            union() {
                offset(delta = CV_MOT) xz_shadow(y0 - CV_T - 1, y0 + CV_LIP[1] + 1) F_R3() motor_R(M17_60, T17);
                offset(delta = -EPS) difference() { square([1000, 1000], center = true); ua_half2d(k); }
            }
            cv_bands(v = false);
        }
}
// 7축 상완 앞 -Y 채널 덮개 (끝판 위 ~ 팔꿈치 끝). 팔꿈치 모터가 지나는 구멍 + 가운데 45° 리브가 판을 지나는 틈.
// 상완 뒤 상자는 비틀기 모터 노브·브레이크 해제 링에 손이 닿아야 하므로 덮지 않는다 (전완 뒤와 같은 규칙).
UF_RIB_Z = function(y) D_ROLL + PLATE + (y - (Y_ROLL - UF_DISC_R + 2));   // 리브 빗변 높이 (y 에서)
module uf_cover() {
    y0 = Y_UA_OUT;
    translate([0, y0, 0]) rotate([90, 0, 0]) mirror([0, 0, 1])  // 로컬 w = +Y (채널 안쪽), (u, v) = (x, z)
        cv_generic() {
            intersection() { uf_web2d(); translate([-200, D_ROLL + PLATE]) square([400, 400]); }
            intersection() { offset(delta = -RIM) uf_web2d(); translate([-200, D_ROLL + PLATE]) square([400, 400]); }
            union() {
                offset(delta = CV_MOT) xz_shadow(y0 - CV_T - 1, y0 + CV_LIP[1] + 1) F_R3() motor_R(M17_60, T17);
                translate([-1.5 - 0.3, 0]) square([3.6, UF_RIB_Z(y0 + CV_LIP[1]) + 0.5]);
            }
            cv_bands(v = false);
        }
}
// 전완 앞 +Y 덮개 (z 8..130). 가운데 45° 리브가 아래쪽에서 판을 뚫고 나오므로 틈을 낸다.
FF_RIB_TOP = FF_DISC_R - 2 + PLATE;           // 리브 빗변: y + z = 51
module ff_cover() {
    translate([0, FF_TOP, 0]) rotate([90, 0, 0])   // 로컬 w = -Y (채널 안쪽), (u, v) = (x, z)
        cv_generic() {
            translate([-FF_HW, PLATE]) square([2 * FF_HW, FF_END - PLATE]);
            difference() {
                translate([-FF_HW + RIM, PLATE]) square([2 * (FF_HW - RIM), FF_END - RIM - PLATE]);
                translate([-1.5, 0]) square([3, FF_RIB_TOP - (FF_TOP - CV_LIP[1]) + 1]);
            }
            translate([-1.5 - 0.3, 0]) square([3.6, FF_RIB_TOP - FF_TOP + 0.5]);
            cv_bands(lo = -200, hi = 200);
        }
}
// 손목 +Y 덮개: J5 모터(브레이크)가 지나는 구멍. 해제 링·노브는 덮개 바깥 (y 55~68).
module wr_cover() {
    translate([0, WR_TOP_Y, 0]) rotate([90, 0, 0])   // 로컬 w = -Y
        cv_generic() {
            wr_outline();
            intersection() { offset(delta = -RIM) wr_outline(); translate([-100, -100]) square([200, 100 + J6_WALL_Z - T17]); }
            offset(delta = CV_MOT) xz_shadow(WR_TOP_Y - CV_LIP[1] - 1, WR_TOP_Y + CV_T + 1) {
                F_R5w() motor_R(M17_40, T17);  F_R6() motor_R(M17_34, T17); }
            cv_bands(lo = -200, hi = 200);
        }
}
// J5 볼 바깥 마개: 출력 볼트 머리 4개를 가린다. 가운데 Ø20 구멍에 갈래 3개 관이 끼워진다.
CAP_R = 32;  CAP_T = 2.5;  CAP_PEG = [20, 1.6, 6];   // 반지름, 두께, 관 [구멍 지름, 벽, 길이]
module j5_cap() translate([0, Y_CHEEK - PLATE, D4F]) rotate([-90, 0, 0]) {   // 로컬 z = +Y (볼 안쪽)
    translate([0, 0, -CAP_T]) cylinder(r1 = CAP_R - 1, r2 = CAP_R, h = CAP_T, $fn = 120);
    difference() {
        union() {
            cylinder(d = CAP_PEG[0] - 2 * CV_C, h = CAP_PEG[2], $fn = 64);
            if (BUMP == 1) translate([0, 0, CAP_PEG[2] - 3]) cylinder(d = CAP_PEG[0] - 2 * CV_C + 2 * CV_BUMP, h = 1.4, $fn = 64);
        }
        translate([0, 0, -1]) cylinder(d = CAP_PEG[0] - 2 * CV_C - 2 * CAP_PEG[1], h = CAP_PEG[2] + 2, $fn = 64);
        for (k = [0:2]) rotate(120 * k + 90) translate([0, -1, 1.5]) cube([20, 2, CAP_PEG[2]]);
    }
}
// 베이스 아치 덮개 (a = 0 / 90 / 180 / 270 자리 중 하나): 스커트 바깥에 붙는 굽은 판 + 옆 탭 2개가 벽 안쪽에 걸린다
ARCH_CV_T = 2.4;  ARCH_OV = 3;
module arch2d(off = 0) offset(delta = off) polygon([[-ARCH_W / 2, FL_H], [ARCH_W / 2, FL_H], [ARCH_W / 2, ARCH_TOP - ARCH_W / 2],
                                                     [0, ARCH_TOP], [-ARCH_W / 2, ARCH_TOP - ARCH_W / 2]]);
module arch_cover(a = 0) rotate(a) {
    difference() {
        intersection() {
            difference() { cylinder(r = SK_R + ARCH_CV_T, h = 100, $fn = 360); translate([0, 0, -1]) cylinder(r = SK_R, h = 102, $fn = 360); }
            rotate([90, 0, 90]) linear_extrude(SK_R + 10) intersection() { arch2d(ARCH_OV); translate([-100, FL_H]) square([200, 100]); }
        }
        translate([SK_R - 5, -7, FL_H - 1]) cube([10, 14, 4]);   // 손톱 홈 (빼낼 때)
    }
    xo = sqrt(SK_R * SK_R - (ARCH_W / 2 - CV_C - CV_LIP[0]) ^ 2);          // 탭 뿌리 (판 안쪽 면)
    xi = sqrt((SK_R - SK_T) ^ 2 - (ARCH_W / 2) ^ 2);                          // 벽 안쪽 면 (옆면 끝)
    for (s = [-1, 1]) mirror([0, s < 0 ? 1 : 0, 0]) translate([0, 0, FL_H + 2]) linear_extrude(ARCH_TOP - ARCH_W / 2 - FL_H - 4)
        polygon(concat([[xi - 3, ARCH_W / 2 - CV_C - CV_LIP[0]], [xo + 0.5, ARCH_W / 2 - CV_C - CV_LIP[0]],
                        [xo + 0.5, ARCH_W / 2 - CV_C]],
                       BUMP == 1 ? [[xi - 0.4, ARCH_W / 2 - CV_C], [xi - 0.4, ARCH_W / 2 + 0.25], [xi - 1.4, ARCH_W / 2 + 0.25]] : [],
                       [[xi - 3, ARCH_W / 2 - CV_C]]));
}
ARCH_CV_AT = [180, 90, 270];   // 조립 장면에서 막는 아치 (0° = 클램프 쪽은 열어 둠)
COVERS = ["cover_ua_lo", "cover_ua_hi", "cover_ff", "cover_wr", "cap_j5", "arch_cover"];

/* ================= 출력 방향 ================= */
module print_part(name) {
    if (name == "base_skirt") base_skirt();
    else if (name == "base_deck") translate([0, 0, DECK_Z + T23]) rotate([180, 0, 0]) base_deck();
    else if (name == "turret") turret();
    else if (name == "upper_arm") translate([0, 0, Y_UA_IN]) rotate([-90, 0, 0]) upper_arm();
    else if (name == "upper_rear") translate([0, 0, Y_UA_IN]) rotate([-90, 0, 0]) upper_rear();
    else if (name == "upper_front") translate([0, 0, Y_UA_IN]) rotate([-90, 0, 0]) upper_front();
    else if (name == "forearm_rear") translate([0, 0, -Y_FR]) rotate([90, 0, 0]) forearm_rear();
    else if (name == "forearm_front") translate([0, 0, -(Y_CHEEK - PLATE)]) rotate([90, 0, 0]) forearm_front();
    else if (name == "wrist") translate([0, 0, J6_WALL_Z]) rotate([180, 0, 0]) wrist();
    else if (name == "clamp") translate([0, 0, CL_W / 2]) rotate([90, 0, 0]) clamp();
    else if (name == "clamp_screw") clamp_screw();
    else if (name == "clamp_nut") clamp_nut();
    else if (name == "clamp_pad") clamp_pad();
    else if (name == "cover_ua_lo") translate([0, 0, -(Y_UA_OUT - CV_T)]) rotate([90, 0, 0]) ua_cover(0);
    else if (name == "cover_ua_hi") translate([0, 0, -(Y_UA_OUT - CV_T)]) rotate([90, 0, 0]) ua_cover(1);
    else if (name == "cover_uf") translate([0, 0, -(Y_UA_OUT - CV_T)]) rotate([90, 0, 0]) uf_cover();
    else if (name == "cover_ff") translate([0, 0, FF_TOP + CV_T]) rotate([-90, 0, 0]) ff_cover();
    else if (name == "cover_wr") translate([0, 0, WR_TOP_Y + CV_T]) rotate([-90, 0, 0]) wr_cover();
    else if (name == "cap_j5") translate([0, 0, -(Y_CHEEK - PLATE - CAP_T)]) rotate([90, 0, 0]) j5_cap();
    else if (name == "arch_cover") translate([0, 0, -FL_H]) arch_cover(0);
}

/* ================= 조립 장면 (자세 Q) ================= */
LINKS = ["base_skirt", "base_deck", "clamp_a", "clamp_b", "turret", "upper_arm", "upper_rear", "upper_front", "forearm_rear", "forearm_front", "wrist",
         "cover_ua_lo", "cover_ua_hi", "cover_uf", "cover_ff", "cover_wr", "cap_j5", "arch_0", "arch_90", "arch_180", "arch_270"];   // 아치 덮개는 4자리 모두 검사
OTHERS = ["desk", "red_j1", "motor_j1", "flange_j1", "red_j2", "motor_j2", "flange_j2", "red_jr", "motor_jr", "flange_jr", "red_j3", "motor_j3",
          "flange_j3", "red_j4", "motor_j4", "flange_j4", "flange_j5", "red_j5", "motor_j5", "red_j6", "motor_j6", "gripper",
          "clamp_screws"];
// 그리퍼 (gripper.scad, 손가락 사이 30 mm): 툴 면(J6 하우징 윗면)에 붙는다. gripper_build.py 가 내보낸 STL
// 빠른 교체 결합부 (toolchanger.scad): QC = 1 이면 J6 툴 면에 J6 판 + 도구 판, 그리퍼는 어댑터 없이 QC_H 바깥
QC = 1;  QC_H = 12.8;
module F_G() F_L5() F_R6() translate([0, 0, RED_J6[1] + (QC == 1 ? QC_H : 0)]) children();
module F_T() F_L5() F_R6() translate([0, 0, RED_J6[1]]) children();   // 툴 면
module qc_plates() import("stl/toolchanger/qc_plates.stl", convexity = 8);
module gripper_stl(part) import(str("stl/gripper/", part, ".stl"), convexity = 8);

module body(n) {
    if (n == "desk") translate([X_E - 450, -250, -DESK_T]) cube([450, 500, DESK_T]);
    else if (n == "base_skirt") base_skirt();
    else if (n == "base_deck") base_deck();
    else if (n == "clamp_a") F_CL(1) clamp();
    else if (n == "clamp_b") F_CL(-1) clamp();
    else if (n == "clamp_screws") for (s = [-1, 1]) F_CL(s) translate([CL_SCREW_X, 0, SCREW_Z]) {
        cylinder(d = 30, h = 10); cylinder(d = 8, h = SCREW_L + 10); translate([0, 0, SCREW_L + 10 + 5 - 4]) cylinder(d = PAD_D, h = PAD_T); }
    else if (n == "red_j1") F_R1() red_housing(RED_J1);
    else if (n == "motor_j1") F_R1() motor_R(M23_56, T23);
    else if (n == "flange_j1") F_L1() red_flange_O(RED_J1);
    else if (n == "turret") F_L1() turret();
    else if (n == "red_j2") F_L1() F_R2() red_housing(RED_J2);
    else if (n == "motor_j2") F_L1() F_R2() motor_R(M23_76, T23);
    else if (n == "flange_j2") F_L2() F_O2() red_flange_O(RED_J2);
    else if (n == "upper_arm") { if (AX7 == 0) F_L2() upper_arm(); }
    else if (n == "upper_rear") { if (AX7 == 1) F_L2() upper_rear(); }
    else if (n == "red_jr") { if (AX7 == 1) F_L2() F_RR() red_housing(RED_S); }
    else if (n == "motor_jr") { if (AX7 == 1) F_L2() F_RR() motor_R(M17_60, T17); }
    else if (n == "flange_jr") { if (AX7 == 1) F_LR() F_OR() red_flange_O(RED_S); }
    else if (n == "upper_front") { if (AX7 == 1) F_LR() upper_front(); }
    else if (n == "red_j3") F_U() F_R3() red_housing(RED_S);
    else if (n == "motor_j3") F_U() F_R3() motor_R(M17_60, T17);
    else if (n == "flange_j3") F_L3() F_O3() red_flange_O(RED_S);
    else if (n == "forearm_rear") F_L3() forearm_rear();
    else if (n == "red_j4") F_L3() F_R4() red_housing(RED_S);
    else if (n == "motor_j4") F_L3() F_R4() motor_R(M17_40, T17);
    else if (n == "flange_j4") F_L4() red_flange_O(RED_S);
    else if (n == "forearm_front") F_L4() forearm_front();
    else if (n == "flange_j5") F_L4() F_O5() red_flange_O(RED_S);
    else if (n == "red_j5") F_L4() F_R5() red_housing(RED_S);
    else if (n == "wrist") F_L5() wrist();
    else if (n == "motor_j5") F_L5() F_R5w() motor_R(M17_40, T17);
    else if (n == "red_j6") F_L5() F_R6() cylinder(d = RED_J6[0], h = RED_J6[1]);
    else if (n == "motor_j6") F_L5() F_R6() motor_R(M17_34, T17);
    else if (n == "cover_ua_lo") { if (AX7 == 0) F_L2() ua_cover(0); }
    else if (n == "cover_ua_hi") { if (AX7 == 0) F_L2() ua_cover(1); }
    else if (n == "cover_uf") { if (AX7 == 1) F_LR() uf_cover(); }
    else if (n == "cover_ff") F_L4() ff_cover();
    else if (n == "cover_wr") F_L5() wr_cover();
    else if (n == "cap_j5") F_L4() j5_cap();
    else if (n == "arch_0") arch_cover(0);
    else if (n == "arch_90") arch_cover(90);
    else if (n == "arch_180") arch_cover(180);
    else if (n == "arch_270") arch_cover(270);
    else if (n == "gripper") { if (QC == 1) { F_G() { gripper_stl("asm_g_body"); gripper_stl("asm_g_servo"); gripper_stl("asm_g_move"); } F_T() qc_plates(); }
                               else F_G() gripper_stl("asm_gripper"); }
}

module rods() {
    F_R1() wall_rods(RED_J1, M23_56, T23);
    F_L1() { out_rods(RED_J1, TD_T); F_R2() wall_rods(RED_J2, M23_76, T23); }
    F_L2() { F_O2() out_rods(RED_J2, PLATE); if (AX7 == 1) F_RR() wall_rods(RED_S, M17_60, T17); }
    F_U() F_R3() wall_rods(RED_S, M17_60, T17);
    if (AX7 == 1) F_LR() F_OR() out_rods(RED_S, PLATE);
    F_L3() { F_O3() out_rods(RED_S, PLATE); F_R4() wall_rods(RED_S, M17_40, T17); }
    F_L4() { out_rods(RED_S, PLATE); F_O5() out_rods(RED_S, PLATE); }
    F_L5() { F_R5w() wall_rods(RED_S, M17_40, T17); F_R6() j6_rods(); }
    for (k = [0:7]) rotate(22.5 + 45 * k) translate([DECK_BOLT_R, 0, DECK_Z - 10]) {
        cylinder(d = 5, h = 10 + T23 - cb_depth(5));
        translate([0, 0, 10 + T23 - cb_depth(5)]) cylinder(d = head_d(5), h = head_h(5));
    }
    for (s = [-1, 1]) F_CL(s) translate([CL_SCREW_X, 0, CL_LOW[0] - 5]) cylinder(d = 8, h = CL_LOW[1] - CL_LOW[0] + 10);
}

// 조립 장면은 감속기 외곽 대신 실물 STL 을 쓴다 (검사는 외곽 RED_* 로 — 실물이 외곽 안에 있는지는 cycloid_build.py 가 확인)
module red_stl(j, part, c) color(c) import(str("stl/cycloid_", j, "/asm_", part, ".stl"), convexity = 8);
module red_fixed(j) { red_stl(j, "fixed", "#5a6470"); red_stl(j, "inside", "#c9b27c"); }
module red_output(j, r) translate([0, 0, -stack(r)]) red_stl(j, "output", "#8a96a3");

COLORS = [["base_skirt", "#c8c8cc"], ["base_deck", "#c8c8cc"], ["turret", "#f07020"], ["upper_arm", "#c8c8cc"],
          ["upper_rear", "#c8c8cc"], ["upper_front", "#f07020"],
          ["forearm_rear", "#f07020"], ["forearm_front", "#c8c8cc"], ["wrist", "#f07020"], ["clamp_a", "SteelBlue"], ["clamp_b", "SteelBlue"]];
// STAGE: 1 = 1회차만 (볼트 없이 올려 본 모습), 2 = 1·2회차, 3 = 3회차까지 (덮개 없음), 4 = 덮개까지
//        아직 없는 부품은 GHOST 가 1 이면 옅은 파랑 반투명으로 자리만 보인다.
STAGE = 4;  GHOST = 1;
CASE = 0;   // 1 = 보관 상자용: 책상·클램프·클램프 나사 빼고 팔만
HAVE1 = ["base_skirt", "base_deck", "turret", "upper_arm", "forearm_front", "clamp_a", "screws", "red_j1_fixed", "red_j1_out",
         "red_j2_fixed", "red_j3_out", "red_j4_fixed", "red_j4_out", "red_j5_fixed", "red_j5_out", "g_frame"];
MISSING2 = ["motor_j3", "motor_j4", "motor_j5", "motor_j6", "g_servo"];
function in_list(n, L) = len([for (x = L) if (x == n) 1]) > 0;
function have(n) = STAGE >= 3 ? true : STAGE == 2 ? !in_list(n, MISSING2) : in_list(n, HAVE1);
SOLO = "";   // 설명서 그림용: 이 이름의 부품 하나만 (팔 좌표 그대로)
module paint(n, c) { if (SOLO != "") { if (n == SOLO) children(); } else if (have(n)) color(c) children(); else if (GHOST == 1) color("#7fa8d8", 0.16) children(); }
module imp(f) import(f, convexity = 8);
module red_paint(j, n) {   // 감속기 고정부·속 (색 없이 import 해서 paint 가 칠한다)
    paint(n, "#5a6470") imp(str("stl/", j, "/asm_fixed.stl"));
    paint(n, "#c9b27c") imp(str("stl/", j, "/asm_inside.stl"));
}
module scene() {
    for (c = COLORS) if (CASE == 0 || (c[0] != "clamp_a" && c[0] != "clamp_b")) paint(c[0], c[1]) body(c[0]);
    // 감속기 실물: cycloid_build.py 가 R 프레임 그대로 내보낸 STL (고정부·속은 하우징 쪽, 출력 플랜지는 다음 링크 쪽)
    F_R1() red_paint("cycloid_j1", "red_j1_fixed");             F_L1() translate([0, 0, -stack(RED_J1)]) paint("red_j1_out", "#8a96a3") imp("stl/cycloid_j1/asm_output.stl");
    F_L1() F_R2() red_paint("cycloid_j2", "red_j2_fixed");      F_L2() F_O2() translate([0, 0, -stack(RED_J2)]) paint("red_j2_out", "#8a96a3") imp("stl/cycloid_j2/asm_output.stl");
    if (AX7 == 1) { F_L2() F_RR() red_paint("cycloid_j3", "red_jr_fixed");
                    F_LR() F_OR() translate([0, 0, -stack(RED_S)]) paint("red_jr_out", "#8a96a3") imp("stl/cycloid_j3/asm_output.stl"); }
    F_U() F_R3() red_paint("cycloid_j3", "red_j3_fixed");      F_L3() F_O3() translate([0, 0, -stack(RED_S)]) paint("red_j3_out", "#8a96a3") imp("stl/cycloid_j3/asm_output.stl");
    F_L3() F_R4() red_paint("cycloid_j45", "red_j4_fixed");     F_L4() translate([0, 0, -stack(RED_S)]) paint("red_j4_out", "#8a96a3") imp("stl/cycloid_j45/asm_output.stl");
    F_L4() F_R5() red_paint("cycloid_j45", "red_j5_fixed");     F_L4() F_O5() translate([0, 0, -stack(RED_S)]) paint("red_j5_out", "#8a96a3") imp("stl/cycloid_j45/asm_output.stl");
    F_L5() F_R6() { paint("red_j6", "#5a6470") imp("stl/planetary_j6/asm_fixed.stl");
                    paint("red_j6", "#c9b27c") imp("stl/planetary_j6/asm_inside.stl");
                    paint("red_j6", "#8a96a3") imp("stl/planetary_j6/asm_output.stl"); }
    if (QC == 1) F_T() paint("qc", "#5a6470") qc_plates();
    F_G() { paint("g_frame", "#f07020") gripper_stl(QC == 1 ? "asm_g_body" : "asm_g_frame"); paint("g_servo", "#1d1d1f") gripper_stl("asm_g_servo");
            paint("g_move", "#c8c8cc") gripper_stl("asm_g_move"); }
    for (n = ["motor_j1", "motor_j2", "motor_jr", "motor_j3", "motor_j4", "motor_j5", "motor_j6"]) paint(n, "#2b2b2b") body(n);
    if (CASE == 0) for (s = [-1, 1]) F_CL(s) {
        paint("screws", "DimGray") translate([CL_SCREW_X, 0, SCREW_Z]) clamp_screw();
        paint("pads", "DimGray") translate([CL_SCREW_X, 0, -DESK_T - PAD_T]) clamp_pad();
    }
    if (STAGE >= 4 && SOLO == "") {
        color("#e4e4e8") for (n = ["cover_ua_lo", "cover_ua_hi", "cover_uf", "cover_ff", "cap_j5"]) body(n);
        color("#f07020") body("cover_wr");
        color("#e4e4e8") for (a = ARCH_CV_AT) arch_cover(a);
    }
    if (SOLO != "") { if (in_list(SOLO, ["cover_ua_lo", "cover_ua_hi", "cover_uf", "cover_ff", "cap_j5", "cover_wr", "desk"])) body(SOLO);
                      if (SOLO == "arch") for (a = ARCH_CV_AT) arch_cover(a); }
    if (CASE == 0 && SOLO == "") color("#a07850", 0.35) body("desk");
}

/* ================= 검사 =================
   clash : LINK 와 나머지 모든 물체의 교집합 (0 이어야 함, 면 접촉은 부피 0)
   bolts : 모든 링크와 볼트 몸통·머리의 교집합 (0 이어야 함 — 구멍·카운터보어가 제자리에 있는가)
   seat_* : 맞닿아야 하는 두 면을 0.2 mm 밀어 넣었을 때 겹침 (0 보다 커야 함 — 떠 있지 않은가) */
SEATS = ["seat_j1_housing", "seat_j1_motor", "seat_j1_flange", "seat_deck", "seat_j2_housing", "seat_j2_motor",
         "seat_j2_flange", "seat_j3_housing", "seat_j3_motor", "seat_j3_flange", "seat_j4_housing", "seat_j4_motor",
         "seat_j4_flange", "seat_j5_flange", "seat_j5_housing", "seat_j5_motor", "seat_j6_housing", "seat_j6_motor",
         "seat_clamp_pad", "seat_cover_ua_lo", "seat_cover_ua_hi", "seat_cover_ff", "seat_cover_wr", "seat_cap_j5", "seat_arch"];
module seat(n) {
    s = 0.2;
    if (n == "seat_j1_housing") intersection() { F_R1() translate([0, 0, -s]) red_housing(RED_J1); base_deck(); }
    else if (n == "seat_j1_motor") intersection() { F_R1() translate([0, 0, s]) motor_R(M23_56, T23); base_deck(); }
    else if (n == "seat_j1_flange") F_L1() intersection() { translate([0, 0, s]) red_flange_O(RED_J1); turret(); }
    else if (n == "seat_deck") intersection() { translate([0, 0, -s]) base_deck(); base_skirt(); }
    else if (n == "seat_j2_housing") intersection() { F_R2() translate([0, 0, -s]) red_housing(RED_J2); turret(); }
    else if (n == "seat_j2_motor") intersection() { F_R2() translate([0, 0, s]) motor_R(M23_76, T23); turret(); }
    else if (n == "seat_j2_flange") intersection() { F_O2() translate([0, 0, s]) red_flange_O(RED_J2); upper_arm(); }
    else if (n == "seat_j3_housing") intersection() { F_R3() translate([0, 0, -s]) red_housing(RED_S); upper_arm(); }
    else if (n == "seat_j3_motor") intersection() { F_R3() translate([0, 0, s]) motor_R(M17_60, T17); upper_arm(); }
    else if (n == "seat_j3_flange") intersection() { F_O3() translate([0, 0, s]) red_flange_O(RED_S); forearm_rear(); }
    else if (n == "seat_j4_housing") intersection() { F_R4() translate([0, 0, -s]) red_housing(RED_S); forearm_rear(); }
    else if (n == "seat_j4_motor") intersection() { F_R4() translate([0, 0, s]) motor_R(M17_40, T17); forearm_rear(); }
    else if (n == "seat_j4_flange") intersection() { translate([0, 0, s]) red_flange_O(RED_S); forearm_front(); }
    else if (n == "seat_j5_flange") intersection() { F_O5() translate([0, 0, s]) red_flange_O(RED_S); forearm_front(); }
    else if (n == "seat_j5_housing") intersection() { F_R5w() translate([0, 0, -s]) red_housing(RED_S); wrist(); }
    else if (n == "seat_j5_motor") intersection() { F_R5w() translate([0, 0, s]) motor_R(M17_40, T17); wrist(); }
    else if (n == "seat_j6_housing") intersection() { F_R6() translate([0, 0, -s]) cylinder(d = RED_J6[0], h = RED_J6[1]); wrist(); }
    else if (n == "seat_j6_motor") intersection() { F_R6() translate([0, 0, s]) motor_R(M17_34, T17); wrist(); }
    else if (n == "seat_clamp_pad") intersection() { F_CL(1) translate([0, 0, -s]) clamp(); base_skirt(); }
    else if (n == "seat_cover_ua_lo") intersection() { translate([0, s, 0]) ua_cover(0); upper_arm(); }
    else if (n == "seat_cover_ua_hi") intersection() { translate([0, s, 0]) ua_cover(1); upper_arm(); }
    else if (n == "seat_cover_ff") intersection() { translate([0, -s, 0]) ff_cover(); forearm_front(); }
    else if (n == "seat_cover_wr") intersection() { translate([0, -s, 0]) wr_cover(); wrist(); }
    else if (n == "seat_cap_j5") intersection() { translate([0, s, 0]) j5_cap(); forearm_front(); }
    else if (n == "seat_arch") intersection() { translate([-s, 0, 0]) arch_cover(0); base_skirt(); }
    // 7축 (AX7 = 1 로 불러야 함)
    else if (n == "seat7_j2_flange") intersection() { F_O2() translate([0, 0, s]) red_flange_O(RED_J2); upper_rear(); }
    else if (n == "seat7_jr_housing") intersection() { F_RR() translate([0, 0, -s]) red_housing(RED_S); upper_rear(); }
    else if (n == "seat7_jr_motor") intersection() { F_RR() translate([0, 0, s]) motor_R(M17_60, T17); upper_rear(); }
    else if (n == "seat7_jr_flange") intersection() { F_OR() translate([0, 0, s]) red_flange_O(RED_S); upper_front(); }
    else if (n == "seat7_j3_housing") intersection() { F_R3() translate([0, 0, -s]) red_housing(RED_S); upper_front(); }
    else if (n == "seat7_j3_motor") intersection() { F_R3() translate([0, 0, s]) motor_R(M17_60, T17); upper_front(); }
    else if (n == "seat7_cover_uf") intersection() { translate([0, s, 0]) uf_cover(); upper_front(); }
}

module bolt_schedule() {
    function out_len(r, Tp) = Tp - cb_depth(5) + r[3] - 1;   // 끝이 플랜지 아랫면보다 1 mm 위 (너트는 플랜지 안)
    function mot_len(m, T) = T - cb_depth(m[4]) + engage(m[4]);
    rows = [
        ["J1 감속기 고정", 5, RED_J1[1] + T23, RED_J1[5]], ["J1 모터", 5, mot_len(M23_56, T23), 4],
        ["J1 출력-터렛", 5, out_len(RED_J1, TD_T), RED_J1[8]], ["베이스 상판-스커트", 5, T23 - cb_depth(5) + 10, 8],
        ["J2 감속기 고정", 5, RED_J2[1] + T23, RED_J2[5]], ["J2 모터", 5, mot_len(M23_76, T23), 4],
        ["J2 출력-상완", 5, out_len(RED_J2, PLATE), RED_J2[8]],
        ["J3 감속기 고정", 5, RED_S[1] + T17, RED_S[5]], ["J3 모터", 3, mot_len(M17_60, T17), 4],
        ["J3 출력-전완 뒤", 5, out_len(RED_S, PLATE), RED_S[8]],
        ["J4 감속기 고정", 5, RED_S[1] + T17, RED_S[5]], ["J4 모터", 3, mot_len(M17_40, T17), 4],
        ["J4 출력-전완 앞", 5, out_len(RED_S, PLATE), RED_S[8]], ["J5 출력-전완 앞", 5, out_len(RED_S, PLATE), RED_S[8]],
        ["J5 감속기 고정", 5, RED_S[1] + T17, RED_S[5]], ["J5 모터", 3, mot_len(M17_40, T17), 4],
        ["J6 하우징", 5, T17 - cb_depth(5) + 8, RED_J6[2]], ["J6 모터", 3, mot_len(M17_34, T17), 4],
    ];
    for (r = rows) echo(str("BOLT|", r[0], "|", r[1], "|", r[2], "|", r[3]));
    // 7축에서 더 드는 볼트 (J2 출력 6개는 상완 뒤에 그대로 씀, 팔꿈치는 기존 J3 줄 그대로)
    rows7 = [["7축 J3 비틀기 감속기 고정", 5, RED_S[1] + T17, RED_S[5]], ["7축 J3 비틀기 모터", 3, mot_len(M17_60, T17), 4],
             ["7축 J3 비틀기 출력-상완 앞", 5, out_len(RED_S, PLATE), RED_S[8]]];
    if (AX7 == 1) for (r = rows7) echo(str("BOLT7|", r[0], "|", r[1], "|", r[2], "|", r[3]));
}
/* 묶음 간섭 검사 (clash_groups): 관절로 나뉜 묶음끼리 겹치는 부피의 합 — 한 번 실행으로 자세 하나를 검사한다.
   같은 묶음 안은 서로 붙은 한 덩어리라 검사하지 않는다 (그건 clash·seat 검사가 본다). 6축·7축 공통. */
GROUPS = [["desk", "base_skirt", "base_deck", "clamp_a", "clamp_b", "clamp_screws", "red_j1", "motor_j1", "arch_0", "arch_90", "arch_180", "arch_270"],
          ["flange_j1", "turret", "red_j2", "motor_j2"],
          ["flange_j2", "upper_arm", "cover_ua_lo", "cover_ua_hi", "upper_rear", "red_jr", "motor_jr"],
          ["flange_jr", "upper_front", "cover_uf", "red_j3", "motor_j3"],
          ["flange_j3", "forearm_rear", "red_j4", "motor_j4"],
          ["flange_j4", "forearm_front", "cover_ff", "cap_j5", "flange_j5"],
          ["red_j5", "wrist", "cover_wr", "motor_j5", "red_j6", "motor_j6", "gripper"]];   // J5 하우징은 손목 쪽
module grp(i) for (n = GROUPS[i]) body(n);
GI = -1;  GJ = -1;   // 둘 다 정하면 그 두 묶음만
module clash_groups() for (i = [0:len(GROUPS) - 2], j = [i + 1:len(GROUPS) - 1]) if (GI < 0 || (i == GI && j == GJ)) intersection() { grp(i); grp(j); }

// 출력 방향 그대로 늘어놓은 부품 (렌더용)
LAYOUT = [["upper_arm", [0, 0], -90], ["forearm_front", [450, 60], 0], ["turret", [620, 0], 0],
          ["base_skirt", [860, 0], 0], ["base_deck", [860, -260], 0], ["forearm_rear", [620, -200], 0],
          ["clamp", [100, -230], 0], ["wrist", [450, -250], 0], ["clamp_screw", [300, -200], 0], ["clamp_nut", [340, -200], 0], ["clamp_pad", [380, -200], 0]];
module parts_layout() for (p = LAYOUT) translate(p[1]) rotate(p[2]) color(p[0] == "turret" || p[0] == "forearm_rear" || p[0] == "wrist" ? "#f07020" :
    p[0] == "clamp" ? "SteelBlue" : p[0][0] == "c" ? "DimGray" : "#c8c8cc") print_part(p[0]);

// 손목 묶음만 (L5 프레임): 손목 + J5 감속기·모터 + J6 유성기어·모터
module wrist_scene() {
    color("#f07020") wrist();
    F_R5w() { red_fixed("j45"); color("#2b2b2b") motor_R(M17_40, T17); }
    F_R6() { color("#5a6470") import("stl/planetary_j6/asm_fixed.stl", convexity = 8);
             color("#c9b27c") import("stl/planetary_j6/asm_inside.stl", convexity = 8);
             color("#8a96a3") import("stl/planetary_j6/asm_output.stl", convexity = 8);
             color("#2b2b2b") motor_R(M17_34, T17);
             translate([0, 0, RED_J6[1]]) { color("#f07020") gripper_stl("asm_g_frame"); color("#1d1d1f") gripper_stl("asm_g_servo");
                                            color("#c8c8cc") gripper_stl("asm_g_move"); } }
}

if (PART == "assembly") scene();
else if (PART == "wrist_scene") wrist_scene();
else if (PART == "parts") parts_layout();
else if (PART == "clash") intersection() { body(LINK); union() { for (n = concat(LINKS, OTHERS)) if (n != LINK) body(n); } }
else if (PART == "clash_groups") clash_groups();
else if (PART == "bolts") intersection() { union() { for (n = LINKS) body(n); } rods(); }
else if (len(PART) > 5 && PART[0] == "s" && PART[1] == "e" && PART[2] == "a" && PART[3] == "t") seat(PART);
else if (PART == "bolt_schedule") { bolt_schedule(); cube(1); }
else print_part(PART);
