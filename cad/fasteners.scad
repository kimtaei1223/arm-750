// ARM-750 1:1 작동 모형 — 출력 볼트·너트 (M3, M5)
//
// 나사산은 다른 부품의 암나사와 같은 방식 (편심 원을 비틀어 돌출, 한 줄 나사):
//   M5: 피치 0.8, 편심 0.2 — 모터 엔드벨·J6 하우징·캐리어 암나사와 맞는다 (암나사 지름 +0.35)
//   M3: 피치 0.7, 편심 0.15 — NEMA17 엔드벨·서보 케이스 암나사와 맞는다 (암나사 지름 +0.3~0.35)
//       (2026-11-30 노즐 0.4 전용으로 바꿈: 피치 0.5 = 층 0.2 의 2.5층이라 나사산이 뭉개짐 -> 0.7 = 3.5층. 진짜 M3 와는 안 맞음)
// 머리·너트 크기는 arm.scad 의 카운터보어·너트 자리(head_d/h, nut_af/h)와 같다.
// 긴 볼트는 끝쪽만 나사산, 나머지는 민 몸통 (출력 시간·실패 줄임).
// 출력: 볼트는 머리를 베드에 두고 세워서 (나사산이 가장 정확하다), 너트는 눕혀서. 모두 노즐 0.4.
//
// 사용: openscad -D 'PART="bolt"' -D 'M=5' -D 'LEN=48' -o bolt_m5x48.stl fasteners.scad
//   PART = bolt | nut | fit (볼트를 너트에 끼운 상태 — 검사) | fit_wrong (너트를 반 바퀴 틀어 끼움 — 양성 대조)

PART = "bolt";
M = 5;  LEN = 20;

$fn = 48;
EPS = 0.01;

// [지름, 피치, 편심, 머리 지름, 머리 높이, 육각 렌치 맞변, 렌치 홈 깊이, 너트 맞변, 너트 두께, 암나사 여유, 나사산 길이]
SPEC = [[3, 0.7, 0.15, 5.5, 3, 2.5, 2.0, 5.5, 2.4, 0.3, 8],
        [5, 0.8, 0.20, 8.5, 5, 4.0, 3.0, 8.0, 4.0, 0.35, 12]];
function sp(m) = SPEC[m == 3 ? 0 : 1];

// 나사 단면 다각형: 원과의 최대 차이(현의 처짐) 0.05 mm 이하가 되는 가장 적은 변 수 (32 상한).
// 비틀림 단수(1회전 16단, 처짐 ~0.05 mm)와 같은 허용치 — 수나사·암나사가 같은 규칙이라 맞물림 틈은 그대로.
// linear_extrude 에 $fn = 0: 전역 $fn 이 비틀림 돌출의 변을 다시 잘게 나누지 않게 한다 (전역 96 이면 삼각형 7배).
// 둘을 합쳐 이전 STL 과 나사 단면 차 최대 0.033 mm (M3) / 0.048 mm (M5), 삼각형 1/6~1/7 (사이트 신청서 파일당 20 MB 대응, 2026-11-27).
function thr_fn(r) = min(32, max(8, ceil(180 / acos(1 - 0.05 / r))));
module thread_rod(d, pitch, len, e) linear_extrude(height = len, twist = -360 * len / pitch, slices = ceil(len / pitch * 16), convexity = 6, $fn = 0)
    translate([e, 0]) circle(d = d - 2 * e, $fn = thr_fn(d / 2 - e));

// 로컬: 머리 아랫면 z=0, 머리는 z<0, 몸통은 +z 로 LEN
module bolt(m = M, len = LEN) {
    s = sp(m);
    tl = min(len, s[10]);
    difference() {
        translate([0, 0, -s[4]]) cylinder(d = s[3], h = s[4]);
        translate([0, 0, -s[4] - 1]) cylinder(d = s[5] / cos(30), h = s[6] + 1, $fn = 6);   // 육각 렌치 홈
    }
    if (len > tl) translate([0, 0, -EPS]) cylinder(d = s[0] - 2 * s[2] - 0.05, h = len - tl + 2 * EPS);   // 민 몸통
    intersection() {   // 끝은 45° 모따기
        translate([0, 0, len - tl]) thread_rod(s[0], s[1], tl, s[2]);
        translate([0, 0, len - tl - 1]) cylinder(d1 = s[0] + 2 * (tl + 1), d2 = s[0] - 1, h = tl + 1);
    }
}
module nut(m = M) {   // 로컬: 아랫면 z=0, 암나사는 z=-1 에서 시작
    s = sp(m);
    difference() {
        rotate(90) cylinder(d = s[7] / cos(30), h = s[8], $fn = 6);
        translate([0, 0, -1]) thread_rod(s[0] + s[9], s[1], s[8] + 2, s[2]);
    }
}
// 끼운 상태의 너트: 너트 암나사 시작(z_n - 1)이 볼트 나사 시작(z0)과 정수 피치 차이가 나야 나사산 위상이 맞는다
module fit_nut(wrong = false) {
    s = sp(M);
    z0 = LEN - min(LEN, s[10]);
    translate([0, 0, z0 + 1]) rotate(wrong ? 180 : 0) nut();
}

if (PART == "bolt") translate([0, 0, sp(M)[4]]) bolt();
else if (PART == "nut") nut();
else if (PART == "fit") intersection() { bolt(); fit_nut(); }
else if (PART == "fit_wrong") intersection() { bolt(); fit_nut(true); }
else if (PART == "showcase") {   // 그림용: M5 x 48 + 너트, M5 x 15, M3 x 13 + 너트, 너트 끼운 단면
    color("#c8c8cc") translate([0, 0, 0]) { bolt(5, 48); translate([0, 0, 38.0]) nut(5); }
    color("#c8c8cc") translate([16, 0, 0]) bolt(5, 15);
    color("#9aa4ae") translate([30, 0, 0]) { bolt(3, 13); translate([0, 0, 6]) nut(3); }
    color("#e8a33c") translate([46, 0, 0]) intersection() { union() { bolt(5, 15); translate([0, 0, 4]) nut(5); } translate([-10, 0, -10]) cube([20, 10, 40]); }
}
