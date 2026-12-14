// ARM-750 프린팅 하이브리드 스테퍼 NEMA23-76 (J2)
// 설계 본문은 motor_core.scad. 여기서는 모터별 값만 다시 정한다 (OpenSCAD 는 마지막 대입값을 쓴다).
include <motor_core.scad>
BRAKE = 1;   // J2: 자세 유지 브레이크 (값은 motor_core 기본값 = NEMA23)
