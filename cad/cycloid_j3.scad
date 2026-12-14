// ARM-750 핀리스 사이클로이드 감속기 J3 — 1:60, Ø90, NEMA17-60 (상완 웹). 치 높이 0.8 mm — 시험편으로 먼저 확인
// 설계 본문은 cycloid_core.scad. 여기서는 관절별 값만 다시 정한다 (OpenSCAD 는 마지막 대입값을 쓴다).
include <cycloid_core.scad>
RED = [90, 40, 66, 8, 78, 6, 30, 52, 4, 45];       // arm.scad RED_S
SHAFT_D = 5;  SHAFT_TOP = 16;  MOTOR_WALL = 8;      // NEMA17 축 Ø5, 벽 8 + 돌출 24
N = 61;  R = 31;  RP = 1.0;  E = 0.4;  CLR = 0.22;
DISC_T = 6;
PIN_N = 6;  PIN_R = 20;  PIN_D = 8;  LIGHT_D = 5;   // 핀 Ø7 이면 실구동 토크에서 허용응력 여유 1.0배 -> Ø8
LOBE_R = 6.0;  LOBE_FLAT = 5.3;  SLEEVE_R = 5;  COLLAR_R = 7.3;  JOURNAL_R = 4;  JOURNAL_FLAT = 3.4;
DB = [8.6, 9.6, 8.95, 10.0];
JB = [5.6, 6.6, 5.95, 7.0];  JB_H = 4.5;
RP_X = 29;  ROLLER_D = 4;  ROLLER_L = 3.8;  ROLLER_N = 40;  OR_OUT = 34;  OR_H = 12;  COVER_T = 3;
