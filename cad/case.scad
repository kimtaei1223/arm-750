// 보관·휴대 상자 — 접은 팔(J1..J5 = [0, -10, 140, 0, 90])이 통째로 들어간다. 전부 PLA, 노즐 0.4.
//
// 구조: 아래 통(TUB, 바닥~z 280) + 위 뚜껑(HOOD, z 280~617). 둘 다 가운데 십자 이음매(x = XS, y = YS)로
//       모서리 조각 4개씩 = 8조각. 조각 하나가 Prusa XL 판 하나 (바닥 약 185 x 180, 높이 288 / 338).
//   - 이음매: 조각마다 안쪽으로 5 mm 두께 지느러미, 맞댄 두 장을 출력 M5 볼트(fasteners.scad)로 조인다.
//   - 벽·바닥·지붕: 겉 피부 1.6 / 2.4 mm + 안쪽 갈비(벽은 45° 마름모, 바닥·지붕은 격자) — 받침 없이 출력.
//   - 통 윗단: 안쪽 턱(45°) + 혀(높이 8) — 뚜껑 피부가 혀 바깥에 씌워져 맞춰진다.
//   - 통-뚜껑 잠금: 네 벽 바깥 귀 8쌍 (한 면에 2개) + 출력 M8 손잡이 나사 (위에서 손으로 돌림, 통 귀에 M8 너트).
//   - 팔 고정: 바닥 격자 위에 베이스 플랜지(r 116)가 앉고, 둘레 위치 링 + 누름쇠 3개(M8 손잡이 나사).
//   - 뚜껑 위 손잡이: 접은 팔 무게중심(J1 축 근처) 위, 출력 M5 볼트 4개.
// 좌표: 팔 좌표 그대로 (J1 축 = x 0, y 0), z = 0 은 상자 바깥 바닥. 팔 베이스 바닥은 z = Z_ARM.
//
// 사용: openscad -D 'PART="piece"' -D 'LVL=0' -D 'QX=-1' -D 'QY=1' -o p.stl case.scad   (출력 방향으로)
//   PART = piece | knob | m8nut | dog | handle | scene | stow_arm | check_arm | check_seam | check_knob
use <fasteners.scad>

PART = "scene";
LVL = 0;  QX = -1;  QY = -1;  KLEN = 30;
STOW_Q = [0, -10, 140, 0, 90];
$fn = 48;
EPS = 0.01;
BIG = 2000;

/* ---------- 치수 ---------- */
ARM_BB = [[-116, -211, 0], [226, 123, 586]];      // 접은 팔 외곽 (arm.scad CASE=1, STOW_Q)
CLR = 12;  TOP_CLR = 15;
T = 1.2;  TF = 1.6;                               // 벽 피부 / 바닥·지붕 피부 (노즐 0.4 의 3줄 / 8층)
RIB_W = 2;  RIB_D = 5;  RIB_P = 100;              // 벽 마름모 갈비: 폭, 깊이, 간격
FRIB_H = 12;  RRIB_H = 10;  GRID_P = 70;          // 바닥 격자 높이(팔이 이 위에 앉음), 지붕 격자 높이, 간격
Z_ARM = TF + FRIB_H;                              // 14.4
IX0 = ARM_BB[0][0] - CLR;  IX1 = ARM_BB[1][0] + CLR;   // 안쪽 피부 면
IY0 = ARM_BB[0][1] - CLR;  IY1 = ARM_BB[1][1] + CLR;
Z_IN = Z_ARM + ARM_BB[1][2] + TOP_CLR;             // 지붕 안쪽 면 614.4
Z_TOP = Z_IN + TF;                                 // 바깥 높이 616.8
Z_SPLIT = 280;                                     // 통 / 뚜껑
XS = (IX0 + IX1) / 2;  YS = (IY0 + IY1) / 2;       // 이음매 (55, -44)
OX0 = IX0 - T;  OX1 = IX1 + T;  OY0 = IY0 - T;  OY1 = IY1 + T;
// 이음매 지느러미
FIN_T = 5;  FIN_D = 9.5;  FIN_L = 26;               // 볼트 자리: 두께 (조각마다), 안쪽으로 깊이, 이음매 따라 길이
FIN_T2 = 2.5;  FIN_D2 = 7;                         // 볼트 사이 이어진 얇은 날개
M5_HOLE = 5.6;  M5_HEAD = 8.5;  NUT5_AF = 8;
BOLT_IN = 5.5;                                     // 볼트 중심: 벽 안쪽 면에서
FLOOR_BZ = TF + 6;  ROOF_BZ = Z_IN - 5.2;          // 바닥·지붕 지느러미 볼트 높이
// 통 윗단
LEDGE_W = 2.3;  LEDGE_H = 10;  TONGUE_T = 2;  TONGUE_H = 8;  TONGUE_GAP = 0.3;
HOOD_FEAT_Z = Z_SPLIT + TONGUE_H + 1;              // 뚜껑 안쪽 갈비·지느러미 시작 (혀를 피함)
// M8 손잡이 나사 (arm.scad 클램프와 같은 나사산)
M8_PITCH = 1.25;  M8_E = 0.35;  M8_HOLE = 8.6;  NUT8_AF = 13;  NUT8_H = 6.5;  NUT_CLR = 0.4;
// 잠금 귀 위치·크기
LUG_X = [XS - 110, XS + 110];  LUG_Y = [YS - 110, YS + 110];   // 앞뒤 벽 x 위치, 양옆 벽 y 위치 (한 면에 2개씩, 모두 8개)
LUG_OUT = 26;  LUG_W = 36;  LUG_HT = 14;  LUG_HH = 12;  CHEEK = 5;  KNOB_D = 22;  LUG_HOLE = 13;
// 팔 고정
FL_R = 116;  FL_H = 6;  SK_R = 100;
RING_R = [FL_R + 1.5, FL_R + 3.5];  RING_H = 4;    // 위치 링 (플랜지 둘레, 바닥 격자 위 4 mm)
DOG_A = [20, -100, 125];  DOG_R = 136;  BOSS_D = 26;  DOG = [46, 18, 6];  DOG_IN = 32;   // 누름쇠
BOSS_TOP = Z_ARM + FL_H;
// 손잡이
H_FEET = [-40, 130];  H_Y = -20;  // 상자+팔 무게중심 약 (33, -32) 위, 지붕 이음매 볼트를 피함
H_FOOT = [36, 30, 10];  H_CLEAR = 38;  H_BAR = 16;  PAD_T = RRIB_H;   // 받침 = 지붕 갈비 높이, 손잡이 볼트 M5x24

/* ---------- 볼트 위치 ---------- */
// [점, 축 방향] — 축은 이음매에 수직 (x 이음매면 0, y 이음매면 1)
// 2026-11-30 보강: 벽 이음매 3 -> 5개 (약 6 cm 간격), 바닥·지붕 반쪽 이음매 2 -> 3개, 손잡이 4 -> 6개
TUB_WZ = [30, 88, 146, 204, 262];  HOOD_WZ = [312, 382, 452, 522, 592];
function wall_bolts(zs) = concat(
    [for (z = zs, y = [IY0 + BOLT_IN, IY1 - BOLT_IN]) [[XS, y, z], 0]],
    [for (z = zs, x = [IX0 + BOLT_IN, IX1 - BOLT_IN]) [[x, YS, z], 1]]);
function lerp(a, b, t) = a + (b - a) * t;
// 바닥: 반쪽마다 0.2 / 0.5 / 0.8 지점. 지붕 y 이음매(x 위치)는 손잡이 받침(x -62~-18, 108~152)을 피해서
FLOOR_XB = [for (t = [0.2, 0.5, 0.8]) lerp(IX0, XS, t), for (t = [0.2, 0.5, 0.8]) lerp(XS, IX1, t)];
ROOF_XB = [-100, -5, 30, 88, 180, 220];
PLANE_YB = [for (t = [0.2, 0.5, 0.8]) lerp(IY0, YS, t), for (t = [0.2, 0.5, 0.8]) lerp(YS, IY1, t)];
function plane_bolts(z, xs) = concat([for (y = PLANE_YB) [[XS, y, z], 0]], [for (x = xs) [[x, YS, z], 1]]);
function bolts(l) = l == 0 ? concat(wall_bolts(TUB_WZ), plane_bolts(FLOOR_BZ, FLOOR_XB)) : concat(wall_bolts(HOOD_WZ), plane_bolts(ROOF_BZ, ROOF_XB));
function hbolts() = [for (x = H_FEET, d = [-12, 0, 12]) [x + d, H_Y]];
function dog_xy(a, r = DOG_R) = r * [cos(a), sin(a)];
H_BOLT = 24;  LATCH_LEN = 26;  DOG_LEN = 22;   // 손잡이 볼트, 잠금·누름쇠 손잡이 나사 길이

/* ---------- 도구 ---------- */
module box(a, b) translate(a) cube(b - a);
module thread_rod(d, pitch, len, e) linear_extrude(height = len, twist = -360 * len / pitch, slices = ceil(len / pitch * 16), convexity = 6, $fn = 0)
    translate([e, 0]) circle(d = d - 2 * e, $fn = 32);
// 축 방향 ax (0 = x, 1 = y) 으로 세움
module along(ax) if (ax == 0) rotate([0, 90, 0]) children(); else rotate([-90, 0, 0]) children();
module hex(af, h) rotate(90) cylinder(d = af / cos(30), h = h, $fn = 6);
// 가로 구멍(출력 중 축이 수평): 물방울 — 뾰족한 쪽이 출력 위쪽 (up = 1: 상자 +z, -1: 상자 -z = 뒤집어 출력하는 뚜껑)
module tear_hole(d, L, ax, up) along(ax) translate([0, 0, -L / 2]) linear_extrude(L)
    hull() { circle(d = d); translate(ax == 0 ? [-up * d / 2 * sqrt(2), 0] : [0, -up * d / 2 * sqrt(2)]) square(0.02, center = true); }

/* ---------- 몸체 (전체, 나누기 전) ---------- */
module shell(l) {   // 겉 피부
    z0 = l == 0 ? 0 : Z_SPLIT;  z1 = l == 0 ? Z_SPLIT : Z_TOP;
    difference() {
        box([OX0, OY0, z0], [OX1, OY1, z1]);
        box([IX0, IY0, l == 0 ? TF : z0 - 1], [IX1, IY1, l == 0 ? z1 + 1 : Z_IN]);
    }
}
// 벽 마름모 갈비 (2D: u = 벽 따라, v = z)
module diamond2d(w, z0, z1) intersection() {
    translate([0, z0]) square([w, z1 - z0]);
    for (s = [-1, 1], k = [-12:12]) translate([w / 2 + k * RIB_P, (z0 + z1) / 2]) rotate(45 * s) square([RIB_W, 3000], center = true);
}
module wall_ribs(z0, z1) {
    for (s = [0, 1]) translate([IX0, s == 0 ? IY0 : IY1 - RIB_D, 0]) rotate([90, 0, 0]) translate([0, 0, -RIB_D])
        linear_extrude(RIB_D) diamond2d(IX1 - IX0, z0, z1);
    for (s = [0, 1]) translate([s == 0 ? IX0 : IX1 - RIB_D, IY0, 0]) rotate([90, 0, 90])
        linear_extrude(RIB_D) diamond2d(IY1 - IY0, z0, z1);
}
module grid_ribs(z0, h) intersection() {
    box([IX0, IY0, z0], [IX1, IY1, z0 + h]);
    union() {
        for (k = [-10:10]) translate([XS + k * GRID_P - RIB_W / 2, IY0, z0]) cube([RIB_W, IY1 - IY0, h]);
        for (k = [-10:10]) translate([IX0, YS + k * GRID_P - RIB_W / 2, z0]) cube([IX1 - IX0, RIB_W, h]);
        difference() { box([IX0, IY0, z0], [IX1, IY1, z0 + h]); box([IX0 + RIB_W, IY0 + RIB_W, z0 - 1], [IX1 - RIB_W, IY1 - RIB_W, z0 + h + 1]); }
    }
}
// 이음매 지느러미: 이음매 양쪽 t, 벽 안쪽 띠(dp) + 바닥/지붕 띠 안
module fins_full(l, t, dp) {
    za = l == 0 ? TF - 0.5 : HOOD_FEAT_Z;  zb = l == 0 ? Z_SPLIT : Z_IN + 0.5;
    band = l == 0 ? [TF, Z_ARM] : [Z_IN - RRIB_H, Z_IN];
    intersection() {
        union() { box([XS - t, IY0 - 1, za], [XS + t, IY1 + 1, zb]); box([IX0 - 1, YS - t, za], [IX1 + 1, YS + t, zb]); }
        difference() {
            box([IX0 - 0.5, IY0 - 0.5, za], [IX1 + 0.5, IY1 + 0.5, zb]);
            if (l == 0) box([IX0 + dp, IY0 + dp, band[1]], [IX1 - dp, IY1 - dp, BIG]);
            else box([IX0 + dp, IY0 + dp, -1], [IX1 - dp, IY1 - dp, band[0]]);
        }
    }
}
// 얇은 날개(맞춤·먼지) + 볼트마다 두꺼운 자리 (이음매 따라 FIN_L)
module fins(l) {
    fins_full(l, FIN_T2, FIN_D2);
    intersection() {
        fins_full(l, FIN_T, FIN_D);
        union() for (b = bolts(l)) translate(b[0]) cube(b[1] == 0 ? [3 * FIN_T, FIN_L, FIN_L] : [FIN_L, 3 * FIN_T, FIN_L], center = true);
    }
}
// 통 윗단: 안쪽 턱(아래 45°) + 혀
module ledge() {
    w = LEDGE_W;
    difference() {
        union() {
            box([IX0 - 0.5, IY0 - 0.5, Z_SPLIT - LEDGE_H], [IX1 + 0.5, IY1 + 0.5, Z_SPLIT]);
            translate([0, 0, Z_SPLIT - 0.01]) box([IX0 + TONGUE_GAP, IY0 + TONGUE_GAP, 0], [IX1 - TONGUE_GAP, IY1 - TONGUE_GAP, TONGUE_H]);
        }
        hull() {   // 안쪽을 깎아 턱만 남김: 위 w, 아래로 45° 줄어 0
            box([IX0 + w, IY0 + w, Z_SPLIT - 0.01], [IX1 - w, IY1 - w, Z_SPLIT + 0.02]);
            box([IX0 + 0.01, IY0 + 0.01, Z_SPLIT - LEDGE_H - 0.1], [IX1 - 0.01, IY1 - 0.01, Z_SPLIT - w]);
        }
        box([IX0 + TONGUE_GAP + TONGUE_T, IY0 + TONGUE_GAP + TONGUE_T, Z_SPLIT - 1], [IX1 - TONGUE_GAP - TONGUE_T, IY1 - TONGUE_GAP - TONGUE_T, Z_SPLIT + TONGUE_H + 1]);
    }
}
// 잠금 귀 (네 벽 바깥, 한 면에 2개 = 8개): 판 + 양옆 45° 볼(cheek). 가운데는 손잡이 나사 머리 자리, 판 밑은 볼 사이 다리(24 mm).
// 통 귀: 판이 z 266~280, 볼은 아래로 / 뚜껑 귀: 판이 z 280~292, 볼은 위로 (뚜껑은 뒤집어 출력하므로 받침 없음)
// [벽 바깥 면 위 점, 바깥 방향]
function lugs() = concat([for (x = LUG_X, s = [-1, 1]) [[x, s < 0 ? OY0 : OY1], [0, s]]],
                         [for (y = LUG_Y, s = [-1, 1]) [[s < 0 ? OX0 : OX1, y], [s, 0]]]);
module at_lug(L) translate([L[0][0], L[0][1], Z_SPLIT]) rotate(atan2(L[1][1], L[1][0]) - 90) children();   // 로컬 +y = 바깥
module lug_body(l) for (L = lugs()) at_lug(L) {
    z0 = l == 0 ? -LUG_HT : 0;  z1 = l == 0 ? 0 : LUG_HH;
    translate([-LUG_W / 2, -0.5, z0]) cube([LUG_W, LUG_OUT + 0.5, z1 - z0]);
    for (c = [-1, 1]) translate([c * (LUG_W / 2 - CHEEK / 2) - CHEEK / 2, 0, 0]) hull() {
        translate([0, -0.5, z0]) cube([CHEEK, LUG_OUT + 0.5, z1 - z0]);
        translate([0, -0.5, l == 0 ? z0 - LUG_OUT : z1]) cube([CHEEK, 0.5 + 0.01, LUG_OUT]);
    }
}
function lug_c(L) = L[0] + L[1] * LUG_HOLE;
module lug_cut(l) for (L = lugs()) at_lug(L) translate([0, LUG_HOLE, 0]) {
    translate([0, 0, -40]) cylinder(d = M8_HOLE, h = 80);
    if (l == 0) {   // 너트: 바깥쪽 옆에서 밀어 넣음 (위 덮개 3 mm 남김)
        nz = -3 - NUT8_H - NUT_CLR;
        hull() for (d = [0, 20]) translate([0, d, nz]) hex(NUT8_AF + NUT_CLR, NUT8_H + NUT_CLR);
    }
}
// 팔 고정: 위치 링 + 누름쇠 기둥
module arm_seat() {
    translate([0, 0, Z_ARM - 0.5]) difference() { cylinder(r = RING_R[1], h = RING_H + 0.5, $fn = 180); translate([0, 0, -1]) cylinder(r = RING_R[0], h = RING_H + 3, $fn = 180); }
    for (a = DOG_A) translate([each dog_xy(a), TF - 0.5]) cylinder(d = BOSS_D, h = BOSS_TOP - TF + 0.5, $fn = 64);
}
module arm_seat_cut() for (a = DOG_A) translate([each dog_xy(a), 0]) {
    translate([0, 0, TF + 1]) cylinder(d = M8_HOLE, h = 50);
    nz = TF + 4;   // 너트: 바깥(벽 쪽)으로 열린 홈
    rotate(a) hull() for (d = [0, 14]) translate([d, 0, nz]) cylinder(d = (NUT8_AF + NUT_CLR) / cos(30), h = NUT8_H + NUT_CLR, $fn = 6);
}
// 지붕 손잡이 받침 (안쪽)
module roof_pads() for (x = H_FEET) translate([x - 22, H_Y - 20, Z_IN - PAD_T]) cube([44, 40, PAD_T + 0.5]);
module roof_pad_cut() for (p = hbolts()) translate([p[0], p[1], 0]) {
    translate([0, 0, Z_IN - PAD_T - 1]) cylinder(d = M5_HOLE, h = 20);
    translate([0, 0, Z_IN - PAD_T - 1]) hex(NUT5_AF + 0.3, 4 + 1);
}
// 꼭대기 멈춤: 팔 가장 높은 곳 위 3 mm 까지 내려오는 받침 (TOP_PT 는 case_build.py 가 STL 로 잰 값)
TOP_PT = [-53, -86];
module top_stop() translate([TOP_PT[0] - 20, TOP_PT[1] - 20, Z_ARM + ARM_BB[1][2] + 3]) cube([40, 40, Z_IN - (Z_ARM + ARM_BB[1][2] + 3) + 0.5]);

// 볼트 구멍·머리/너트 자리 (지느러미 바깥은 갈비를 비움)
module seam_cut(l) for (b = bolts(l)) translate(b[0]) {
    up = l == 0 ? 1 : -1;
    tear_hole(M5_HOLE, 4 * FIN_T, b[1], up);
    // 너트 홈 (+ 쪽 지느러미 바깥 면에서 2 mm)
    along(b[1]) { translate([0, 0, FIN_T - 2]) hex(NUT5_AF + 0.3, 2 + 30);
                  translate([0, 0, -FIN_T - 30]) cylinder(d = M5_HEAD + 1.5, h = 30); }
}

module body(l) difference() {
    union() {
        shell(l);
        if (l == 0) {
            difference() { wall_ribs(TF, Z_SPLIT - LEDGE_H); seam_clear(); }
            difference() { grid_ribs(TF - 0.5, FRIB_H + 0.5); seam_clear(); }
            fins(0);  ledge();  lug_body(0);  arm_seat();
        } else {
            difference() { wall_ribs(HOOD_FEAT_Z, Z_IN); seam_clear(); }
            difference() { grid_ribs(Z_IN - RRIB_H, RRIB_H + 0.5); seam_clear(); }
            fins(1);  lug_body(1);  roof_pads();  top_stop();
        }
    }
    seam_cut(l);  lug_cut(l);
    if (l == 0) arm_seat_cut(); else roof_pad_cut();
}
// 이음매 옆 띠: 갈비를 빼서 볼트 머리·너트·렌치 자리
module seam_clear() { box([XS - FIN_T - 14, -BIG, -BIG], [XS + FIN_T + 14, BIG, BIG]); box([-BIG, YS - FIN_T - 14, -BIG], [BIG, YS + FIN_T + 14, BIG]); }

module quadrant(qx, qy) box([qx < 0 ? -BIG : XS, qy < 0 ? -BIG : YS, -BIG], [qx < 0 ? XS : BIG, qy < 0 ? YS : BIG, BIG]);
module piece_raw(l, qx, qy) intersection() { body(l); quadrant(qx, qy); }
// 출력 방향: 통은 그대로, 뚜껑은 뒤집어 지붕이 바닥
module piece_print(l, qx, qy) if (l == 0) piece_raw(0, qx, qy); else translate([0, 0, Z_TOP]) mirror([0, 0, 1]) piece_raw(1, qx, qy);

/* ---------- 작은 부품 ---------- */
// M8 손잡이 나사: 손잡이 아랫면 z=0, 나사산 KLEN
module knob(len = KLEN) {
    difference() {
        cylinder(d = KNOB_D, h = 10, $fn = 64);
        for (k = [0:7]) rotate(45 * k) translate([KNOB_D / 2 + 1, 0, -1]) cylinder(d = 5, h = 12, $fn = 16);
    }
    intersection() {
        translate([0, 0, 10 - EPS]) thread_rod(8, M8_PITCH, len, M8_E);
        translate([0, 0, 10]) cylinder(d1 = 8 + 2 * len, d2 = 6.5, h = len);   // 끝 모따기
    }
}
module m8nut() difference() {
    hex(NUT8_AF, NUT8_H);
    translate([0, 0, -1]) thread_rod(8 + 0.4, M8_PITCH, NUT8_H + 2, M8_E);
}
// 누름쇠: 구멍 중심 원점, -x 쪽(팔 쪽)으로 DOG_IN, 바닥 z=0
module dog() difference() {
    translate([-DOG_IN, -DOG[1] / 2, 0]) cube([DOG[0], DOG[1], DOG[2]]);
    translate([0, 0, -1]) cylinder(d = M8_HOLE, h = DOG[2] + 2);
}
// 손잡이 (출력: 옆으로 눕혀 프로파일이 바닥) — 로컬: 지붕 위 z=0, x 는 상자 x
module handle2d() {
    L = H_FEET[1] - H_FEET[0] + H_FOOT[0];
    difference() {
        hull() { translate([H_FEET[0] - H_FOOT[0] / 2, 0]) square([L, H_FOOT[2]]);
                 translate([H_FEET[0] + 5, H_CLEAR + H_BAR - 1]) square([L - H_FOOT[0] - 10 + 0.01, 1]); }
        translate([H_FEET[0] + H_FOOT[0] / 2, H_FOOT[2]]) offset(r = 8) offset(delta = -8)
            square([H_FEET[1] - H_FEET[0] - H_FOOT[0], H_CLEAR - H_FOOT[2]]);
    }
}
module handle() difference() {
    translate([0, H_Y + H_FOOT[1] / 2, 0]) rotate([90, 0, 0]) linear_extrude(H_FOOT[1]) handle2d();
    for (p = hbolts()) translate([p[0], p[1], -1]) { cylinder(d = M5_HOLE, h = 60); translate([0, 0, H_FOOT[2] + 1]) cylinder(d = M5_HEAD + 1, h = 60); }
}

/* ---------- 장면 ---------- */
module stow_arm() color("#f07020") translate([0, 0, Z_ARM]) import("stl/case/arm_stow.stl", convexity = 8);
module scene(open = 0) {
    color("#d9dce1") body(0);
    color("#c4cfdb") translate([0, 0, open]) body(1);
    color("#2b2b2b") translate([0, 0, Z_TOP + open]) handle();
    color("#f07020") for (a = DOG_A) translate([each dog_xy(a), BOSS_TOP]) rotate(a) dog();
    color("#2b2b2b") for (a = DOG_A) translate([each dog_xy(a), BOSS_TOP + DOG[2] + 10]) mirror([0, 0, 1]) knob(DOG_LEN);
    color("#2b2b2b") for (L = lugs()) translate([each lug_c(L), Z_SPLIT + LUG_HH + 10 + open]) mirror([0, 0, 1]) knob(LATCH_LEN);
}
module exploded(g = 70) {
    for (l = [0, 1], qx = [-1, 1], qy = [-1, 1])
        color(l == 0 ? "#d9dce1" : "#c4cfdb") translate([qx * g, qy * g, l * 2.2 * g]) piece_raw(l, qx, qy);
    color("#2b2b2b") translate([0, 0, Z_TOP + 2.2 * 70 + 60]) handle();
}
if (PART == "piece") piece_print(LVL, QX, QY);
else if (PART == "piece_raw") piece_raw(LVL, QX, QY);
else if (PART == "body") body(LVL);
else if (PART == "knob") knob();
else if (PART == "m8nut") m8nut();
else if (PART == "dog") dog();
else if (PART == "m5bolt") translate([0, 0, 5]) bolt(5, KLEN);   // 출력 M5 볼트 (fasteners.scad), 머리가 바닥
else if (PART == "m5nut") nut(5);
else if (PART == "m3nut") nut(3);
else if (PART == "handle") translate([0, 0, H_FOOT[1] / 2]) rotate([90, 0, 0]) translate([0, -H_Y, 0]) handle();
else if (PART == "scene") { scene(); stow_arm(); }
else if (PART == "scene_open") { scene(300); stow_arm(); }
else if (PART == "exploded") exploded();
else if (PART == "tub_arm") { color("#d9dce1") body(0); stow_arm(); color("#f07020") for (a = DOG_A) translate([each dog_xy(a), BOSS_TOP]) rotate(a) dog(); color("#2b2b2b") for (a = DOG_A) translate([each dog_xy(a), BOSS_TOP + DOG[2] + 10]) mirror([0, 0, 1]) knob(DOG_LEN); }
// 검사
else if (PART == "check_arm") intersection() { union() { body(0); body(1); for (a = DOG_A) translate([each dog_xy(a), BOSS_TOP]) rotate(a) dog(); } stow_arm(); }
else if (PART == "check_lid") intersection() { body(0); body(1); }

// 팔 고정부 확대 (그림용): 통 바닥 + 베이스 아래쪽 + 누름쇠. LOCK = 1 잠금 (플랜지 위), 0 풀림 (90° 돌려 비킴)
LOCK = 1;
module seat_view(lock = LOCK) {
    color("#d9dce1") intersection() { body(0); translate([0, 0, -1]) cylinder(r = 165, h = 40, $fn = 120); }
    color("#f07020") intersection() { stow_arm(); translate([0, 0, -1]) cylinder(r = 130, h = Z_ARM + 55); }
    for (a = DOG_A) translate([each dog_xy(a), 0]) rotate(a + (lock == 1 ? 0 : 90)) {
        color("#3a7bd5") translate([0, 0, BOSS_TOP]) dog();
        color("#2b2b2b") translate([0, 0, BOSS_TOP + DOG[2] + 10]) mirror([0, 0, 1]) knob(DOG_LEN);
    }
}
// 단면: 20° 누름쇠를 지나는 세로 단면 (반쪽만)
module seat_section() intersection() {
    rotate(-20) children();
    translate([85, 0, -5]) cube([75, 200, 75]);
}
if (PART == "seat_lock") seat_view(1);
else if (PART == "seat_free") seat_view(0);
else if (PART == "seat_sec") seat_section() seat_view(1);
// 2D 단면 (20° 누름쇠 축을 지나는 세로면, 반지름 80~165 / 높이 0~45) + 글자
module sec_of() intersection() { projection(cut = true) rotate([-90, 0, 0]) rotate(-20) children(); translate([80, -1]) square([85, 46]); }
module seat_sec2d() {
    a = DOG_A[0];
    color("#c9ccd2") sec_of() body(0);
    color("#f07020") sec_of() stow_arm();
    color("#3a7bd5") sec_of() translate([each dog_xy(a), BOSS_TOP]) rotate(a) dog();
    color("#2b2b2b") sec_of() translate([each dog_xy(a), BOSS_TOP + DOG[2] + 10]) mirror([0, 0, 1]) knob(DOG_LEN);
    color("#6b6b6b") sec_of() translate([each dog_xy(a), TF + 4 + NUT_CLR / 2]) rotate(a) cylinder(d = NUT8_AF / cos(30), h = NUT8_H, $fn = 6);
    color("black") {
        translate([82, 48]) text("스커트 벽", size = 2.6, font = "Apple SD Gothic Neo");
        translate([104, -6]) text("플랜지 r 100~116", size = 2.4, font = "Apple SD Gothic Neo");
        translate([118, 23]) text("위치 링", size = 2.4, font = "Apple SD Gothic Neo");
        translate([122, 40]) text("손잡이 나사 M8", size = 2.4, font = "Apple SD Gothic Neo");
        translate([139, 30]) text("누름쇠", size = 2.4, font = "Apple SD Gothic Neo");
        translate([143, 5]) text("M8 너트", size = 2.4, font = "Apple SD Gothic Neo");
        translate([84, 4]) text("바닥 격자", size = 2.4, font = "Apple SD Gothic Neo");
    }
}
SEC = "case";   // 단면 한 가지씩 (그림 스크립트가 색칠): case | arm | dog | knob | nut
module seat_sec_one() { a = DOG_A[0];
    if (SEC == "case") sec_of() body(0);
    else if (SEC == "arm") sec_of() stow_arm();
    else if (SEC == "dog") sec_of() translate([each dog_xy(a), BOSS_TOP]) rotate(a) dog();
    else if (SEC == "knob") sec_of() translate([each dog_xy(a), BOSS_TOP + DOG[2] + 10]) mirror([0, 0, 1]) knob(DOG_LEN);
    else if (SEC == "nut") sec_of() translate([each dog_xy(a), TF + 4 + NUT_CLR / 2]) rotate(a) cylinder(d = NUT8_AF / cos(30), h = NUT8_H, $fn = 6); }
if (PART == "seat_sec2d") seat_sec2d();
else if (PART == "seat_sec_one") seat_sec_one();
