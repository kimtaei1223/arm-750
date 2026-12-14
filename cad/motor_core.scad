// ARM-750 1:1 작동 모형 — 프린팅 하이브리드 스테퍼 (공통 설계, 기본값 = NEMA23-76)
//
// 실제 하이브리드 스테퍼와 같은 구조로 나눈 부품을 PLA로 출력해 조립한다.
// 전기는 통하지 않지만 축이 프린팅 베어링 위에서 돌고, 뒤 크랭크·노브로 손 구동한다.
// 모터별 파일(nema23_76/56, nema17_60/40/34.scad)이 이 파일을 include 한 뒤 '모터별 값'만 다시 정한다.
//
// 좌표: 모터 축 = Z.  z=0 이 전면 플랜지 면(파일럿은 z<0 으로 돌출), 후면은 z=L.
//   전면 엔드벨 z 0..CAP | 고정자 | 후면 엔드벨 z L-CAP..L
// 외곽(플랜지·파일럿·장착 구멍·축 지름)은 NEMA 규격, 내부 치수는 추정값.
//
// 사용: openscad -D 'PART="stator"' -o stator.stl nema17_40.scad
//   PART = assembly | section | exploded | <부품 이름> | check_*

PART = "section";

/* ================= 모터별 값 (기본 = NEMA23-76) ================= */
W = 56.4;  C = 5;  L = 76;  CAP = 13;              // 플랜지 한 변, 모서리 모따기, 몸체 길이, 엔드벨 두께
PILOT_D = 38.1;  PILOT_H = 1.6;
MOUNT_PITCH = 47.14;  MOUNT_M = 5;  MOUNT_TP = 0.8; // 장착 구멍 간격, 암나사 지름·피치
SHAFT_D = 8;  FLAT = 0.5;  SHAFT_FRONT = 21;  SHAFT_REAR = 25;   // 전체 길이 D컷 (출력 바닥면 겸 회전자 키)
// 회전자·고정자 (추정): 고정자 치 끝 반지름, 공극(출력 공차 때문에 실물 약 0.05 보다 크게), 치 높이·폭
STAT_TIP = 18.0;  AIR_GAP = 0.4;  TOOTH_H = 0.8;  STAT_TOOTH_W = 3.2;
SHOE_OUT = 19.5;  POLE_W = 6;  YOKE_IN = 23.5;     // 극 끝 바깥 반지름, 극 폭, 요크 안쪽 반지름
MAG_T = 3;  HUB_R = 6.0;
COIL_R1 = 19.7;  COIL_R2 = 22.2;  COIL_T = 3.5;  COIL_END = 4;   // 코일 반경 범위, 변 두께, 엔드턴 두께
CAVITY_R1 = 19.0;  CAVITY_R2 = 23.8;  CAVITY_D = 4.5;           // 엔드벨 안 엔드턴 공간
BRG_OD = 22;  BRG_W = 7;  BRG_RA = 6.6;            // 베어링(608 형상): 바깥 지름, 폭, 내륜 바깥 반지름
BOLT_D = 4;  BOLT_PITCH = 0.7;  BOLT_R = 27;  BOLT_ANG = 45;   // 관통 볼트: 지름·피치, 위치 반지름·첫 각도
BOLT_HOLE_STATOR = 4.25;  BOLT_HOLE_REAR = 4.4;
THREAD_Z0 = 4;  HEAD_D = 7;  HEAD_H = 4;  CBORE_D = 7.6;  THREAD_E = 0.2;
CRANK_R = 40;  KNOB_D = 0;                         // 손 구동: 크랭크 반지름(NEMA23) / 노브 지름(NEMA17) / 둘 다 0 = 없음

/* ---- 자세 유지 브레이크 (BRAKE = 1 인 모터만, 기본값 = NEMA23) ----
   실제 로봇 모터의 무여자 작동형(스프링 작동) 브레이크와 같은 구조를 후면 엔드벨 뒤에 붙인다:
     z=L 부터 뒤로  마찰판(기둥 일체) | 디스크(육각 허브에 축 방향으로 뜸) | 아마추어 | 필드 몸체(코일·스프링) | 해제 링
   스프링이 아마추어를 밀어 디스크를 마찰판과 아마추어 사이에 끼운다 (마찰면 2개).
   실물은 코일에 전류를 흘려 아마추어를 당겨 풀지만, 모형은 해제 링을 돌려 해제 볼트 머리를 경사로로 들어 올린다.
   스프링 힘은 뒤쪽 조절 마개로 맞춘다 (PLA 스프링 크리프 보정). */
BRAKE = 0;
BK_FF_T = 4;  BK_DT = 4;  BK_AT = 4;  BK_AG = 1.2;  BK_FBT = 20;  BK_RT = 3;   // 마찰판·디스크·아마추어 두께, 아마추어-몸체 틈, 몸체·링 두께
BK_CLR = 0.3;  BK_RAMP = 1.2;  BK_ROT = 45;  BK_RAMP_A = 28;     // 잠금 때 볼트 머리-링 틈, 경사로 높이, 링 회전각, 경사 구간 각
BK_SCREW = [5, 23, 0];  BK_COL_D = 8.5;  BK_ENGAGE = 8;          // 고정 볼트 [M, 반지름, 첫 각도] x4, 기둥 지름, 후면 엔드벨 암나사 물림
BK_DISC_R = 18;  BK_FACE_R1 = 10;  BK_HUB_AF = 12;               // 디스크 반지름, 마찰면 안쪽 반지름, 허브 육각 맞변
BK_COIL = [7.5, 10.5, 8];                                        // 코일 홈 안·바깥 반지름, 깊이
BK_SPRING_R = 18;  BK_SPRING_A0 = 45;                            // 스프링 4개 위치
BK_SPR = [12, 2.4, 3.0, 3, 1.2];                                 // 스프링 바깥 지름, 소선 반경 폭·축 높이, 유효 감김 수, 감김 사이 틈
BK_PLUG = [14, 1.5, 0.4, 6, 6];                                  // 조절 마개 나사 지름·피치·편심, 길이, 육각 렌치 맞변
BK_PRELOAD = 1.6;                                                // 잠금 상태 스프링 압축량 [mm] (brake_build.py 가 힘·토크 계산)
BK_REL = [5, 14, 0];  BK_BOSS_R = 7;                             // 해제 볼트 [M, 반지름, 첫 각도] x2, 링 중심 보스 반지름

/* ================= 유도값 ================= */
STACK = L - 2 * CAP;
TEETH = 50;  PITCH = 360 / TEETH;   // 7.2° (NEMA17 은 노즐 0.4 용으로 36치 — 모터별 파일)
S_TEETH = 6;                        // 극 하나의 고정자 치 수
COIL_GROOVE = [0.8, 0.3];           // 코일 셸 감긴 전선 홈 간격·폭
ROT_TIP = STAT_TIP - AIR_GAP;
ROT_ROOT = ROT_TIP - TOOTH_H;
ROT_TOOTH_W = PITCH / 2;
TOOTH_ROOT = STAT_TIP + TOOTH_H;
SHOE_SPAN = 40;  POLES = 8;
MAG_D = 0.8 * 2 * STAT_TIP;
ROTOR_END_GAP = 0.5;                // 회전자와 베어링 사이 틈 (허브 보스로 내륜만 접촉)
CUP_L = (STACK - 2 * ROTOR_END_GAP - MAG_T) / 2;
COIL_CLR = 0.25;
BRG_SEAT_CLR = 0.1;  WASHER_T = 1;
WW = [BRG_OD / 2 - 0.2, BRG_OD / 2 - 3, BRG_OD / 2 - 1.6];   // 웨이브 와셔 바깥·안 반지름, 돌기 반지름
THREAD_CLR = 0.35;
THREAD_LEN = CAP - THREAD_Z0 + 1;
BOLT_LEN = L - HEAD_H - THREAD_Z0;
CRANK_GAP = 2;
// 브레이크 축 방향 위치 (잠금 상태)
BK_Z1 = L + BK_FF_T;                       // 마찰판 마찰면 = 디스크 앞면
BK_ZA = BK_Z1 + BK_DT;                     // 아마추어 앞면
BK_ZF0 = BK_ZA + BK_AT + BK_AG;            // 필드 몸체 앞면
BK_ZF1 = BK_ZF0 + BK_FBT;                  // 필드 몸체 뒷면 = 링 아랫면
BK_LIFT = BK_RAMP - BK_CLR;                // 해제 때 아마추어가 들리는 양
function bk_hd(m) = m == 3 ? 5.5 : 8.5;    // fasteners.scad 와 같은 머리 지름·높이, 피치, 편심, 암나사 여유
function bk_hh(m) = m == 3 ? 3 : 5;
function bk_tp(m) = m == 3 ? 0.7 : 0.8;    // M3 피치 0.5 -> 0.7 (노즐 0.4, 2026-11-30)
function bk_e(m)  = m == 3 ? 0.15 : 0.2;
function bk_tc(m) = m == 3 ? 0.3 : 0.35;
BK_LEN = BRAKE ? BK_ZF1 + BK_RT + BK_RAMP + bk_hh(BK_REL[0]) - L : 0;   // 해제 상태 볼트 머리 윗면까지
HD_Z = L + BK_LEN + CRANK_GAP;             // 크랭크·노브 아랫면
BK_SPR_L = BK_SPR[3] * (BK_SPR[2] + BK_SPR[4]) + BK_SPR[2];             // 스프링 자유 길이
BK_PLUG_Z = BK_ZA + BK_AT + BK_SPR_L - BK_PRELOAD;                       // 마개 앞면 (스프링이 닿는 면)
BK_PLUG_REC = BK_ZF1 - BK_PLUG_Z - BK_PLUG[3];                           // 마개가 몸체 뒷면보다 들어간 깊이
BK_SCREW_LEN = BK_ZF1 - 0.3 - bk_hh(BK_SCREW[0]) - (L - BK_ENGAGE);
BK_REL_LEN = BK_ZF1 + BK_RT + BK_CLR - (BK_ZA + 0.8 + 0.7);              // 머리 아랫면 ~ 아마추어 막힌 암나사 바닥 위 0.7
function bk_screw_xy(k) = BK_SCREW[1] * [cos(BK_SCREW[2] + 90 * k), sin(BK_SCREW[2] + 90 * k)];
function bk_rel_a(k) = BK_REL[2] + 180 * k;
function bk_spring_xy(k) = BK_SPRING_R * [cos(BK_SPRING_A0 + 90 * k), sin(BK_SPRING_A0 + 90 * k)];

$fn = 96;
EPS = 0.01;

/* ================= 2D 도구 ================= */
module chamfer_square(w, c) {
    h = w / 2;
    polygon([[-h + c, -h], [h - c, -h], [h, -h + c], [h, h - c],
             [h - c, h], [-h + c, h], [-h, h - c], [-h, -h + c]]);
}

module sector(r1, r2, w, n = 6) {
    polygon(concat(
        [for (i = [0:n]) r2 * [cos(-w / 2 + w * i / n), sin(-w / 2 + w * i / n)]],
        [for (i = [n:-1:0]) r1 * [cos(-w / 2 + w * i / n), sin(-w / 2 + w * i / n)]]));
}

// D컷 축 단면 (평면이 -Y 쪽)
module d_shape(d, flat, clr = 0) {
    offset(delta = clr) intersection() {
        circle(d = d);
        translate([-d, -d / 2 + flat]) square([2 * d, d]);
    }
}

function starts_with(s, pre) = len(s) >= len(pre) && [for (i = [0:len(pre) - 1]) s[i]] == [for (c = pre) c];
function diag(k) = BOLT_R * [cos(BOLT_ANG + 90 * k), sin(BOLT_ANG + 90 * k)];
function mount_pos(k) = MOUNT_PITCH / 2 * [k % 2 == 0 ? 1 : -1, k < 2 ? 1 : -1];

// phase: 치만 돌린다 (D컷 보어는 축과 맞아야 하므로 그대로)
module rotor2d(phase = 0) {
    difference() {
        union() {
            circle(r = ROT_ROOT, $fn = 200);
            for (i = [0:TEETH - 1]) rotate(phase + i * PITCH) sector(ROT_ROOT - 0.05, ROT_TIP, ROT_TOOTH_W, 4);
        }
        d_shape(SHAFT_D, FLAT, 0.05);
    }
}

module stator2d() {
    difference() {
        union() {
            difference() { chamfer_square(W, C); circle(r = YOKE_IN, $fn = 180); }
            for (k = [0:POLES - 1]) rotate(22.5 + 45 * k) {
                translate([SHOE_OUT - 0.05, -POLE_W / 2]) square([YOKE_IN - SHOE_OUT + 0.6, POLE_W]);
                sector(TOOTH_ROOT - 0.05, SHOE_OUT, SHOE_SPAN, 16);
                for (i = [0:S_TEETH - 1]) rotate((i - (S_TEETH - 1) / 2) * PITCH) sector(STAT_TIP, TOOTH_ROOT, STAT_TOOTH_W, 4);
            }
        }
        for (k = [0:3]) translate(diag(k)) circle(d = BOLT_HOLE_STATOR, $fn = 32);
    }
}

// 한 줄 나사(편심 원을 비틀어 돌출) — 수나사·암나사 모두 같은 위상으로 만든다
// 나사 단면 다각형: 원과의 최대 차이(현의 처짐) 0.05 mm 이하가 되는 가장 적은 변 수 (32 상한).
// 비틀림 단수(1회전 16단, 처짐 ~0.05 mm)와 같은 허용치 — 수나사·암나사가 같은 규칙이라 맞물림 틈은 그대로.
// linear_extrude 에 $fn = 0: 전역 $fn 이 비틀림 돌출의 변을 다시 잘게 나누지 않게 한다 (전역 96 이면 삼각형 7배).
// 둘을 합쳐 이전 STL 과 나사 단면 차 최대 0.033 mm (M3) / 0.048 mm (M5), 삼각형 1/6~1/7 (사이트 신청서 파일당 20 MB 대응, 2026-11-27).
function thr_fn(r) = min(32, max(8, ceil(180 / acos(1 - 0.05 / r))));
module thread_rod(d, pitch, len) {
    linear_extrude(height = len, twist = -360 * len / pitch, slices = ceil(len / pitch * 16), convexity = 6, $fn = 0)
        translate([THREAD_E, 0]) circle(d = d - 2 * THREAD_E, $fn = thr_fn(d / 2 - THREAD_E));
}
module thread_rod_e(d, pitch, len, e) {   // 편심을 따로 주는 같은 나사 (볼트·마개는 fasteners.scad 규격)
    linear_extrude(height = len, twist = -360 * len / pitch, slices = ceil(len / pitch * 16), convexity = 6, $fn = 0)
        translate([e, 0]) circle(d = d - 2 * e, $fn = thr_fn(d / 2 - e));
}

/* ================= 부품 ================= */
module front_bell() {
    difference() {
        union() {
            linear_extrude(CAP) chamfer_square(W, C);
            translate([0, 0, -PILOT_H]) cylinder(d = PILOT_D, h = PILOT_H + EPS);
        }
        translate([0, 0, -PILOT_H - 1]) cylinder(r = SHAFT_D / 2 + 0.6, h = CAP + 5);
        translate([0, 0, CAP - BRG_W]) cylinder(r = BRG_OD / 2 + BRG_SEAT_CLR, h = BRG_W + 1);
        translate([0, 0, CAP - CAVITY_D]) difference() {
            cylinder(r = CAVITY_R2, h = CAVITY_D + 1, $fn = 120);
            translate([0, 0, -1]) cylinder(r = CAVITY_R1, h = CAVITY_D + 3, $fn = 120);
        }
        // 장착 구멍 = M5 암나사: 팔 쪽 볼트가 감속기 쪽에서 벽을 지나 여기로 물린다 (arm.scad 접속 규칙)
        for (k = [0:3]) translate(concat(mount_pos(k), -PILOT_H - 1)) thread_rod(MOUNT_M + THREAD_CLR, MOUNT_TP, CAP + PILOT_H + 2);
        for (k = [0:3]) translate(concat(diag(k), THREAD_Z0)) {
            thread_rod(BOLT_D + THREAD_CLR, BOLT_PITCH, CAP - THREAD_Z0 + 1);
            translate([0, 0, CAP - THREAD_Z0 - 0.6]) cylinder(d1 = BOLT_D, d2 = BOLT_D + 1.4, h = 0.6 + EPS, $fn = 32);
        }
    }
}

module rear_bell() {
    z0 = CAP + STACK;
    difference() {
        union() {
            translate([0, 0, z0]) linear_extrude(CAP) chamfer_square(W, C);
            // 커넥터 하우징 (JST 6핀 형상)
            translate([W / 2 - 1, -8, z0 + 3]) cube([7, 16, 7]);
        }
        translate([0, 0, z0 - 1]) cylinder(r = SHAFT_D / 2 + 0.6, h = CAP + 2);
        translate([0, 0, z0 - 1]) cylinder(r = BRG_OD / 2 + BRG_SEAT_CLR, h = BRG_W + WASHER_T + 1);
        translate([0, 0, z0 - 1]) difference() {
            cylinder(r = CAVITY_R2, h = CAVITY_D + 1, $fn = 120);
            translate([0, 0, -1]) cylinder(r = CAVITY_R1, h = CAVITY_D + 3, $fn = 120);
        }
        for (k = [0:3]) translate(concat(diag(k), z0 - 1)) {
            cylinder(d = BOLT_HOLE_REAR, h = CAP + 2, $fn = 32);
            translate([0, 0, CAP + 1 - HEAD_H]) cylinder(d = CBORE_D, h = HEAD_H + 1, $fn = 48);
        }
        translate([W / 2 + 1, -7, z0 + 4]) cube([6, 14, 5]);           // 커넥터 소켓 구멍
        if (BRAKE) for (k = [0:3]) translate(concat(bk_screw_xy(k), L - BK_ENGAGE - 0.5))   // 브레이크 고정 볼트 암나사
            thread_rod_e(BK_SCREW[0] + bk_tc(BK_SCREW[0]), bk_tp(BK_SCREW[0]), BK_ENGAGE + 1.5, bk_e(BK_SCREW[0]));
    }
}

module stator() {
    translate([0, 0, CAP]) difference() {
        linear_extrude(STACK, convexity = 10) stator2d();
        // 적층 강판 무늬 (실물 0.5 mm 간격 -> 1 mm 간격으로 단순화)
        for (z = [1:1:STACK - 1]) translate([0, 0, z - 0.2]) linear_extrude(0.4) difference() {
            chamfer_square(W + 1, C);
            offset(delta = -0.25) chamfer_square(W, C);
        }
    }
}

// 컵 A: 치 위상 0, 허브 보스 아래(앞) / 컵 B: 치 위상 3.6°(반 피치), 허브 보스 위(뒤)
module rotor_cup(boss_up = true, phase = 0) {
    linear_extrude(CUP_L, convexity = 10) rotor2d(phase);
    translate([0, 0, boss_up ? CUP_L - EPS : -ROTOR_END_GAP])
        linear_extrude(ROTOR_END_GAP + EPS) difference() { circle(r = HUB_R); d_shape(SHAFT_D, FLAT, 0.05); }
}

module magnet() {
    linear_extrude(MAG_T) difference() { circle(d = MAG_D); d_shape(SHAFT_D, FLAT, 0.05); }
}

module rotor_assembled() {
    z0 = CAP + ROTOR_END_GAP;
    color("SlateGray") translate([0, 0, z0]) rotor_cup(false);
    color("DarkRed") translate([0, 0, z0 + CUP_L]) magnet();
    color("SlateGray") translate([0, 0, z0 + CUP_L + MAG_T]) rotor_cup(true, PITCH / 2);
}

module shaft() {
    translate([0, 0, -SHAFT_FRONT]) linear_extrude(SHAFT_FRONT + L + BK_LEN + SHAFT_REAR) d_shape(SHAFT_D, FLAT);
}

// 608/625 형상: 내륜 V 돌기 / 외륜 V 홈, 반경 틈 0.35 — 한 번에 출력되고 빠지지 않는다
function brg_inner(ri) = let(h = BRG_W) [[ri, 0], [BRG_RA, 0], [BRG_RA, h / 2 - 2], [BRG_RA + 1.3, h / 2], [BRG_RA, h / 2 + 2], [BRG_RA, h], [ri, h]];
function brg_outer() = let(h = BRG_W, a = BRG_RA + 0.35) [[a, 0], [BRG_OD / 2, 0], [BRG_OD / 2, h], [a, h], [a, h / 2 + 2.2], [BRG_RA + 1.7, h / 2], [a, h / 2 - 2.2]];
module bearing() {
    inner = brg_inner(SHAFT_D / 2 + 0.5);
    outer = brg_outer();
    difference() {
        rotate_extrude($fn = 96) polygon(inner);
        translate([0, 0, -1]) linear_extrude(BRG_W + 2) d_shape(SHAFT_D, FLAT, 0.1);
    }
    rotate_extrude($fn = 96) polygon(outer);
}

// 끊는 연결 탭 (2026-11-30): 출력 센터 슬라이서가 STL 을 객체로 나누면 내륜·외륜이 따로 떨어져 출력된다
// (1회차 감속기 부품 5개가 그렇게 나옴). 바닥(베드) 0.6 mm 높이에 폭 0.8 mm 탭 3개로 이어 한 덩어리로 만든다.
// 출력 후 축 D자 구멍에 축이나 육각 렌치를 끼워 비틀면 끊어진다. 출력 파일에만 있고 조립·검사 모양에는 없다.
module bearing_tabs() for (a = [30, 150, 270]) rotate(a) translate([BRG_RA - 0.5, -0.4, 0]) cube([0.35 + 1.0, 0.8, 0.6]);

module wave_washer() {
    difference() { cylinder(r = WW[0], h = 0.6); translate([0, 0, -1]) cylinder(r = WW[1], h = 3); }
    for (a = [0:120:240]) rotate(a) translate([WW[2], 0, 0.6 - EPS]) scale([2.4, 1, 0.65]) sphere(r = 0.6, $fn = 16);
}

// 권선 코일 셸 반쪽 (극 1개, 극 축 = +X). 앞쪽 반쪽은 앞에서, 뒤쪽 반쪽은 뒤에서 축 방향으로 끼운다.
module coil_half(front = true) {
    // 변(슬롯 안)이 엔드턴 쪽으로 EPS 만큼 겹쳐 한 덩어리가 된다 — 엔드턴은 고정자 밖에만 있다
    zs = front ? [CAP - EPS, CAP + STACK / 2 - 0.1] : [CAP + STACK / 2 + 0.1, CAP + STACK + EPS];
    zt = front ? [CAP - COIL_END, CAP] : [CAP + STACK, CAP + STACK + COIL_END];
    y_in = POLE_W / 2 + COIL_CLR;
    for (s = [-1, 1]) translate([COIL_R1, s > 0 ? y_in : -(y_in + COIL_T), zs[0]])
        cube([COIL_R2 - COIL_R1, COIL_T, zs[1] - zs[0]]);
    translate([COIL_R1, -(y_in + COIL_T), zt[0]]) difference() {
        cube([COIL_R2 - COIL_R1, 2 * (y_in + COIL_T), zt[1] - zt[0]]);
        // 감긴 전선 느낌의 홈
        for (y = [COIL_GROOVE[0]:COIL_GROOVE[0]:2 * (y_in + COIL_T) - 0.4]) translate([COIL_R2 - COIL_R1 - 0.3, y - COIL_GROOVE[1] / 2, -1]) cube([1, COIL_GROOVE[1], 10]);
    }
}

module coils(front = true) {
    for (k = [0:POLES - 1]) rotate(22.5 + 45 * k) coil_half(front);
}

module bolt() {   // 로컬: 나사 끝 z=0, 머리 위 (조립 위치 z=THREAD_Z0)
    thread_rod(BOLT_D, BOLT_PITCH, THREAD_LEN);
    translate([0, 0, THREAD_LEN - EPS]) cylinder(d = BOLT_D - 0.1, h = BOLT_LEN - THREAD_LEN + EPS, $fn = 32);
    // 몸통-머리 이음 (몸통 지름, 머리 아랫면 위아래 3·EPS): 맞닿기만 하면 슬라이서가 두 조각으로 나눈다. 머리 위치는 그대로
    translate([0, 0, BOLT_LEN - 3 * EPS]) cylinder(d = BOLT_D - 0.1, h = 6 * EPS, $fn = 32);
    translate([0, 0, BOLT_LEN]) difference() {
        cylinder(d = HEAD_D, h = HEAD_H, $fn = 48);
        // 육각 홈: 머리 높이의 60 % 까지만 (NEMA17 머리 2.5 mm 에 깊이 2.5 홈이면 머리가 몸통과 떨어진 고리가 됐다)
        sock = min(2.5, 0.6 * HEAD_H);
        translate([0, 0, HEAD_H - sock]) cylinder(d = (BOLT_D >= 4 ? 3 : 2) / cos(30), h = sock + 1, $fn = 6);
    }
}

module knob() {    // NEMA17 손 구동 노브, 로컬: 아랫면 z=0
    difference() {
        union() { cylinder(d = 12, h = 10); cylinder(d = KNOB_D, h = 6); }
        for (k = [0:11]) rotate(30 * k) translate([KNOB_D / 2 + 1, 0, -1]) cylinder(d = 4, h = 8, $fn = 16);
        translate([0, 0, -1]) linear_extrude(12) d_shape(SHAFT_D, FLAT, 0.1);
    }
}
module hand_drive() { if (CRANK_R > 0) crank(); else if (KNOB_D > 0) knob(); }

module crank() {   // 로컬: 허브 아래면 z=0
    difference() {
        union() {
            cylinder(d = 22, h = 12);
            hull() { cylinder(d = 16, h = 6); translate([CRANK_R, 0, 0]) cylinder(d = 16, h = 6); }
            translate([CRANK_R, 0, 0]) cylinder(d = 12, h = 30);
        }
        translate([0, 0, -1]) linear_extrude(14) d_shape(SHAFT_D, FLAT, 0.1);
    }
}

/* ================= 자세 유지 브레이크 (BRAKE = 1) =================
   부품 로컬 좌표는 출력 방향과 같고, bk_body() 가 모터 좌표(잠금 0 / 해제 1 상태)에 놓는다. */
BK_HUB_L = BK_ZF0 - 0.3 - (L + 0.3);

module bk_flange() {   // 마찰판: 앞면 z=0, 뒷면(마찰면) z=BK_FF_T, 기둥이 필드 몸체 앞면까지
    difference() {
        union() {
            linear_extrude(BK_FF_T) chamfer_square(W, C);
            for (k = [0:3]) translate(bk_screw_xy(k)) cylinder(d = BK_COL_D, h = BK_ZF0 - L, $fn = 48);
        }
        translate([0, 0, -1]) cylinder(r = BK_FACE_R1, h = BK_FF_T + 2);
        for (k = [0:3]) translate(concat(bk_screw_xy(k), -1)) cylinder(d = BK_SCREW[0] + 0.5, h = BK_ZF0 - L + 2, $fn = 24);
    }
}
module bk_disc() difference() {   // 브레이크 디스크: 양면이 마찰면, 육각 허브 위에서 축 방향으로 뜬다
    cylinder(r = BK_DISC_R, h = BK_DT);
    translate([0, 0, -1]) cylinder(d = (BK_HUB_AF + 0.3) / cos(30), h = BK_DT + 2, $fn = 6);
}
module bk_hub() difference() {    // 허브: 축 D컷에 끼움, 앞뒤로 후면 엔드벨·필드 몸체에 막혀 빠지지 않는다
    cylinder(d = BK_HUB_AF / cos(30), h = BK_HUB_L, $fn = 6);
    translate([0, 0, -1]) linear_extrude(BK_HUB_L + 2) d_shape(SHAFT_D, FLAT, 0.1);
}
module bk_armature() difference() {   // 아마추어: 앞면(마찰면) z=0. 기둥에 안내되어 돌지 않고 축 방향으로만 움직인다
    linear_extrude(BK_AT) chamfer_square(W - 2, C);
    translate([0, 0, -1]) cylinder(r = BK_FACE_R1, h = BK_AT + 2);
    for (k = [0:3]) translate(concat(bk_screw_xy(k), -1)) cylinder(d = BK_COL_D + 0.8, h = BK_AT + 2, $fn = 48);
    for (k = [0:1]) rotate(bk_rel_a(k)) translate([BK_REL[1], 0, 0.8])   // 해제 볼트 막힌 암나사 (마찰면 쪽 0.8 막힘)
        thread_rod_e(BK_REL[0] + bk_tc(BK_REL[0]), bk_tp(BK_REL[0]), BK_AT, bk_e(BK_REL[0]));
}
module bk_coil() {   // 전자석 코일 형상 (모형은 전기 없음): 앞면에서 0.5 들어가 아마추어에 닿지 않는다
    h = BK_COIL[2] - 0.5;
    difference() {
        cylinder(r = BK_COIL[1] - 0.15, h = h);
        translate([0, 0, -1]) cylinder(r = BK_COIL[0] + 0.15, h = h + 2);
        for (z = [0.8:0.8:h - 0.4]) translate([0, 0, z - 0.15]) difference() {   // 감긴 전선 무늬
            cylinder(r = BK_COIL[1], h = 0.3); translate([0, 0, -1]) cylinder(r = BK_COIL[1] - 0.45, h = 3);
        }
    }
}
module bk_field() {   // 필드 몸체: 앞면 z=0. 코일 홈·스프링 자리(앞), 조절 마개 암나사·볼트 카운터보어(뒤), 링 중심 보스
    t = BK_FBT;
    pz = BK_PLUG_Z - BK_ZF0;
    difference() {
        union() {
            linear_extrude(t) chamfer_square(W, C);
            translate([0, 0, t - EPS]) cylinder(r = BK_BOSS_R, h = BK_RT - 0.3 + EPS);
        }
        translate([0, 0, -1]) cylinder(r = SHAFT_D / 2 + 0.6, h = t + BK_RT + 2);
        translate([0, 0, -1]) difference() {
            cylinder(r = BK_COIL[1], h = BK_COIL[2] + 1, $fn = 120);
            translate([0, 0, -1]) cylinder(r = BK_COIL[0], h = BK_COIL[2] + 3, $fn = 120);
        }
        for (k = [0:3]) translate(bk_spring_xy(k)) {
            translate([0, 0, -1]) cylinder(d = BK_SPR[0] + 0.6, h = pz + 1, $fn = 64);
            translate([0, 0, pz - 2 * BK_PLUG[1]])   // 마개와 나사 위상이 맞도록 마개 앞면보다 정확히 2 피치 아래에서 시작
                thread_rod_e(BK_PLUG[0] + 0.35, BK_PLUG[1], t - pz + 2 * BK_PLUG[1] + 1, BK_PLUG[2]);
        }
        for (k = [0:3]) translate(bk_screw_xy(k)) {
            translate([0, 0, -1]) cylinder(d = BK_SCREW[0] + 0.5, h = t + 2, $fn = 24);
            translate([0, 0, t - bk_hh(BK_SCREW[0]) - 0.3]) cylinder(d = bk_hd(BK_SCREW[0]) + 0.6, h = 10, $fn = 32);
        }
        for (k = [0:1]) rotate(bk_rel_a(k)) translate([BK_REL[1], 0, -1]) cylinder(d = BK_REL[0] + 0.8, h = t + 2, $fn = 24);
    }
}
module bk_plug() difference() {   // 조절 마개: 아랫면이 스프링 자리, 위에 육각 렌치 홈
    thread_rod_e(BK_PLUG[0], BK_PLUG[1], BK_PLUG[3], BK_PLUG[2]);
    translate([0, 0, 1.5]) cylinder(d = BK_PLUG[4] / cos(30), h = BK_PLUG[3], $fn = 6);
}
// 압축 스프링 (자유 길이, 사각 소선): 나선 + 양 끝 평평한 고리 (연마한 닫힌 끝 형상)
module bk_spring() {
    r1 = BK_SPR[0] / 2 - BK_SPR[1];  r2 = BK_SPR[0] / 2;  bz = BK_SPR[2];  n = BK_SPR[3];
    p = bz + BK_SPR[4];  N = ceil(48 * n);
    pts = [for (i = [0:N]) let(a = 360 * n * i / N, z = p * n * i / N)
           for (c = [[r1, 0], [r2, 0], [r2, bz], [r1, bz]]) [c[0] * cos(a), c[0] * sin(a), z + c[1]]];
    faces = concat([[3, 2, 1, 0]], [[4 * N, 4 * N + 1, 4 * N + 2, 4 * N + 3]],
                   [for (i = [0:N - 1]) for (e = [[0, 1], [1, 2], [2, 3], [3, 0]])
                        [4 * i + e[1], 4 * (i + 1) + e[1], 4 * (i + 1) + e[0], 4 * i + e[0]]]);
    polyhedron(pts, faces, convexity = 10);
    for (z = [0, BK_SPR_L - bz / 2]) translate([0, 0, z]) difference() {
        cylinder(r = r2, h = bz / 2, $fn = 48); translate([0, 0, -1]) cylinder(r = r1, h = bz + 2, $fn = 48);
    }
}
// 해제 링: 아랫면 z=0. 위에 해제 볼트마다 경사로(잠금 쪽 낮음 -> 해제 쪽 높음)와 원호 홈
function bk_hw() = asin(bk_hd(BK_REL[0]) / 2 / BK_REL[1]);   // 볼트 머리가 덮는 반각
module bk_ramp(beta) {
    r1 = BK_REL[1] - bk_hd(BK_REL[0]) / 2 - 0.5;  r2 = BK_REL[1] + bk_hd(BK_REL[0]) / 2 + 0.5;
    a0 = beta - BK_ROT - bk_hw() - 4;  ar = beta - bk_hw() - BK_RAMP_A;  a1 = beta - bk_hw();
    prof = concat([for (a = [a0:2:ar]) [a, BK_RAMP]], [[ar, BK_RAMP]],
                  [for (i = [1:14]) [ar + (a1 - ar) * i / 14, max(0.05, BK_RAMP * (1 - i / 14))]]);
    n = len(prof);
    pts = [for (q = prof) for (c = [[r1, 0], [r2, 0], [r2, 1], [r1, 1]]) [c[0] * cos(q[0]), c[0] * sin(q[0]), c[1] * q[1]]];
    faces = concat([[3, 2, 1, 0]], [[4 * (n - 1), 4 * (n - 1) + 1, 4 * (n - 1) + 2, 4 * (n - 1) + 3]],
                   [for (i = [0:n - 2]) for (e = [[0, 1], [1, 2], [2, 3], [3, 0]])
                        [4 * i + e[1], 4 * (i + 1) + e[1], 4 * (i + 1) + e[0], 4 * i + e[0]]]);
    polyhedron(pts, faces, convexity = 4);
}
module bk_ring() {
    w = BK_REL[0] + 0.6;
    difference() {
        union() {
            difference() {
                cylinder(r = W / 2 - 1, h = BK_RT, $fn = 120);
                translate([0, 0, -1]) cylinder(r = BK_BOSS_R + 0.25, h = BK_RT + 2);
                for (k = [0:35]) rotate(10 * k) translate([W / 2 - 1 + 0.5, 0, -1]) cylinder(d = 2.4, h = BK_RT + 2, $fn = 12);   // 손잡이 홈
            }
            for (k = [0:1]) translate([0, 0, BK_RT - EPS]) bk_ramp(bk_rel_a(k));
        }
        for (k = [0:1]) {   // 해제 볼트가 지나는 원호 홈 (양 끝이 잠금·해제 멈춤)
            b = bk_rel_a(k);
            rotate(b - BK_ROT) rotate_extrude(angle = BK_ROT, $fn = 120) translate([BK_REL[1] - w / 2, -1]) square([w, BK_RT + BK_RAMP + 2]);
            for (a = [b, b - BK_ROT]) rotate(a) translate([BK_REL[1], 0, -1]) cylinder(d = w, h = BK_RT + BK_RAMP + 2, $fn = 24);
        }
        rotate(bk_rel_a(0) + 90) translate([W / 2 - 4, 0, BK_RT - 0.6]) cylinder(d = 2, h = 1, $fn = 3);   // 방향 표시 ▲
    }
}
module bk_bolt_model(m, len) {   // 체결 볼트 형상 (검사용: 나사산 대신 암나사 최소 지름보다 가는 봉)
    cylinder(d = bk_hd(m), h = bk_hh(m), $fn = 32);
    translate([0, 0, -len]) cylinder(d = m - 4 * bk_e(m) - 0.1, h = len + EPS, $fn = 24);
}

// 모터 좌표에 놓인 브레이크 부품. state 0 = 잠금, 1 = 해제
module bk_body(name, state = 0) {
    lift = state * BK_LIFT;
    if (name == "bk_flange") translate([0, 0, L]) bk_flange();
    else if (name == "bk_disc") translate([0, 0, BK_Z1 + lift / 2]) bk_disc();
    else if (name == "bk_hub") translate([0, 0, L + 0.3]) bk_hub();
    else if (name == "bk_armature") translate([0, 0, BK_ZA + lift]) bk_armature();
    else if (name == "bk_coil") translate([0, 0, BK_ZF0 + 0.5]) bk_coil();
    else if (name == "bk_field") translate([0, 0, BK_ZF0]) bk_field();
    else if (name == "bk_plugs") for (k = [0:3]) translate(concat(bk_spring_xy(k), BK_PLUG_Z)) bk_plug();
    else if (name == "bk_springs") for (k = [0:3]) translate(concat(bk_spring_xy(k), BK_ZA + BK_AT + lift))
        scale([1, 1, (BK_PLUG_Z - BK_ZA - BK_AT - lift) / BK_SPR_L]) bk_spring();
    else if (name == "bk_ring") translate([0, 0, BK_ZF1]) rotate(state * BK_ROT) bk_ring();
    else if (name == "bk_rel_bolts") for (k = [0:1]) rotate(bk_rel_a(k))
        translate([BK_REL[1], 0, BK_ZF1 + BK_RT + BK_CLR + lift]) bk_bolt_model(BK_REL[0], BK_REL_LEN);
    else if (name == "bk_screws") for (k = [0:3]) translate(concat(bk_screw_xy(k), BK_ZF1 - 0.3 - bk_hh(BK_SCREW[0])))
        bk_bolt_model(BK_SCREW[0], BK_SCREW_LEN);
    else if (name == "rear_bell") rear_bell();
    else if (name == "shaft") shaft();
}
BK_BODIES = ["bk_flange", "bk_disc", "bk_hub", "bk_armature", "bk_coil", "bk_field", "bk_plugs", "bk_springs",
             "bk_ring", "bk_rel_bolts", "bk_screws", "rear_bell", "shaft"];
BK_COLORS = ["Silver", "#6b4f3a", "#9aa0a6", "#bfc3c7", "#b87333", "#3c4046", "#9aa0a6", "#d8c070",
             "#e07b39", "#4a4a4a", "#4a4a4a"];
module brake_assembly(state = 0, e = 0) {
    for (i = [0:10]) color(BK_COLORS[i]) translate([i == 2 ? 95 * e : 0, 0, (85 + 12 * i) * e]) bk_body(BK_BODIES[i], state);
}

/* ================= 조립 ================= */
module assembly(explode = 0) {
    e = explode;
    color("Silver") translate([0, 0, -70 * e]) front_bell();
    color("#d9d9d9") translate([0, 0, CAP - BRG_W - 50 * e]) bearing();
    color("#b87333") translate([0, 0, -28 * e]) coils(true);
    color("DimGray") stator();
    color("#b87333") translate([0, 0, 28 * e]) coils(false);
    translate([95 * e, 0, 0]) { rotor_assembled(); color("WhiteSmoke") shaft(); }
    color("#d9d9d9") translate([0, 0, CAP + STACK + 50 * e]) bearing();
    color("Khaki") translate([0, 0, CAP + STACK + BRG_W + 55 * e]) wave_washer();
    color("Silver") translate([0, 0, 70 * e]) rear_bell();
    for (k = [0:3]) color("#4a4a4a") translate(concat(diag(k), THREAD_Z0 + 110 * e)) bolt();
    if (BRAKE) brake_assembly(0, e);
    color("Orange") translate([95 * e, 0, HD_Z + (BRAKE ? 190 : 70) * e]) hand_drive();
}

/* ================= 출력용 (출력 방향으로 놓음) ================= */
module print_part(name) {
    if (name == "front_bell") translate([0, 0, PILOT_H]) front_bell();
    else if (name == "rear_bell") translate([0, 0, L]) rotate([180, 0, 0]) rear_bell();
    else if (name == "stator") translate([0, 0, -CAP]) stator();
    else if (name == "rotor_cup_a") translate([0, 0, CUP_L]) rotate([180, 0, 0]) rotor_cup(false);
    else if (name == "rotor_cup_b") rotor_cup(true, PITCH / 2);
    else if (name == "magnet") magnet();
    else if (name == "shaft") translate([0, 0, SHAFT_D / 2 - FLAT]) rotate([90, 0, 0]) shaft();
    else if (name == "bearing") { bearing(); bearing_tabs(); }   // 출력 파일: 내륜·외륜을 끊는 탭으로 이어 한 덩어리
    else if (name == "wave_washer") wave_washer();
    else if (name == "coil_front") translate([0, 0, -(CAP - COIL_END)]) coil_half(true);
    else if (name == "coil_rear") translate([0, 0, CAP + STACK + COIL_END]) rotate([180, 0, 0]) coil_half(false);
    else if (name == "bolt") translate([0, 0, BOLT_LEN + HEAD_H]) rotate([180, 0, 0]) bolt();
    else if (name == "crank") crank();
    else if (name == "knob") knob();
    else if (name == "bk_flange") bk_flange();
    else if (name == "bk_disc") bk_disc();
    else if (name == "bk_hub") bk_hub();
    else if (name == "bk_armature") bk_armature();
    else if (name == "bk_coil") bk_coil();
    else if (name == "bk_field") bk_field();
    else if (name == "bk_plug") bk_plug();
    else if (name == "bk_spring") bk_spring();
    else if (name == "bk_ring") bk_ring();
}

/* ================= 간섭 검사 (결과가 비어 있어야 정상) ================= */
module check(name) {
    if (name == "check_air_gap")   // 회전자를 공극-0.05 mm 키워도 고정자와 겹치지 않는가 (치 위상 두 가지)
        for (ph = [0, PITCH / 2]) linear_extrude(1) intersection() { offset(delta = AIR_GAP - 0.05) rotor2d(ph); stator2d(); }
    else if (name == "check_rotor_stator") intersection() { rotor_assembled(); stator(); }
    else if (name == "check_coil_coil") for (f = [true, false]) intersection() {   // 이웃한 극의 코일끼리
        rotate(22.5) coil_half(f); rotate(67.5) coil_half(f);
    }
    else if (name == "check_coil_stator") intersection() { union() { coils(true); coils(false); } stator(); }
    else if (name == "check_coil_bells") intersection() { union() { coils(true); coils(false); } union() { front_bell(); rear_bell(); } }
    else if (name == "check_coil_rotor") intersection() { union() { coils(true); coils(false); } rotor_assembled(); }
    else if (name == "check_bolt_parts") intersection() {
        for (k = [0:3]) translate(concat(diag(k), THREAD_Z0)) bolt();
        union() { front_bell(); stator(); rear_bell(); }
    }
    else if (name == "check_shaft_parts") intersection() {
        shaft();
        union() { rotor_assembled(); front_bell(); rear_bell(); stator();
                  translate([0, 0, CAP - BRG_W]) bearing(); translate([0, 0, CAP + STACK]) bearing(); }
    }
    else if (name == "check_bearing_rings") intersection() {   // 내륜과 외륜이 닿지 않는가
        rotate_extrude($fn = 96) polygon(brg_inner(SHAFT_D / 2 + 0.5));
        rotate_extrude($fn = 96) polygon(brg_outer());
    }
    else if (name == "check_bearing_seats") intersection() {
        union() { translate([0, 0, CAP - BRG_W]) bearing(); translate([0, 0, CAP + STACK]) bearing();
                  translate([0, 0, CAP + STACK + BRG_W]) wave_washer(); }
        union() { front_bell(); rear_bell(); }
    }
    else if (name == "check_crank_rear") intersection() { translate([0, 0, HD_Z]) hand_drive(); union() { rear_bell(); if (BRAKE) brake_assembly(1); } }
}

/* ================= 브레이크 검사 =================
   bk_clash: BK_BODY 하나 vs 나머지 브레이크 부품·후면 엔드벨·축 (BK_STATE 0 잠금 / 1 해제) — 비어 있어야 정상
   bk_seat_*: 맞닿아 힘을 전하는 면을 0.1 mm 밀어 넣었을 때 겹침 — 0 보다 커야 정상 */
BK_BODY = "bk_disc";  BK_STATE = 0;
module bk_cut() intersection() { children(); translate([-100, 0, L - 15]) cube([200, 100, 200]); }   // 그림용 반단면
module bk_check(name) {
    if (name == "bk_clash") intersection() {
        bk_body(BK_BODY, BK_STATE);
        union() { for (b = BK_BODIES) if (b != BK_BODY) bk_body(b, BK_STATE); }
    }
    else if (name == "bk_seat_arm_disc") intersection() { translate([0, 0, -0.1]) bk_body("bk_armature", 0); bk_body("bk_disc", 0); }
    else if (name == "bk_seat_disc_flange") intersection() { translate([0, 0, -0.1]) bk_body("bk_disc", 0); bk_body("bk_flange", 0); }
    else if (name == "bk_seat_spring_arm") intersection() { translate([0, 0, -0.1]) bk_body("bk_springs", 0); bk_body("bk_armature", 0); }
    else if (name == "bk_seat_spring_plug") intersection() { translate([0, 0, 0.1]) bk_body("bk_springs", 0); bk_body("bk_plugs", 0); }
    else if (name == "bk_seat_ring_field") intersection() { translate([0, 0, -0.1]) bk_body("bk_ring", 0); bk_body("bk_field", 0); }
    else if (name == "bk_seat_head_ramp") intersection() { translate([0, 0, -0.1]) bk_body("bk_rel_bolts", 1); bk_body("bk_ring", 1); }
}

if (PART == "assembly") assembly(0);
else if (PART == "brake_schedule") {
    echo("BKBOLT", "브레이크 고정", BK_SCREW[0], BK_SCREW_LEN, 4);
    echo("BKBOLT", "브레이크 해제", BK_REL[0], BK_REL_LEN, 2);
    echo("BKINFO", BK_LEN, BK_PLUG_REC, BK_SPR_L, BK_PLUG_Z - BK_ZA - BK_AT, BK_LIFT, HD_Z);
    cube(1);
}
else if (PART == "brake_section") {   // 그림: 반단면 (BK_STATE 0 잠금 / 1 해제) — 후면 엔드벨부터 손잡이까지, 부품마다 색
    for (i = [0:10]) color(BK_COLORS[i]) bk_cut() bk_body(BK_BODIES[i], BK_STATE);
    color("Silver") bk_cut() rear_bell();
    color("WhiteSmoke") bk_cut() shaft();
    color("Orange") bk_cut() translate([0, 0, HD_Z]) hand_drive();
}
else if (PART == "brake_exploded") {
    brake_assembly(0, 1);
    color("Silver") rear_bell();
}
else if (PART == "bk_clash" || starts_with(PART, "bk_seat_")) bk_check(PART);
else if (PART == "exploded") assembly(1);
else if (PART == "section") intersection() { assembly(0); translate([-100, 0, -50]) cube([200, 100, 200]); }
else if (len(PART) > 6 && PART[0] == "c" && PART[1] == "h" && PART[2] == "e") check(PART);
else print_part(PART);
