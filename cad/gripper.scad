// ARM-750 1:1 작동 모형 — 평행 그리퍼 + STS3215 서보 모형
//
// 서보 출력축(25T 스플라인) -> 피니언 16T -> 랙 2개(서로 반대로 움직임) -> 손가락 2개가 평행하게 열고 닫힌다.
// 손가락 사이 0..50 mm (피니언 179°). 서보 모형은 실물 외곽(45.2 x 24.7 x 35)과 같고, 속은
//   코어리스 모터(캔·회전자·브러시 캡·피니언) + 2단 기어(9/22 x 2 = 1:6, 실물 1:345 대신) + 출력축 + 자기 엔코더 자리.
//   서보 속 기어는 모듈 0.8 (2026-11-30, 노즐 0.4 만 가능: 모듈 0.5 10/40 -> 모듈 0.8 9/22, 1:16 -> 1:6).
//
// 좌표 G: 툴 플랜지 면 z=0 (J6 축 = Z), 손가락은 X 방향으로 움직인다. TCP = 손가락 패드 가운데 z=60 (sizing.GEOM tcp).
// 높이: 어댑터 0..8 | 서보 8..43 | 피니언·랙 43.3..51.3 | 손가락 받침 52..55.4 | 패드 55.4..64.6
//
// 사용: openscad -D 'PART="body"' -o body.stl gripper.scad
//   PART = assembly | servo | exploded_servo | <부품 이름> | servo_clash | grip_clash | *_tight | bolts | asm_gripper

PART = "assembly";
GAP = 30;         // 손가락 사이 [mm]
TM = 0;           // 서보 모터 회전각 [deg] (서보 속 검사용)
BODY = "idler";

$fn = 48;
EPS = 0.01;

/* ---------- 툴 플랜지 (planetary_j6.scad 와 같은 값: ISO 9409-1-31.5-4) ---------- */
TOOL_PCD = 31.5;  TOOL_PILOT = [20, 3];  TOOL_PAD_R = 22;   // 캐리어 면 반지름 22.6 — 그 밖(하우징 면)과는 닿지 않게
TCP_Z = 60;

/* ---------- 서보 STS3215 외곽 (S: 케이스 바닥 z=0, 케이스 가운데 x=y=0) ---------- */
SV = [45.2, 24.7, 35];  SV_R = 1.5;  SV_WALL = 1.2;
SV_OUT_X = 10.5;                       // 출력축 위치
SV_SPLINE = [5.9, 25, 4];              // 지름, 이 수, 길이 (케이스 위로)
SV_SPLIT = [3, 26];                    // 아래 덮개 | 가운데 틀 | 위 덮개
SV_PLATE = [24, 26];                   // 기어 판
SV_SCREW = [20.2, 9.9];                // 케이스 관통 나사 M2.5 x4 (피치 0.6)
SV_MOUNT_X = [-4, 6];  SV_MOUNT_Z = 15; // 옆면(±y) 장착 나사 M3 x4: x 위치, 높이
G_SERVO_X = -SV_OUT_X;  G_SERVO_Z = 8;   // 그리퍼 좌표에서 서보 케이스 가운데 x, 바닥 z

/* ---------- 서보 속 기어 (모듈 0.8, 압력각 25°) ---------- */
SM = 0.8;  SZ = [9, 22];               // 피니언, 큰 기어 (큰 기어 바깥 지름 19.2 — 케이스 안 폭 22.3)
SA = SM * (SZ[0] + SZ[1]) / 2;         // 중심 거리 12.4
A0 = SV_OUT_X - 2 * SA;  A1 = SV_OUT_X - SA;  A2 = SV_OUT_X;   // 모터, 중간, 출력 축 (x)
SG1 = [27, 30];  SG2 = [30.5, 33.5];   // 1단, 2단 기어 높이

/* ---------- 코어리스 모터 모형 ---------- */
MO = [12, 10.4, 10, 8.4, 8];           // 캔 바깥·안, 회전자 컵 바깥·안, 자석 심 지름
MZ = [3, 4.5, 24];                     // 캡 바닥, 캔 바닥, 캔 위 (= 기어 판 아랫면)

/* ---------- 그리퍼 기어 (모듈 1, 압력각 25°) ---------- */
GM = 1;  GZ = 16;  PR = GM * GZ / 2;   // 피니언 피치 반지름 8
GW = [43.3, 51.3];                     // 피니언·랙 높이
PA = 25;  BL = 0.25;  SBL = 0.25;   // 이 두께 감소: 모듈 1 피니언 / 모듈 0.8 서보 기어 (0.1 -> 출력 실측 빡빡함)
STROKE_MAX = 50;
SLD_FIT = 0.1;   // 슬라이더를 레일보다 더 깎는 양 (레일 틈 0.2 -> 0.3, 본체는 1회차에 출력됨)

/* ---------- 본체·어댑터·슬라이더·손가락 ---------- */
ADP = [37, 21, 8];                     // 반폭 x, 반폭 y, 윗면 z
SLD_Y = [PR + 1.25 * GM, 16];          // 슬라이더 몸 y (이뿌리 ~ 바깥면), 비둘기꼬리는 16 -> 18
SLD_U = [-10, 35];  RACK_U = [-8, 33];
WALL_IN = [SV[1] / 2 + 0.3, 16.2];     // 본체 벽 안쪽 면: 서보 칸 / 레일
WALL_OUT = 21;
FG = [52.0, 55.4, 64.6];               // 손가락 받침 아래·위, 패드 위
FG_Y = [-9, 16];  JAW = [6, 9];        // 받침 y 범위, 턱 두께(u)·반폭(y)
FHOLE = [[-8.5, 13.2], [-3.5, 13.2]];  // 손가락 나사 M3 (u, y)
ADP_SCREW = [30, 17];                  // 어댑터-본체 M3 x4

/* ================= 2D 도구 ================= */
function inv(a) = tan(a) - a * PI / 180;
function half_ang(z, m, bl, rho) = let(r = m * z / 2, rb = r * cos(PA), a = rho <= rb ? 0 : acos(rb / rho))
    max(0, ((PI * m / 2 - bl) / (2 * r) + inv(PA) - inv(a)) * 180 / PI);
module gear2d(z, m, add = 1, ded = 1.25, bl = BL) {
    r = m * z / 2;  ra = r + add * m;  rf = r - ded * m;
    rs = [for (i = [0:10]) rf - 0.03 + (ra - rf + 0.03) * i / 10];
    union() {
        circle(r = rf, $fn = 4 * z);
        for (k = [0:z - 1]) rotate(360 * k / z) polygon(concat(
            [for (rho = rs) rho * [cos(-half_ang(z, m, bl, rho)), sin(-half_ang(z, m, bl, rho))]],
            [for (i = [len(rs) - 1:-1:0]) rs[i] * [cos(half_ang(z, m, bl, rs[i])), sin(half_ang(z, m, bl, rs[i]))]]));
    }
}
module spline2d(clr = 0) offset(delta = clr) polygon([for (i = [0:2 * SV_SPLINE[1] - 1])
    (i % 2 == 0 ? SV_SPLINE[0] / 2 : SV_SPLINE[0] / 2 - 0.3) * [cos(180 * i / SV_SPLINE[1]), sin(180 * i / SV_SPLINE[1])]]);
module rrect(x, y, r) offset(r = r) square([x - 2 * r, y - 2 * r], center = true);
// 나사 단면 다각형: 원과의 최대 차이(현의 처짐) 0.05 mm 이하가 되는 가장 적은 변 수 (32 상한).
// 비틀림 단수(1회전 16단, 처짐 ~0.05 mm)와 같은 허용치 — 수나사·암나사가 같은 규칙이라 맞물림 틈은 그대로.
// linear_extrude 에 $fn = 0: 전역 $fn 이 비틀림 돌출의 변을 다시 잘게 나누지 않게 한다 (전역 96 이면 삼각형 7배).
// 둘을 합쳐 이전 STL 과 나사 단면 차 최대 0.033 mm (M3) / 0.048 mm (M5), 삼각형 1/6~1/7 (사이트 신청서 파일당 20 MB 대응, 2026-11-27).
function thr_fn(r) = min(24, max(8, ceil(180 / acos(1 - 0.05 / r))));
module thread_rod(d, pitch, len, e) linear_extrude(height = len, twist = -360 * len / pitch, slices = ceil(len / pitch * 12), convexity = 6, $fn = 0)
    translate([e, 0]) circle(d = d - 2 * e, $fn = thr_fn(d / 2 - e));
module nut_pocket(af, h) rotate(90) cylinder(d = (af + 0.3) / cos(30), h = h, $fn = 6);
// 두 기어가 +x 방향으로 맞물릴 때 B 의 회전각 (A 의 이가 0° 에 있을 때 B 는 180° 쪽에 이홈)
function mesh_rot(rA, zA, zB) = 180 - rA * zA / zB - 180 / zB;

/* ================= 서보 모형 (S 좌표) ================= */
module case_outline(off = 0) offset(delta = off) rrect(SV[0], SV[1], SV_R);
function sv_screw(k) = [k % 2 == 0 ? SV_SCREW[0] : -SV_SCREW[0], k < 2 ? SV_SCREW[1] : -SV_SCREW[1]];

module case_bottom() difference() {
    union() {
        linear_extrude(1.5) case_outline();
        linear_extrude(SV_SPLIT[0]) difference() { case_outline(); case_outline(-SV_WALL); }
        for (k = [0:3]) translate(sv_screw(k)) cylinder(d = 4.4, h = SV_SPLIT[0]);
    }
    for (k = [0:3]) translate(concat(sv_screw(k), -1)) { cylinder(d = 2.9, h = 10); cylinder(d = 4.6, h = 2.5); }
    translate([A2 - 2.6, -2.6, 1.0]) cube([5.2, 5.2, 1]);                // 엔코더 칩 자리
}
module encoder_chip() translate([A2 - 2.5, -2.5, 1.0]) difference() {   // 자기 엔코더 IC 모양 (형상만)
    cube([5, 5, 1.5]);
    for (i = [0:2]) translate([0.75 + 1.5 * i, -1, 1.2]) cube([0.5, 7, 1]);
}
module case_mid() difference() {
    union() {
        translate([0, 0, SV_SPLIT[0]]) linear_extrude(SV_SPLIT[1] - SV_SPLIT[0], convexity = 6) difference() { case_outline(); case_outline(-SV_WALL); }
        translate([0, 0, SV_PLATE[0]]) linear_extrude(SV_PLATE[1] - SV_PLATE[0]) case_outline();         // 기어 판
        translate([A0, 0, SV_SPLIT[0]]) cylinder(d = MO[0] + 1.8, h = SV_PLATE[0] - SV_SPLIT[0] + EPS);  // 모터 받침 통
        for (k = [0:3]) translate(concat(sv_screw(k), SV_SPLIT[0])) cylinder(d = 4.4, h = SV_SPLIT[1] - SV_SPLIT[0]);
        for (mx = SV_MOUNT_X, sy = [-1, 1]) translate([mx - 3, sy > 0 ? 7.6 : -SV[1] / 2 + SV_WALL - EPS, SV_MOUNT_Z - 3])
            cube([6, SV[1] / 2 - SV_WALL - 7.6 + EPS, SV_PLATE[0] - SV_MOUNT_Z + 3 + EPS]);   // 장착 나사 블록
    }
    translate([A0, 0, SV_SPLIT[0] - 1]) cylinder(d = MO[0] + 0.2, h = SV_PLATE[0] - SV_SPLIT[0] + 1);   // 모터 칸 (기어 판 아랫면까지)
    translate([A0, 0, 0]) cylinder(d = 4.4, h = 40);                                  // 모터 베어링 보스·축
    translate([A1, 0, SV_PLATE[0] - 1]) cylinder(d = 3.0, h = 5);                      // 중간 축 핀 (끼워 맞춤)
    translate([A2, 0, 0]) cylinder(d = 3.4, h = 40);                                   // 출력축 아래 끝
    for (k = [0:3]) translate(concat(sv_screw(k), 0)) cylinder(d = 2.9, h = 40);
    for (mx = SV_MOUNT_X, sy = [-1, 1]) translate([mx, sy * SV[1] / 2, SV_MOUNT_Z]) rotate([sy > 0 ? 90 : -90, 0, 0])
        translate([0, 0, -0.01]) thread_rod(3.3, 0.7, 5, 0.15);   // M3 암나사 (피치 0.7), 옆면에서 안쪽으로
}
module case_top() difference() {
    union() {
        translate([0, 0, SV_SPLIT[1]]) linear_extrude(SV[2] - 1 - SV_SPLIT[1], convexity = 6) difference() { case_outline(); case_outline(-SV_WALL); }
        translate([0, 0, SV[2] - 1]) linear_extrude(1) case_outline();
        for (k = [0:3]) translate(concat(sv_screw(k), SV_SPLIT[1])) cylinder(d = 4.4, h = SV[2] - SV_SPLIT[1]);
    }
    translate([A2, 0, SV[2] - 2]) cylinder(d = 6.3, h = 5);                            // 출력축 구멍
    translate([A1, 0, SV[2] - 1.5]) cylinder(d = 3.1, h = 1);                          // 중간 축 핀 윗끝 자리
    // M2.5 암나사: 나사(z 1.5 에서 시작)와 나사산 위상이 맞도록 1.5 + 0.6 x 40 = 25.5 에서 시작 (덮개 아랫면 26 보다 아래)
    for (k = [0:3]) translate(concat(sv_screw(k), 25.5)) thread_rod(2.8, 0.6, SV[2] - 1 - 25.5, 0.1);
}
module case_screw() {   // M2.5 x 32, 머리가 아래 덮개 아래에 묻힌다 (로컬: 머리 아랫면 z=0)
    translate([0, 0, -1.4]) cylinder(d = 4.2, h = 1.4);
    thread_rod(2.5, 0.6, 31.5, 0.1);
}
module idler_pin() translate([A1, 0, SV_PLATE[0] - 1]) cylinder(d = 2.95, h = SV[2] - 0.7 - SV_PLATE[0] + 1);

module motor_cap() translate([A0, 0, MZ[0]]) {   // 브러시 끝 캡: 브러시 2개 + 단자 2개
    difference() { cylinder(d = MO[0], h = MZ[1] - MZ[0]); translate([0, 0, -1]) cylinder(d = 3.6, h = 5); }
    for (s = [-1, 1]) {
        translate([s > 0 ? 1.5 : -2.3, -0.6, MZ[1] - MZ[0] - EPS]) cube([0.8, 1.2, 1.1]);     // 브러시 (정류자에 닿음)
        translate([s * 3.5 - 0.6, -1.5, EPS]) mirror([0, 0, 1]) cube([1.2, 3, 0.5]);         // 단자 (캡에 EPS 겹쳐 한 덩어리)
    }
}
module motor_can() translate([A0, 0, 0]) {
    difference() { translate([0, 0, MZ[1]]) cylinder(d = MO[0], h = MZ[2] - MZ[1]); translate([0, 0, MZ[1] - 1]) cylinder(d = MO[1], h = MZ[2] - MZ[1] + 2); }
    difference() {
        union() {
            translate([0, 0, MZ[2] - 0.8]) cylinder(d = MO[1] + 0.2, h = 0.8);   // 위 끝판 (베어링)
            translate([0, 0, 7]) cylinder(d = MO[4], h = MZ[2] - 7 - 0.8 + EPS);  // 자석 심 (고정자)
        }
        translate([0, 0, 0]) cylinder(d = 2.4, h = 40);
    }
}
module motor_rotor() translate([A0, 0, 0]) {   // 코어리스 회전자: 권선 바구니 + 정류자 + 축
    difference() { translate([0, 0, 6]) cylinder(d = MO[2], h = 22.2 - 6); translate([0, 0, 6.8]) cylinder(d = MO[3], h = 20); }
    for (k = [0:11]) rotate(30 * k) translate([0, 0, 7]) linear_extrude(15, twist = 25) translate([MO[2] / 2 - 0.25, -0.3]) square([0.35, 0.6]);  // 권선 무늬 (캔 안쪽과 틈 0.1)
    translate([0, 0, 4]) difference() { cylinder(d = 3, h = 2 + EPS); for (k = [0:2]) rotate(120 * k) translate([0, -0.25, -1]) cube([2, 0.5, 4]); }  // 정류자 3편
    translate([0, 0, 4]) cylinder(d = 2, h = SG1[1] + 0.5 - 4);
}
module motor_pinion() translate([A0, 0, SG1[0]]) difference() {
    linear_extrude(SG1[1] - SG1[0]) gear2d(SZ[0], SM, bl = SBL);
    translate([0, 0, -1]) cylinder(d = 2.0, h = 5);   // 축에 억지 끼움 (출력 수축으로 조여짐)
}
module idler() difference() {   // 큰 기어(1단 피동) + 작은 피니언(2단 구동) 일체
    union() {
        translate([0, 0, SG1[0]]) linear_extrude(SG1[1] - SG1[0]) gear2d(SZ[1], SM, bl = SBL);
        translate([0, 0, SG2[0] - 0.5 - EPS]) cylinder(d = 4.5, h = 0.5 + 2 * EPS);
        translate([0, 0, SG2[0]]) linear_extrude(SG2[1] - SG2[0]) gear2d(SZ[0], SM, bl = SBL);
    }
    translate([0, 0, 0]) cylinder(d = 3.3, h = 40);
}
module output() {   // 출력 기어 + 축 + 25T 스플라인 (가운데 M3 암나사: 피니언 고정)
    difference() {
        union() {
            translate([0, 0, SV_PLATE[0] - 1]) cylinder(d = 3, h = SG2[0] - SV_PLATE[0] + 1 + EPS);   // 아래 축 끝 (엔코더 자석 자리)
            translate([0, 0, SG2[0]]) linear_extrude(SG2[1] - SG2[0]) gear2d(SZ[1], SM, bl = SBL);
            translate([0, 0, SG2[1] - EPS]) cylinder(d = 6, h = SV[2] - SG2[1] + EPS);
            translate([0, 0, SV[2] - EPS]) linear_extrude(SV_SPLINE[2] + EPS) spline2d();
        }
        translate([0, 0, SV_PLATE[0] - 1.1]) cylinder(d = 2, h = 0.7);                           // 자석 자리
        translate([0, 0, SV[2] + SV_SPLINE[2] - 4]) thread_rod(3.3, 0.7, 4.1, 0.15);
    }
}
// 기어 각도: 모터 TM -> 중간 -> 출력
function idler_rot(tm) = mesh_rot(tm, SZ[0], SZ[1]);
function output_rot(tm) = mesh_rot(idler_rot(tm), SZ[0], SZ[1]);
SERVO_BODIES = ["case_bottom", "case_mid", "case_top", "case_screws", "idler_pin", "motor_cap", "motor_can",
                "motor_rotor", "motor_pinion", "idler", "output", "encoder_chip"];
module servo_body(n, tm = TM) {
    if (n == "case_bottom") case_bottom();
    else if (n == "case_mid") case_mid();
    else if (n == "case_top") case_top();
    else if (n == "case_screws") for (k = [0:3]) translate(concat(sv_screw(k), 1.5)) case_screw();
    else if (n == "idler_pin") idler_pin();
    else if (n == "motor_cap") motor_cap();
    else if (n == "motor_can") motor_can();
    else if (n == "motor_rotor") translate([A0, 0, 0]) rotate(tm) translate([-A0, 0, 0]) motor_rotor();
    else if (n == "motor_pinion") translate([A0, 0, 0]) rotate(tm) translate([-A0, 0, 0]) motor_pinion();
    else if (n == "idler") translate([A1, 0, 0]) rotate(idler_rot(tm)) idler();
    else if (n == "output") translate([A2, 0, 0]) rotate(output_rot(tm)) output();
    else if (n == "encoder_chip") encoder_chip();
}
SERVO_COLORS = [["case_bottom", "#1d1d1f"], ["case_mid", "#2a2a2e"], ["case_top", "#1d1d1f"], ["case_screws", "#9aa4ae"],
                ["idler_pin", "#9aa4ae"], ["motor_cap", "#3b3b3b"], ["motor_can", "#c8c8cc"], ["motor_rotor", "#b87333"],
                ["motor_pinion", "#d9b45a"], ["idler", "#d9b45a"], ["output", "#d9b45a"], ["encoder_chip", "#2e7d32"]];
module servo_scene(tm = TM, explode = 0, cut = false) {
    ez = [["case_bottom", -30], ["encoder_chip", -18], ["motor_cap", -8], ["case_mid", 0], ["motor_can", 10], ["motor_rotor", 30],
          ["idler_pin", 36], ["motor_pinion", 44], ["idler", 54], ["output", 68], ["case_top", 92], ["case_screws", -45]];
    for (c = SERVO_COLORS) color(c[1]) translate([0, 0, explode * ez[search([c[0]], ez)[0]][1]])
        if (cut) intersection() { servo_body(c[0], tm); translate([-30, 0, -10]) cube([60, 20, 60]); } else servo_body(c[0], tm);
}

/* ================= 그리퍼 (G 좌표) ================= */
OPEN_DEG = (GAP / 2) / PR * 180 / PI;              // 닫힘(0) 에서 피니언이 돈 각도
PIN_ROT = 90 + OPEN_DEG;                            // 피니언 이가 +y 를 향할 때 닫힘
function rack_x(k) = PI * GM / 2 + k * PI * GM;     // 슬라이더 좌표 u 에서 랙 이 가운데

module adapter() difference() {
    union() {
        cylinder(r = TOOL_PAD_R, h = 1.5 + EPS, $fn = 96);                                // 캐리어 면에만 닿는 받침
        translate([0, 0, 1.5]) linear_extrude(ADP[2] - 1.5) rrect(2 * ADP[0], 2 * ADP[1], 4);
        translate([0, 0, -TOOL_PILOT[1] + 0.2]) cylinder(d = TOOL_PILOT[0] - 0.4, h = TOOL_PILOT[1] - 0.2 + EPS, $fn = 96);   // 센터링 파일럿
    }
    for (k = [0:3]) rotate(45 + 90 * k) translate([TOOL_PCD / 2, 0, -5]) {   // 툴 플랜지 M5 x4 (머리는 서보 아래)
        cylinder(d = 5.5, h = 20);
        translate([0, 0, 5 + ADP[2] - 5.3]) cylinder(d = 9.1, h = 10);
    }
    for (sx = [-1, 1], sy = [-1, 1]) translate([sx * ADP_SCREW[0], sy * ADP_SCREW[1], -1]) {   // 본체 M3 x4 (아래에서)
        cylinder(d = 3.4, h = 20);
        cylinder(d = 6.1, h = 1 + 1.5 + 3.3);
    }
    translate([0, 0, -5]) cylinder(d = 8, h = 20);   // 가운데 (모터 축·배선 자리)
}

module dovetail2d(off = 0) polygon([[SLD_Y[1] - 1 - off, (GW[0] + GW[1]) / 2 - 2 - 1 - off], [SLD_Y[1] + 2 + off * 1.4, (GW[0] + GW[1]) / 2],
                                    [SLD_Y[1] - 1 - off, (GW[0] + GW[1]) / 2 + 2 + 1 + off]]);   // (y, z) 꼬리 45°
module body() difference() {
    union() {
        for (s = [-1, 1]) mirror([0, s > 0 ? 0 : 1, 0]) {
            translate([-ADP[0], WALL_IN[0], G_SERVO_Z]) cube([2 * ADP[0], WALL_OUT - WALL_IN[0], GW[0] - G_SERVO_Z]);   // 서보 칸 옆벽
            translate([-ADP[0], WALL_IN[1], GW[0] - EPS]) cube([2 * ADP[0], WALL_OUT - WALL_IN[1], GW[1] - GW[0] + EPS]); // 레일
        }
        for (x = [G_SERVO_X - SV[0] / 2 - 0.3 - 2.4, G_SERVO_X + SV[0] / 2 + 0.3])   // 끝벽
            translate([x, -WALL_IN[0] - EPS, G_SERVO_Z]) cube([2.4, 2 * WALL_IN[0] + 2 * EPS, SV[2]]);
    }
    for (s = [-1, 1]) mirror([0, s > 0 ? 0 : 1, 0]) {
        translate([-ADP[0] - 1, 0, 0]) rotate([90, 0, 90]) linear_extrude(2 * ADP[0] + 2) dovetail2d(0.2);   // 레일 홈
        for (w = [[-35, 15], [0, 14], [17, 17]]) translate([w[0], 0, 14]) rotate([-90, 0, 0]) linear_extrude(30)   // 옆창 (꼭대기 45°)
            polygon([[0, 0], [w[1], 0], [w[1], -16], [w[1] / 2, -16 - w[1] / 2], [0, -16]]);
    }
    for (sx = [-1, 1], sy = [-1, 1]) translate([sx * ADP_SCREW[0], sy * ADP_SCREW[1], G_SERVO_Z - 1]) {   // 어댑터 M3 + 너트 홈 (안쪽에서)
        cylinder(d = 3.4, h = 8);
        translate([0, 0, 4]) hull() { nut_pocket(5.5, 2.6); translate([0, -sy * 8, 0]) nut_pocket(5.5, 2.6); }
    }
    for (mx = SV_MOUNT_X, sy = [-1, 1]) translate([G_SERVO_X + mx, 0, G_SERVO_Z + SV_MOUNT_Z])   // 서보 장착 M3 (옆벽 밖에서)
        rotate([sy > 0 ? -90 : 90, 0, 0]) { cylinder(d = 3.4, h = 30); translate([0, 0, WALL_OUT - 3.3]) cylinder(d = 6, h = 10); }
}

module pinion() difference() {
    translate([0, 0, GW[0]]) linear_extrude(GW[1] - GW[0]) gear2d(GZ, GM);
    translate([0, 0, GW[0] - 1]) linear_extrude(G_SERVO_Z + SV[2] + SV_SPLINE[2] + 0.1 - GW[0] + 1) spline2d(0.08);   // 스플라인 자리
    translate([0, 0, GW[0]]) cylinder(d = 3.4, h = 20);
    translate([0, 0, GW[1] - 3]) cylinder(d = 6, h = 5);
}
// 슬라이더(랙): 위쪽(+y) 것을 기준으로 그린다. u 원점 = 손가락 턱 면, 아래쪽 것은 z 축으로 180° 돌린 같은 부품.
module slider() difference() {
    union() {
        translate([SLD_U[0], SLD_Y[0], GW[0]]) cube([SLD_U[1] - SLD_U[0], SLD_Y[1] - SLD_FIT - SLD_Y[0], GW[1] - GW[0]]);
        for (k = [floor(RACK_U[0] / (PI * GM)):ceil(RACK_U[1] / (PI * GM))]) if (rack_x(k) > RACK_U[0] && rack_x(k) < RACK_U[1])
            translate([rack_x(k), 0, GW[0]]) linear_extrude(GW[1] - GW[0]) polygon([      // 랙 이 (압력각 25°)
                [-(PI * GM / 2 - BL) / 2 - (SLD_Y[0] - PR) * tan(PA) - 0.01, SLD_Y[0] + EPS], [-(PI * GM / 2 - BL) / 2 + GM * tan(PA), PR - GM],
                [(PI * GM / 2 - BL) / 2 - GM * tan(PA), PR - GM], [(PI * GM / 2 - BL) / 2 + (SLD_Y[0] - PR) * tan(PA) + 0.01, SLD_Y[0] + EPS]]);
        translate([SLD_U[0], 0, 0]) rotate([90, 0, 90]) linear_extrude(SLD_U[1] - SLD_U[0]) dovetail2d(-SLD_FIT);
        translate([SLD_U[0], SLD_Y[0], GW[1] - EPS]) cube([10, SLD_Y[1] - SLD_Y[0], FG[0] - GW[1] + EPS]);   // 손가락 받침 자리
    }
    for (h = FHOLE) translate([h[0], h[1], GW[0] - 1]) {   // 손가락 나사: 너트는 아랫면 홈에 (나사가 위로 당겨 홈 천장에 걸린다)
        cylinder(d = 3.4, h = 20);
        nut_pocket(5.5, 1 + 2.6);
    }
}
module finger() difference() {
    union() {
        translate([SLD_U[0], FG_Y[0], FG[0]]) cube([-SLD_U[0], FG_Y[1] - FG_Y[0], FG[1] - FG[0]]);
        translate([-JAW[0], -JAW[1], FG[1] - EPS]) cube([JAW[0], 2 * JAW[1], FG[2] - FG[1] + EPS]);
    }
    for (z = [FG[1] + 1.5:1.5:FG[2] - 1]) translate([0, -JAW[1] - 1, z]) rotate([-90, 0, 0])   // 패드 미끄럼 방지 홈
        linear_extrude(2 * JAW[1] + 2) polygon([[0.01, -0.45], [-0.5, 0], [0.01, 0.45]]);
    for (h = FHOLE) translate([h[0], h[1], FG[0] - 1]) { cylinder(d = 3.4, h = 10); translate([0, 0, FG[1] - FG[0] + 1 - 3.3]) cylinder(d = 6, h = 5); }
}

/* ---------- 긴 손가락 (2026-12-04) ----------
   기존 손가락은 패드가 9.2 mm 뿐이라 물체 끝만 꼬집었다. 받침판·나사 자리(FHOLE)는 그대로 두고 패드를 45 mm 로 늘린다.
   - 두께: 뿌리 10 (받침판 u 전체) -> 끝 6, 바깥 면만 기울어짐 (안쪽 면은 곧음 = 평행 집게 그대로)
   - 안쪽 면: 세로 90° V홈 (깊이 2.5) — 펜·막대·둥근 물체가 가운데로 모인다 + 가로 미끄럼 방지 홈 2 mm 간격
   - 끝 안쪽 모서리 3 mm 45° 모따기 (물체 밑으로 밀어 넣기 쉽게)
   - 출력: 옆(-y 면)으로 눕혀서 — 층이 손가락 길이 방향으로 쌓여 굽힘에 강하다 (세워 출력하면 뿌리에서 층이 갈라진다)
   나사 머리 자리(y 13.2, 반지름 3)는 패드(y ±9)와 1.2 mm 떨어져 육각 렌치가 위에서 들어간다. */
LONG_FINGER = 1;                 // 1 = 긴 손가락으로 조립·검사 (기존 finger 는 출력용으로 남김)
FL_DEPTH = 45;  FL_T = [10, 6];  FL_V = 2.5;  FL_TIP = 3;
FL_TOP = FG[1] + FL_DEPTH;       // 패드 끝 z 100.4
module finger_long() difference() {
    union() {
        translate([SLD_U[0], FG_Y[0], FG[0]]) cube([-SLD_U[0], FG_Y[1] - FG_Y[0], FG[1] - FG[0]]);
        hull() {
            translate([-FL_T[0], -JAW[1], FG[1] - EPS]) cube([FL_T[0], 2 * JAW[1], 0.01]);
            translate([-FL_T[1], -JAW[1], FL_TOP - 0.01]) cube([FL_T[1], 2 * JAW[1], 0.01]);
        }
    }
    // 세로 V홈 (안쪽 면 u = 0)
    translate([0, 0, FG[1] + 1.5]) linear_extrude(FL_TOP) polygon([[0.01, -FL_V - 0.01], [-FL_V, 0], [0.01, FL_V + 0.01]]);
    // 가로 미끄럼 방지 홈
    for (z = [FG[1] + 2:2:FL_TOP - FL_TIP - 1]) translate([0, -JAW[1] - 1, z]) rotate([-90, 0, 0])
        linear_extrude(2 * JAW[1] + 2) polygon([[0.01, -0.45], [-0.5, 0], [0.01, 0.45]]);
    // 끝 안쪽 모따기
    translate([0, -JAW[1] - 1, FL_TOP]) rotate([-90, 0, 0]) linear_extrude(2 * JAW[1] + 2) polygon([[0.01, -0.01], [0.01, FL_TIP], [-FL_TIP, -0.01]]);
    for (h = FHOLE) translate([h[0], h[1], FG[0] - 1]) { cylinder(d = 3.4, h = 10); translate([0, 0, FG[1] - FG[0] + 1 - 3.3]) cylinder(d = 6, h = 5); }
}
module finger_sel() if (LONG_FINGER == 1) finger_long(); else finger();

GRIP_BODIES = ["adapter", "body", "servo_case", "servo_output", "pinion", "slider_a", "slider_b", "finger_a", "finger_b"];
module grip_body(n) {
    if (n == "adapter") adapter();
    else if (n == "body") body();
    else if (n == "servo_case") translate([G_SERVO_X, 0, G_SERVO_Z]) linear_extrude(SV[2]) case_outline();
    else if (n == "servo_output") translate([0, 0, G_SERVO_Z]) rotate(PIN_ROT) translate([-A2, 0, 0])
        intersection() { translate([A2, 0, 0]) output(); translate([A2 - 5, -5, SV[2] + 0.01]) cube([10, 10, 10]); }
    else if (n == "pinion") rotate(PIN_ROT) pinion();
    else if (n == "slider_a") translate([-GAP / 2, 0, 0]) slider();
    else if (n == "slider_b") rotate(180) translate([-GAP / 2, 0, 0]) slider();
    else if (n == "finger_a") translate([-GAP / 2, 0, 0]) finger_sel();
    else if (n == "finger_b") rotate(180) translate([-GAP / 2, 0, 0]) finger_sel();
}
// 서보 실물 각도: 출력 = 피니언 각도가 되도록 모터 각도를 거꾸로 구한다 (출력 = 175.5 - 중간/4, 중간 = 175.5 - 모터/4)
function tm_for_output(o) = 4 * (175.5 - 4 * (175.5 - o));
module gripper_scene() {
    color("#5a6470") adapter();
    color("#f07020") body();
    translate([G_SERVO_X, 0, G_SERVO_Z]) translate([-0, 0, 0]) servo_scene(tm_for_output(PIN_ROT));
    color("#d9b45a") rotate(PIN_ROT) pinion();
    color("#c8c8cc") { grip_body("slider_a"); grip_body("slider_b"); }
    color("#2b2b2b") { grip_body("finger_a"); grip_body("finger_b"); }
}

/* ================= 출력 방향 ================= */
module print_part(name) {
    if (name == "adapter") translate([0, 0, ADP[2]]) rotate([180, 0, 0]) adapter();          // 그리퍼 쪽 면이 베드
    else if (name == "body") translate([0, 0, -G_SERVO_Z]) body();
    else if (name == "pinion") translate([0, 0, GW[1]]) rotate([180, 0, 0]) pinion();
    else if (name == "slider") translate([0, 0, -GW[0]]) slider();
    else if (name == "finger") translate([0, 0, -FG[0]]) finger();                          // 받침 아랫면이 베드
    else if (name == "finger_long") translate([0, 0, -FG_Y[0]]) rotate([90, 0, 0]) translate([0, 0, 0]) finger_long();   // -y 면이 베드 (옆으로 눕힘)
    else if (name == "case_bottom") case_bottom();
    else if (name == "case_mid") translate([0, 0, SV_PLATE[1]]) rotate([180, 0, 0]) case_mid();   // 기어 판이 베드
    else if (name == "case_top") translate([0, 0, SV[2]]) rotate([180, 0, 0]) case_top();
    else if (name == "case_screw") translate([0, 0, 1.4]) case_screw();
    else if (name == "idler_pin") translate([-A1, 0, -SV_PLATE[0] + 1]) idler_pin();
    else if (name == "motor_cap") translate([-A0, 0, -MZ[0] + 0.5]) motor_cap();
    else if (name == "motor_can") translate([0, 0, MZ[2]]) rotate([180, 0, 0]) translate([-A0, 0, 0]) motor_can();   // 위 끝판이 베드
    else if (name == "motor_rotor") translate([-A0, 0, -4]) motor_rotor();
    else if (name == "motor_pinion") translate([-A0, 0, -SG1[0]]) motor_pinion();
    else if (name == "idler") translate([0, 0, -SG1[0]]) idler();
    else if (name == "output") translate([0, 0, -SV_PLATE[0] + 1]) output();
    else if (name == "encoder_chip") translate([-A2, 0, -1]) encoder_chip();
    else if (name == "asm_gripper") gripper_scene();
    // arm.scad 조립 장면용 (G 좌표 그대로): 틀 / 서보 / 움직이는 부분
    else if (name == "asm_g_frame") { adapter(); body(); }
    else if (name == "asm_g_body") body();   // 빠른 교체 결합부(toolchanger.scad)용: 어댑터 없이
    else if (name == "asm_g_servo") translate([G_SERVO_X, 0, G_SERVO_Z]) servo_scene(tm_for_output(PIN_ROT));
    else if (name == "asm_g_move") { rotate(PIN_ROT) pinion(); for (n = ["slider_a", "slider_b", "finger_a", "finger_b"]) grip_body(n); }
}

/* ================= 검사 ================= */
module grip_rods() {   // 볼트 몸통: 어댑터 M5 (캐리어까지), 본체 M3, 손가락 M3, 서보 장착 M3, 피니언 M3
    for (k = [0:3]) rotate(45 + 90 * k) translate([TOOL_PCD / 2, 0, -7]) { cylinder(d = 5, h = 7 + ADP[2] - 5.3); translate([0, 0, 7 + ADP[2] - 5.3]) cylinder(d = 8.5, h = 5); }
    for (sx = [-1, 1], sy = [-1, 1]) translate([sx * ADP_SCREW[0], sy * ADP_SCREW[1], 1.5 + 3.3]) cylinder(d = 3, h = G_SERVO_Z + 6.6 - 4.8);
    for (h = FHOLE) for (r = [0, 180]) rotate(r) translate([-GAP / 2 + h[0], h[1], GW[0] + 1]) cylinder(d = 3, h = FG[1] - 3.3 - GW[0] - 1);
    rotate(PIN_ROT) translate([0, 0, G_SERVO_Z + SV[2] + SV_SPLINE[2] - 4]) cylinder(d = 3, h = GW[1] - 3 - (G_SERVO_Z + SV[2] + SV_SPLINE[2] - 4));
}
if (PART == "assembly") gripper_scene();
else if (PART == "servo") servo_scene();
else if (PART == "servo_section") servo_scene(cut = true);
else if (PART == "exploded_servo") servo_scene(explode = 1);
else if (PART == "servo_clash") intersection() { servo_body(BODY); union() { for (n = SERVO_BODIES) if (n != BODY) servo_body(n); } }
else if (PART == "servo_tight") intersection() {   // 모터 피니언을 0.12 mm 키우면 중간 기어와 닿아야 함
    translate([A0, 0, SG1[0]]) rotate(TM) linear_extrude(SG1[1] - SG1[0]) offset(delta = SBL + 0.05) gear2d(SZ[0], SM, bl = SBL);
    servo_body("idler");
}
else if (PART == "grip_clash") intersection() { grip_body(BODY); union() { for (n = GRIP_BODIES) if (n != BODY) grip_body(n); } }
else if (PART == "grip_tight") intersection() {    // 피니언을 0.2 mm 키우면 랙과 닿아야 함
    rotate(PIN_ROT) translate([0, 0, GW[0]]) linear_extrude(GW[1] - GW[0]) offset(delta = BL + 0.1) gear2d(GZ, GM);
    union() { grip_body("slider_a"); grip_body("slider_b"); }
}
else if (PART == "bolts") intersection() { union() { for (n = GRIP_BODIES) if (n != "servo_output") grip_body(n); } grip_rods(); }
else print_part(PART);
