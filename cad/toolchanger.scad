// 빠른 교체 결합부 (도구 바꿔 끼우기) — 카메라 퀵릴리즈(아르카 스위스)식 45° 비둘기꼬리 + 옆 손잡이 나사
//
//   J6 판 (master): J6 툴 플랜지(ISO 9409-1-31.5-4: PCD 31.5, M5 x4, 파일럿 Ø20)에 한 번만 볼트로 고정.
//                   위에 x 방향 비둘기꼬리 홈(바닥 폭 36, 높이 5, 45°) + -x 끝 멈춤벽 + +y 턱에 M5 손잡이 나사.
//   도구 판 (tool):  아래에 비둘기꼬리 혀. +x 쪽에서 밀어 넣어 멈춤벽에 닿으면 손잡이 나사를 조인다
//                   -> 나사 끝이 혀의 45° 면을 밀어 반대쪽 턱·바닥에 눌림 (흔들림 없음). 풀면 미끄러져 빠짐.
//   그리퍼 도구 판: 윗면이 기존 그리퍼 어댑터와 같다 (74 x 42 판, 본체 M3 x4 를 아래에서) -> 그리퍼는 그대로.
//   빈 도구 판:     지름 48 원판, M3 x4 (PCD 31.5) + 가운데 구멍 — 앞으로 만들 도구용.
//   가운데 구멍 Ø10 (J6 판) / Ø8 (도구 판): 서보 배선.
// 좌표: J6 툴 면 z = 0, +z = 도구 쪽 (planetary_j6.scad, gripper.scad 와 같음). 그리퍼는 QC_H 만큼 바깥으로 간다.
// 출력: 둘 다 뒤집어서 (J6 판은 홈 쪽, 도구 판은 도구 쪽 면이 바닥) — 45° 면만 있어 받침 없음.
//
// 사용: openscad -D 'PART="master"' -o m.stl toolchanger.scad
//   PART = master | tool_gripper | tool_blank | knob | master_print | tool_gripper_print | tool_blank_print | assembly | check_*
use <fasteners.scad>

PART = "assembly";
SLIDE = 0;          // 도구 판을 +x 로 뺀 거리 (그림용)
$fn = 64;
EPS = 0.01;

// J6 툴 플랜지 (planetary_j6.scad 와 같은 값)
TOOL_PCD = 31.5;  TOOL_PILOT = [20, 3];  TOOL_PAD_R = 22;   // 캐리어 면 반지름 22.6 — 그 밖(하우징 면)과는 닿지 않게
// J6 판
MW = 52;  MR = 6;                         // 정사각 한 변, 모서리 반지름 (J6 하우징 Ø70 안)
PAD_H = 1.5;  FLOOR_Z = 9;                // 캐리어 면 받침 두께, 홈 바닥 높이
DV_B = 36;  DV_H = 5;                     // 홈 바닥 폭, 높이 (45° -> 입구 폭 26)
JAW_TOP = FLOOR_Z + DV_H;                 // 14
STOP_X = -MW / 2 + 4;                     // 멈춤벽 안쪽 면 (-20)
CLR = 0.3;                                // 혀-홈 틈 (45° 면에 수직)
M5_HEAD = [9.1, 5.3];                     // 카운터보어 (머리 8.5 x 5)
M5_LEN = 10;                              // J6 플랜지 볼트 (머리 아래 길이) — 캐리어 암나사 7 중 6.3 물림
KNOB_Z = FLOOR_Z + DV_H / 2;              // 손잡이 나사 높이 11.5
KNOB_LEN = 14;  KNOB_HD = [16, 6];        // 손잡이 나사: 나사산 길이, 머리 지름·높이
NUT5 = [8, 4];                            // M5 너트 맞변, 두께
NUT_Y = 21.5;                             // 너트 가운데 y
// 도구 판
TP_Z0 = JAW_TOP + CLR;                    // 판 아랫면 14.3
GR_ADP = [37, 21];  GR_TOP = TP_Z0 + 6.5; // 그리퍼 판 반폭 (기존 어댑터와 같음), 윗면 20.8
GR_SCREW = [30, 17];  GR_SEAT = 3.2;      // 그리퍼 본체 M3 x4 (기존과 같은 위치, 머리 자리는 윗면 3.2 아래)
QC_H = GR_TOP - 8;                        // 그리퍼가 바깥으로 가는 거리 (기존 어댑터 윗면 z 8) = 12.8
BL_R = 24;  BL_TOP = TP_Z0 + 5;           // 빈 도구 판

/* ---------- 도구 ---------- */
module rrect(w, h, r) offset(r) square([w - 2 * r, h - 2 * r], center = true);
module hex(af, h) rotate(90) cylinder(d = af / cos(30), h = h, $fn = 6);
// 비둘기꼬리 단면 (y, z): 바닥 폭 b, 높이 h, 45° 로 좁아짐
module dv2d(b, h, z0) polygon([[-b / 2, z0], [b / 2, z0], [b / 2 - h, z0 + h], [-b / 2 + h, z0 + h]]);
module along_x(x0, x1) translate([x0, 0, 0]) rotate([90, 0, 90]) linear_extrude(x1 - x0) children();

/* ---------- J6 판 ---------- */
module master() difference() {
    union() {
        translate([0, 0, -TOOL_PILOT[1] + 0.2]) cylinder(d = TOOL_PILOT[0] - 0.4, h = TOOL_PILOT[1] - 0.2 + EPS);   // 파일럿
        cylinder(r = TOOL_PAD_R, h = PAD_H + EPS);                                                              // 캐리어 면 받침
        translate([0, 0, PAD_H]) linear_extrude(JAW_TOP - PAD_H) rrect(MW, MW, MR);
    }
    // 비둘기꼬리 홈 (+x 끝으로 열림, -x 는 멈춤벽)
    along_x(STOP_X, MW) dv2d(DV_B, DV_H + EPS, FLOOR_Z);
    // J6 플랜지 볼트 M5 x4 (머리는 홈 바닥 아래)
    for (k = [0:3]) rotate(45 + 90 * k) translate([TOOL_PCD / 2, 0, 0]) {
        translate([0, 0, -5]) cylinder(d = 5.5, h = 20, $fn = 32);
        translate([0, 0, FLOOR_Z - M5_HEAD[1]]) cylinder(d = M5_HEAD[0], h = 20, $fn = 48);
    }
    translate([0, 0, -5]) cylinder(d = 10, h = 30);    // 배선
    // 손잡이 나사: +y 턱을 y 방향으로 관통 + 너트 홈 (위에서 넣음, 꼭짓점이 위아래 -> 돌지 않음)
    translate([0, 0, KNOB_Z]) rotate([-90, 0, 0]) cylinder(d = 5.6, h = 40, $fn = 32);
    translate([0, NUT_Y, KNOB_Z]) hull() for (z = [0, 20]) translate([0, 0, z])
        rotate([-90, 0, 0]) translate([0, 0, -(NUT5[1] + CLR) / 2]) rotate(30) cylinder(d = (NUT5[0] + CLR) / cos(30), h = NUT5[1] + CLR, $fn = 6);
}
// 손잡이 나사 (출력 M5, fasteners.scad 와 같은 나사산): 머리 아랫면 z = 0, 나사산 +z
module knob() {
    translate([0, 0, -KNOB_HD[1]]) difference() {
        cylinder(d = KNOB_HD[0], h = KNOB_HD[1]);
        for (k = [0:5]) rotate(60 * k) translate([KNOB_HD[0] / 2 + 0.8, 0, -1]) cylinder(d = 3.5, h = KNOB_HD[1] + 2, $fn = 16);
    }
    bolt_shaft();
}
module bolt_shaft() intersection() {   // fasteners.scad bolt() 의 몸통만 (머리 없이) — 같은 나사산
    difference() { bolt(5, KNOB_LEN); translate([0, 0, -20]) cylinder(d = 20, h = 20); }
}

/* ---------- 도구 판 ---------- */
// 혀: 홈보다 45° 면에 수직으로 CLR 작음, 바닥은 홈 바닥에 닿음, 멈춤벽 쪽 끝은 CLR 띄움
module tongue() {
    o = CLR * sqrt(2);   // 45° 면 틈 CLR -> 폭 방향 CLR*√2 줄임
    along_x(STOP_X + CLR, MW / 2) dv2d(DV_B - 2 * o, DV_H, FLOOR_Z);
    along_x(STOP_X + CLR, MW / 2) translate([-(DV_B - 2 * o) / 2 + DV_H, JAW_TOP - EPS]) square([DV_B - 2 * o - 2 * DV_H, CLR + 2 * EPS]);
}
module tool_gripper() difference() {
    union() {
        tongue();
        translate([0, 0, TP_Z0]) linear_extrude(GR_TOP - TP_Z0) rrect(2 * GR_ADP[0], 2 * GR_ADP[1], 4);
    }
    for (sx = [-1, 1], sy = [-1, 1]) translate([sx * GR_SCREW[0], sy * GR_SCREW[1], 0]) {   // 그리퍼 본체 M3 x4 (아래에서)
        translate([0, 0, TP_Z0 - 1]) cylinder(d = 3.4, h = 20, $fn = 24);
        translate([0, 0, TP_Z0 - 1]) cylinder(d = 6.1, h = GR_TOP - GR_SEAT - TP_Z0 + 1, $fn = 32);
    }
    translate([0, 0, 0]) cylinder(d = 8, h = 40);   // 배선
}
module tool_blank() difference() {
    union() { tongue(); translate([0, 0, TP_Z0]) cylinder(r = BL_R, h = BL_TOP - TP_Z0); }
    for (k = [0:3]) rotate(45 + 90 * k) translate([TOOL_PCD / 2, 0, TP_Z0 - 1]) {
        cylinder(d = 3.4, h = 20, $fn = 24);
        translate([0, 0, BL_TOP - TP_Z0 - 1.4]) hex(5.8, 3);   // M3 너트 (윗면에서 2.4 깊이, 도구가 위에서 볼트)
    }
    cylinder(d = 8, h = 40);
}
// 그리퍼 (gripper.scad 의 G 좌표: 기존 어댑터 윗면 z 8) — 어댑터 빼고 QC_H 만큼 올림
module gripper_on_tool() translate([0, 0, QC_H]) {
    color("#f07020") import("stl/gripper/asm_g_body.stl", convexity = 8);
    color("#1d1d1f") import("stl/gripper/asm_g_servo.stl", convexity = 8);
    color("#c8c8cc") import("stl/gripper/asm_g_move.stl", convexity = 8);
}

/* ---------- 장면 ---------- */
// 손잡이 나사 끝 y: 혀의 45° 면은 나사 높이에서 y = DV_B/2 - CLR*√2 - DV_H/2 (15.08). 조이면 그 안으로 파고든다.
TONGUE_FACE_Y = DV_B / 2 - CLR * sqrt(2) - DV_H / 2;
KNOB_IN = TONGUE_FACE_Y;   // 닿은 상태 (그림)
module knob_placed(y_tip = KNOB_IN) translate([0, y_tip + KNOB_LEN, KNOB_Z]) rotate([90, 0, 0]) knob();
module assembly() {
    color("#5a6470") master();
    color("#f07020") translate([SLIDE, 0, 0]) tool_gripper();
    color("#2b2b2b") knob_placed(SLIDE == 0 ? KNOB_IN : DV_B / 2 - DV_H / 2 + 1);
    color("#2b2b2b") for (k = [0:3]) rotate(45 + 90 * k) translate([TOOL_PCD / 2, 0, FLOOR_Z - M5_HEAD[1] + 5]) mirror([0, 0, 1]) bolt(5, M5_LEN);
}
if (PART == "master") master();
else if (PART == "tool_gripper") tool_gripper();
else if (PART == "tool_blank") tool_blank();
else if (PART == "knob") knob();
else if (PART == "master_print") translate([0, 0, JAW_TOP]) mirror([0, 0, 1]) master();
else if (PART == "tool_gripper_print") translate([0, 0, GR_TOP]) mirror([0, 0, 1]) tool_gripper();
else if (PART == "tool_blank_print") translate([0, 0, BL_TOP]) mirror([0, 0, 1]) tool_blank();
else if (PART == "knob_print") translate([0, 0, KNOB_HD[1]]) knob();
else if (PART == "assembly") assembly();
// 검사
else if (PART == "check_fit") intersection() { master(); tool_gripper(); }                       // 0 이어야 함
else if (PART == "check_blank") intersection() { master(); tool_blank(); }
else if (PART == "check_knob") intersection() { union() { master(); tool_gripper(); } knob_placed(DV_B / 2 + 0.1); }   // 풀린 상태 (끝이 홈 벽 안): 0
else if (PART == "check_knob_bite") intersection() { tool_gripper(); knob_placed(TONGUE_FACE_Y - 0.6); }                  // 조이면 혀를 누름 (> 0)
else if (PART == "check_knob_free") intersection() { master(); knob_placed(TONGUE_FACE_Y - 0.6); }                       // 조여도 J6 판과는 0
else if (PART == "check_gripper") intersection() { union() { master(); tool_gripper(); } gripper_on_tool(); }             // 0
else if (PART == "qc_plates") { master(); tool_gripper(); knob_placed(); }   // arm.scad 용 (툴 면 z=0): 결합부만
else if (PART == "qc_asm") { master(); tool_gripper(); knob_placed(); gripper_on_tool(); }   // arm.scad 용 (툴 면 z=0)
else if (PART == "check_bolts") intersection() { master(); for (k = [0:3]) rotate(45 + 90 * k) translate([TOOL_PCD / 2, 0, FLOOR_Z - M5_HEAD[1] + 5]) mirror([0, 0, 1]) bolt(5, M5_LEN); }
else if (PART == "check_slide") intersection() { master(); hull() for (x = [0, 60]) translate([x, 0, 0]) tongue(); }   // 혀를 +x 로 빼는 길에 막힘 없음 (판은 J6 판 위 0.3)
// 그림용
SEC = "master";
module sec_x0() projection(cut = true) rotate([0, -90, 0]) rotate([0, 0, 0]) children();   // x = 0 단면, 2D (z, y) -> 그림에서 돌림
if (PART == "scene_on") { assembly(); gripper_on_tool(); }
else if (PART == "scene_off") { color("#5a6470") master(); color("#2b2b2b") knob_placed(DV_B / 2 + 1);
                                translate([70, 0, 0]) { color("#f07020") tool_gripper(); gripper_on_tool(); } }
else if (PART == "parts_layout") {
    color("#5a6470") master_lay();
    translate([75, 0, 0]) color("#f07020") tool_gripper();
    translate([0, -70, 0]) color("#e0a050") tool_blank();
    translate([70, -70, 0]) color("#e0a050") tool_blank();
    translate([130, -70, KNOB_HD[1]]) color("#2b2b2b") knob();
}
else if (PART == "sec_one") sec_x0() { if (SEC == "master") master(); else if (SEC == "tool") tool_gripper(); else if (SEC == "knob") knob_placed(TONGUE_FACE_Y - 0.3); }
module master_lay() master();
