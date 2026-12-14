// ARM-750 핀리스 사이클로이드 감속기 J1 — 1:20, Ø160, NEMA23-56 (베이스 상판)
// 설계 본문은 cycloid_core.scad. 여기서는 관절별 값만 다시 정한다 (OpenSCAD 는 마지막 대입값을 쓴다).
include <cycloid_core.scad>
RED = [160, 50, 136, 8, 148, 8, 0, 122, 8, 22.5];   // arm.scad RED_J1
N = 21;  R = 60;  RP = 5;  E = 2.0;  CLR = 0.25;
PIN_R = 36;
COLLAR_R = 15.3;
DB = [18, 19.3, 18.35, 19.7];          // 편심이 커서 고리를 두껍게 (칼라가 두 고리에 다 걸리도록)
RP_X = 59;  ROLLER_N = 68;  OR_OUT = 65.5;
