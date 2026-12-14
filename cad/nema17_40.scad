// ARM-750 프린팅 하이브리드 스테퍼 NEMA17-40 (J4·J5)
// 설계 본문은 motor_core.scad. 여기서는 모터별 값만 다시 정한다 (OpenSCAD 는 마지막 대입값을 쓴다).
include <motor_core.scad>
W = 42.3;  C = 4;  CAP = 10;
PILOT_D = 22;  PILOT_H = 2;
MOUNT_PITCH = 31;  MOUNT_M = 3;  MOUNT_TP = 0.7;
SHAFT_D = 5;  FLAT = 0.5;  SHAFT_FRONT = 24;
STAT_TIP = 11.0;  AIR_GAP = 0.4;  TOOTH_H = 0.5;
// 노즐 0.4 (2026-11-30): 치 폭 0.6 -> 0.9 mm. 회전자 50치 -> 36치, 극당 고정자 치 6 -> 4, 공극 0.3 -> 0.4 (NEMA23 과 같음)
TEETH = 36;  S_TEETH = 4;  STAT_TOOTH_W = 4.6;  COIL_GROOVE = [1.2, 0.5];
SHOE_OUT = 12.4;  POLE_W = 4.2;  YOKE_IN = 16.8;
MAG_T = 2;  HUB_R = 4;
COIL_R1 = 13.0;  COIL_R2 = 15.4;  COIL_T = 2.4;  COIL_END = 3;
CAVITY_R1 = 12.5;  CAVITY_R2 = 16.6;  CAVITY_D = 3.5;
BRG_OD = 16;  BRG_W = 5;  BRG_RA = 4.6;          // 625 형상
BOLT_D = 2.5;  BOLT_PITCH = 0.6;   BOLT_R = 18.9;  BOLT_ANG = 0;   // 대각선에는 장착 구멍이 있어 축 방향(극 사이)에 둔다
BOLT_HOLE_STATOR = 2.75;  BOLT_HOLE_REAR = 2.9;
THREAD_Z0 = 3;  HEAD_D = 4.5;  HEAD_H = 2.5;  CBORE_D = 5;  THREAD_E = 0.15;
L = 40;  SHAFT_REAR = 11;  CRANK_R = 0;  KNOB_D = 35;
// 자세 유지 브레이크 (NEMA17): 스프링·마개는 대각선, 해제 볼트는 축 방향, 고정 볼트 M3 은 모서리 쪽 대각선
BRAKE = 1;
BK_FF_T = 3;  BK_DT = 3;  BK_AT = 3;  BK_FBT = 16.5;  BK_RT = 2.5;
BK_SCREW = [3, 22, 45];  BK_COL_D = 6.5;
BK_DISC_R = 17.5;  BK_FACE_R1 = 7;  BK_HUB_AF = 9;
BK_COIL = [5.7, 7.7, 6];
BK_SPRING_R = 12.5;  BK_SPRING_A0 = 45;
BK_SPR = [7.2, 1.6, 2.0, 3, 1.2];
BK_PLUG = [10, 1.25, 0.35, 5, 5];
BK_REL = [3, 12, 0];  BK_BOSS_R = 5;
BK_PRELOAD = 0.25;
