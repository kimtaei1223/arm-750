// ARM-750 1:1 작동 모형 — J6 유성기어 감속기 (1:5) + 툴 플랜지
//
// 태양기어(모터 축 D컷 직결) -> 유성기어 3개 -> 고정 링기어(하우징 일체) / 캐리어 = 출력 = 툴 플랜지.
// 손목 안에서 J5 모터와 겹치지 않도록 길이를 줄여 1단 1:5 (모듈 1, 압력각 25°, 12/18/48 치).
// 캐리어는 하우징 안에 V홈 베어링으로 프린트 인 플레이스 — 툴 쪽 면을 베드에 두고 한 번에 출력한다.
// 툴 면: ISO 9409-1-31.5-4 형상 (PCD 31.5, 나사 4개, 파일럿 Ø20). 나사는 M5 출력 암나사.
// 손 구동: J6 모터 뒤에 노브 자리가 없어(J5 모터와 겹침) 툴 플랜지를 손으로 돌린다 (1:5 유성기어는 역구동 가능).
//
// 좌표 = arm.scad 의 R6 프레임: z=0 이 손목 J6 벽 윗면, 하우징 z 0..21, 툴 면 z=21 (J5 축에서 90 mm).
// 접속 규격 RED 는 arm.scad 의 RED_J6 과 같아야 한다 (planetary_build.py 가 확인).
//
// 사용: openscad -D 'PART="housing"' -o housing.stl planetary_j6.scad
//   PART = assembly | section | <부품 이름> | clash | mesh_tight | envelope | bolts | asm_*

PART = "assembly";
THETA = 0;        // 태양기어(모터) 회전각 [deg] — 출력은 THETA/5
BODY = "sun";

$fn = 64;
EPS = 0.01;

/* ---------- 접속 규격 [하우징 지름, 높이, 고정 볼트 수, PCD, 첫 각도] — 볼트는 M5, 벽 쪽에서 하우징 암나사로 ---------- */
RED = [70, 21, 4, 60, 0];
H = RED[1];

/* ---------- 기어 ---------- */
M = 1;  PA = 25;  ZS = 12;  ZP = 18;  ZR = 48;  NP = 3;   // (ZS+ZR)/NP 정수 -> 같은 간격 조립 가능
A = M * (ZS + ZP) / 2;                                   // 중심 거리 15
BL = 0.25;                                               // 기어마다 피치원 이 두께를 줄이는 양 (0.1 -> 0.25: 출력 실측 빡빡함)
GEAR_Z = [0.5, 8.5];  RING_TOP = 8.8;
RATIO = 1 + ZR / ZS;

/* ---------- 캐리어 (출력, 툴 플랜지) ---------- */
CAR_Z = 9;                                  // 캐리어 뒷면
VB = [22.6, 23.9, 22.95, 24.3];             // V홈 베어링 [캐리어 바깥 r, 돌기 끝 r, 하우징 면 r, 홈 바닥 r]
PIN_D = 6;  PLANET_BORE = 6.4;
SHAFT_D = 5;  SHAFT_FLAT = 0.5;  SHAFT_TOP = 16;   // NEMA17 축 (벽 8 + 돌출 24 -> 벽 윗면에서 16)
TOOL_PCD = 31.5;  TOOL_N = 4;  TOOL_PILOT = [20, 3];  TOOL_THREAD = 7;
THREAD_E = 0.2;  THREAD_CLR = 0.35;  M5_PITCH = 0.8;

/* ================= 2D 도구 ================= */
function inv(a) = tan(a) - a * PI / 180;
// 반지름 rho 에서 이 반쪽 각도 [deg] (기초원 안쪽은 반지름 방향 직선)
function half_ang(z, bl, rho) = let(r = M * z / 2, rb = r * cos(PA), a = rho <= rb ? 0 : acos(rb / rho))
    max(0, ((PI * M / 2 - bl) / (2 * r) + inv(PA) - inv(a)) * 180 / PI);
// 인벌류트 외치 기어: 이끝 add·M, 이뿌리 ded·M
module gear2d(z, add = 1, ded = 1.25, bl = BL) {
    r = M * z / 2;  ra = r + add * M;  rf = r - ded * M;
    rs = [for (i = [0:12]) rf - 0.05 + (ra - rf + 0.05) * i / 12];
    union() {
        circle(r = rf, $fn = 4 * z);
        for (k = [0:z - 1]) rotate(360 * k / z) polygon(concat(
            [for (rho = rs) rho * [cos(-half_ang(z, bl, rho)), sin(-half_ang(z, bl, rho))]],
            [for (i = [len(rs) - 1:-1:0]) rs[i] * [cos(half_ang(z, bl, rs[i])), sin(half_ang(z, bl, rs[i]))]]));
    }
}
// 링기어 구멍: 외치 기어 모양으로 깎는다 (구멍의 이 = 링의 이홈). 이끝·이뿌리를 바꾸고, 링 이를 BL 만큼 얇게.
module ring_hole2d() rotate(180 / ZR) gear2d(ZR, add = 1.25, ded = 1.0, bl = -BL);
module d_cut(r, flat) intersection() { circle(r = r); translate([-r - 1, -r - 1]) square([2 * r + 2, r + 1 + flat]); }
module v_inner2d(b, h) polygon([[0, 0], [b[0], 0], [b[0], h / 2 - 2], [b[1], h / 2], [b[0], h / 2 + 2], [b[0], h], [0, h]]);
module v_outer_cut2d(b, h) polygon([[0, -1], [b[2], -1], [b[2], h / 2 - 2.2], [b[3], h / 2], [b[2], h / 2 + 2.2], [b[2], h + 1], [0, h + 1]]);
// 나사 단면 다각형: 원과의 최대 차이(현의 처짐) 0.05 mm 이하가 되는 가장 적은 변 수 (32 상한).
// 비틀림 단수(1회전 16단, 처짐 ~0.05 mm)와 같은 허용치 — 수나사·암나사가 같은 규칙이라 맞물림 틈은 그대로.
// linear_extrude 에 $fn = 0: 전역 $fn 이 비틀림 돌출의 변을 다시 잘게 나누지 않게 한다 (전역 96 이면 삼각형 7배).
// 둘을 합쳐 이전 STL 과 나사 단면 차 최대 0.033 mm (M3) / 0.048 mm (M5), 삼각형 1/6~1/7 (사이트 신청서 파일당 20 MB 대응, 2026-11-27).
function thr_fn(r) = min(32, max(8, ceil(180 / acos(1 - 0.05 / r))));
module thread_rod(d, pitch, len) linear_extrude(height = len, twist = -360 * len / pitch, slices = ceil(len / pitch * 16), convexity = 6, $fn = 0)
    translate([THREAD_E, 0]) circle(d = d - 2 * THREAD_E, $fn = thr_fn(d / 2 - THREAD_E));
function bolt_xy(k) = RED[3] / 2 * [cos(RED[4] + 360 * k / RED[2]), sin(RED[4] + 360 * k / RED[2])];
function planet_xy(k) = A * [cos(360 * k / NP), sin(360 * k / NP)];

/* ================= 부품 ================= */
// 하우징: 링기어 일체 + 캐리어 베어링 홈. 고정 볼트 4개(M5 암나사)는 손목 벽 쪽에서 들어온다.
module housing() difference() {
    cylinder(r = RED[0] / 2, h = H);
    translate([0, 0, -1]) linear_extrude(RING_TOP + 1, convexity = 10) ring_hole2d();
    translate([0, 0, RING_TOP - EPS]) cylinder(r = VB[2], h = H);
    translate([0, 0, CAR_Z]) rotate_extrude($fn = 120) v_outer_cut2d(VB, H - CAR_Z);
    for (k = [0:RED[2] - 1]) translate(concat(bolt_xy(k), -EPS)) thread_rod(5 + THREAD_CLR, M5_PITCH, 9);
}
// 캐리어 = 출력 = 툴 플랜지. 뒷면에 유성기어 핀 3개, 앞면(툴 면)에 ISO 9409-1-31.5-4 형상.
module carrier() difference() {
    union() {
        translate([0, 0, CAR_Z]) rotate_extrude($fn = 120) v_inner2d(VB, H - CAR_Z);
        for (k = [0:NP - 1]) translate(concat(planet_xy(k), GEAR_Z[0])) cylinder(d = PIN_D, h = CAR_Z - GEAR_Z[0] + EPS);
    }
    translate([0, 0, CAR_Z - 1]) cylinder(d = SHAFT_D + 1.4, h = SHAFT_TOP - CAR_Z + 2);         // 모터 축 끝
    translate([0, 0, H - TOOL_PILOT[1]]) cylinder(d = TOOL_PILOT[0], h = 10);                   // 파일럿
    for (k = [0:TOOL_N - 1]) rotate(45 + 360 * k / TOOL_N) translate([TOOL_PCD / 2, 0, H - TOOL_THREAD])
        thread_rod(5 + THREAD_CLR, M5_PITCH, TOOL_THREAD + 1);
}
module sun() difference() {
    translate([0, 0, GEAR_Z[0]]) linear_extrude(GEAR_Z[1] - GEAR_Z[0], convexity = 6) gear2d(ZS);
    translate([0, 0, -1]) linear_extrude(20) rotate(180) d_cut(SHAFT_D / 2 + 0.1, SHAFT_D / 2 - SHAFT_FLAT + 0.1);
}
module planet() difference() {
    translate([0, 0, GEAR_Z[0]]) linear_extrude(GEAR_Z[1] - GEAR_Z[0], convexity = 6) gear2d(ZP);
    translate([0, 0, -1]) cylinder(d = PLANET_BORE, h = 20);
}
module motor_shaft() translate([0, 0, -8]) linear_extrude(SHAFT_TOP + 8) rotate(180) d_cut(SHAFT_D / 2, SHAFT_D / 2 - SHAFT_FLAT);

/* ================= 조립 (태양기어 각도 THETA) ================= */
OUT = THETA * ZS / (ZS + ZR);                                    // 캐리어 = 출력
function planet_rot(k) = let(al = 360 * k / NP + OUT)            // 태양 좌표에서 굴러간 만큼 + 태양 회전
    THETA + 180 / ZP + (al - THETA) * (ZS + ZP) / ZP;
BODIES = ["housing", "carrier", "sun", "planet_0", "planet_1", "planet_2", "motor_shaft"];
module body(n) {
    if (n == "housing") housing();
    else if (n == "carrier") rotate(OUT) carrier();
    else if (n == "sun") rotate(THETA) sun();
    else if (n == "motor_shaft") rotate(THETA) motor_shaft();
    else for (k = [0:NP - 1]) if (n == str("planet_", k))
        rotate(OUT) translate(planet_xy(k)) rotate(planet_rot(k) - OUT) planet();
}
module scene(cut = false) {
    module piece(c) color(c) if (cut) intersection() { children(); translate([-60, 0, -20]) cube([120, 60, 60]); } else children();
    piece("#5a6470") body("housing");
    piece("#7f8fa6") body("carrier");
    piece("#e8a33c") body("sun");
    for (k = [0:NP - 1]) piece("#c9a85a") body(str("planet_", k));
    piece("WhiteSmoke") body("motor_shaft");
}

// arm.scad 조립 장면용: 고정부(하우징) / 출력부(캐리어) / 속(기어)
module asm_fixed() housing();
module asm_output() carrier();
module asm_inside() { sun(); for (k = [0:NP - 1]) translate(planet_xy(k)) rotate(planet_rot(k)) planet(); }

/* 끊는 연결 탭 (2026-11-30): 출력 센터 슬라이서가 STL 을 객체로 나누면 캐리어가 하우징에서 떨어져 따로 출력된다
   (1회차 감속기 부품 5개가 그렇게 나옴). 캐리어는 위를 막아 줄 부품이 없어 '따로 출력해 끼우기'를 쓸 수 없으므로,
   툴 면(= 베드 쪽) 0.6 mm 높이에 폭 0.8 mm 탭 3개로 캐리어와 하우징을 이어 한 덩어리로 만든다.
   출력 후 하우징을 잡고 캐리어(툴 플랜지)를 비틀면 끊어진다 (추정 약 1 N·m). 출력 파일에만 있고 조립·검사 모양에는 없다. */
TAB = [0.8, 0.6];   // 폭, 높이
module break_tabs() for (a = [30, 150, 270]) rotate(a)
    translate([VB[0] - 0.5, -TAB[0] / 2, H - TAB[1]]) cube([VB[2] - VB[0] + 1, TAB[0], TAB[1]]);

/* ================= 출력 방향 ================= */
module print_part(name) {
    if (name == "housing") translate([0, 0, H]) rotate([180, 0, 0]) { housing(); carrier(); break_tabs(); }   // 툴 면이 베드, 캐리어는 프린트 인 플레이스
    else if (name == "sun") translate([0, 0, -GEAR_Z[0]]) sun();
    else if (name == "planet") translate([0, 0, -GEAR_Z[0]]) planet();
    else if (name == "asm_fixed") asm_fixed();
    else if (name == "asm_output") asm_output();
    else if (name == "asm_inside") asm_inside();
}

/* ================= 검사 =================
   clash      : BODY 와 나머지 모든 물체의 교집합 (THETA 각도에서, 0 이어야 함)
   mesh_tight : 태양기어를 BL+0.1 mm 키우면 유성기어와 닿아야 함 (> 0 — 이 사이 틈이 그보다 작다)
   envelope   : 접속 외곽(Ø70 x 21) 밖으로 나간 부피 (0 이어야 함)
   bolts      : 손목 벽 쪽 고정 볼트(M5, 암나사 안쪽 지름)와 기어·캐리어의 교집합 (0 이어야 함) */
module check(name) {
    if (name == "clash") intersection() { body(BODY); union() { for (n = BODIES) if (n != BODY) body(n); } }
    else if (name == "mesh_tight") intersection() {
        rotate(THETA) translate([0, 0, GEAR_Z[0]]) linear_extrude(GEAR_Z[1] - GEAR_Z[0]) offset(delta = BL + 0.1) gear2d(ZS);
        union() for (k = [0:NP - 1]) body(str("planet_", k));
    }
    else if (name == "envelope") difference() {
        union() for (n = BODIES) if (n != "motor_shaft") body(n);
        translate([0, 0, -EPS]) cylinder(r = RED[0] / 2 + 0.05, h = H + 2 * EPS, $fn = 360);
    }
    else if (name == "bolts") intersection() {
        union() for (n = ["carrier", "sun", "planet_0", "planet_1", "planet_2"]) body(n);
        for (k = [0:RED[2] - 1]) translate(concat(bolt_xy(k), -8)) cylinder(d = 5, h = 16);
    }
}

if (PART == "assembly") scene();
else if (PART == "section") scene(true);
else if (PART == "sec2d") projection(cut = true) rotate([90, 0, 0]) body(BODY);   // XZ 단면 (y=0)
else if (PART == "clash" || PART == "mesh_tight" || PART == "envelope" || PART == "bolts") check(PART);
else print_part(PART);
