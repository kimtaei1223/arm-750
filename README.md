# ARM-750

작업 반경 750 mm, 6축(7축 업그레이드 가능) 로봇팔의 **1:1 손 구동 모형**입니다. 감속기·모형 모터·볼트·너트까지 전부 PLA로 3D 프린팅하도록 직접 설계했습니다. 시중 제품을 본뜬 것이 아니라, 요구 조건(작업 반경 750 mm, 6축, 노즐 0.4 mm, 서포트 최소)에 맞춰 처음부터 만든 설계입니다.

![ARM-750](guide/전시/ARM-750_전시.png)

## 상태

- 설계와 간섭·체결·출력 크기 검사는 스크립트로 통과했습니다.
- **아직 전체를 조립해 본 적은 없습니다.** 1회차 부품(판 5장)만 출력해 받았고, 나머지는 출력 대기 중입니다. 치수 여유(틈 0.25 mm 등)는 1회차 실측을 한 번 반영한 값입니다.
- 손으로 크랭크·노브를 돌려 움직이는 모형입니다. 실제 모터로 구동하려면 출력 볼트 일부(J2·J3 출력)를 쇠 볼트로 바꿔야 하고, 감속기 수명은 검증되지 않았습니다.

## 구성

| 부분 | 내용 |
|---|---|
| 관절 J1~J5 | 핀리스 사이클로이드 감속기 (1:20 / 1:60), 크로스 롤러 베어링까지 PLA |
| 관절 J6 | 유성기어 1:5 + ISO 9409-1-31.5-4 툴 플랜지 |
| 모형 모터 | NEMA23 2종·NEMA17 3종 (속 구조 재현, 손 구동 크랭크·노브, 자세 유지 브레이크) |
| 그리퍼 | 평행 집게 (0~50 mm) + STS3215 서보 모형, 긴 손가락 옵션 |
| 빠른 교체 결합부 | 45° 비둘기꼬리 + 손잡이 나사 (공구 없이 도구 교체) |
| 보관·휴대 상자 | 접은 팔이 통째로 들어가는 37 x 36 x 62 cm 상자 (8조각) |
| 7축 업그레이드 | 상완을 '상완 뒤 + 비틀기 관절(J3) + 상완 앞'으로 교체 (`AX7 = 1`) |

## 6축 / 7축 고르기

같은 설계 파일 하나로 두 버전을 만듭니다. 베이스·터렛·J2·전완·손목·그리퍼·보관 상자는 공통이고, **상완만** 다릅니다.

| | 6축 (기본) | 7축 (업그레이드) |
|---|---|---|
| 상완 | `upper_arm` 한 덩어리 + 덮개 2 | `upper_rear` + J3 비틀기 관절 + `upper_front` + 덮개 1 |
| 설계 스위치 | `cad/arm.scad` 의 `AX7 = 0` | `AX7 = 1` (명령줄 `-D AX7=1`, 비틀기 각도는 `QR`) |
| 출력 판 | `plates/prusaxl/신청1_노즐0.4/` + `plates/imaker_prusaxl/` | 6축 판 전부 + `plates/arm7_prusaxl/` 2장 (6축 상완·상완 덮개 2개는 쓰지 않음) |
| 검사 | `python3 arm_build.py --checks` | `python3 arm7_build.py --checks` |
| 로봇 모델 | `arm750.urdf` | `arm750_7ax.urdf` |
| 조립 설명서 | 13쪽 3단계 (상완) | 13쪽 3단계 대신 14쪽 '7축으로 만들 때만' |

- 7축에서는 관절 이름이 하나씩 밀립니다: J3 상완 비틀기(새 축), J4 팔꿈치, J5 전완 비틀기, J6 손목 꺾기, J7 손목 회전.
- 비틀기 축은 상완 중심선이 아니라 144 mm 바깥을 지나므로, J3 를 돌리면 팔꿈치가 그 축을 따라 돕니다. J3 = 0° 이면 6축과 같은 자세입니다.
- 도달 거리 750 mm, 보관 상자는 두 버전 모두 같습니다. 7축은 출력이 약 0.74 kg 더 듭니다.

```bash
openscad -D 'PART="assembly"' -D AX7=1 -D 'QR=60' -o arm7.png cad/arm.scad   # 7축 조립 그림
python3 verify.py arm750_7ax.urdf                                              # 7축 순기구학·도달 거리
```

## 폴더

- `cad/` — OpenSCAD 설계 원본과 빌드·검사 스크립트 (`*_build.py`)
  - `arm.scad` 팔 구조, `cycloid_*.scad` 감속기, `planetary_j6.scad`, `motor_core.scad` + `nema*.scad` 모형 모터, `gripper.scad`, `toolchanger.scad`, `case.scad`, `fasteners.scad`
- `plates/` — 바로 출력할 수 있는 판 STL (Prusa XL 360 x 360, 노즐 0.4)
  - `prusaxl/신청1_노즐0.4/` 1회차 5장, `imaker_prusaxl/` 2회차 8장, `case_prusaxl/` 상자 8장, `arm7_prusaxl/` 7축 추가 2장 (상완 앞 덮개 포함)
- `guide/` — 조립 설명서(`ARM-750_조립설명서.pdf`), 그림, 구매 목록
- `arm7/` — 7축 개념·검산·요약 그림
- `arm750.urdf` (6축), `arm750_7ax.urdf` (7축) — 기구학 모델 (RViz·MoveIt 확인용)
- `sizing.py`, `verify.py`, `mockup.py`, `plate_pack.py` — 치수·토크 계산, 순기구학 검증, 부품표, 판 배치

## 다시 만들기

필요한 것: OpenSCAD (manifold 백엔드가 되는 최신 빌드), Python 3 + `numpy`, `scipy`, `pillow`.

중간 STL(`cad/stl/`)은 저장소에 없습니다. 아래 순서로 만듭니다 (전체 몇십 분).

```bash
cd cad
python3 build.py            # 모형 모터
python3 cycloid_build.py    # 사이클로이드 감속기
python3 planetary_build.py  # J6 유성기어
python3 gripper_build.py    # 그리퍼·서보 모형
python3 fasteners_build.py  # 볼트·너트
python3 arm_build.py        # 팔 구조 + 간섭·볼트·접촉 검사
python3 case_build.py       # 보관 상자 + 판
python3 arm7_build.py       # 7축 업그레이드 부품 + 검사
python3 arm7_build.py --plates  # 7축 추가 출력 판
```

## 출력할 때

- PLA, 노즐 0.4 mm, 층 0.2 mm, 벽 3겹, 채움 15%.
- 판 파일은 **객체 분리·자동 배치 없이** 그대로 출력합니다 (끼워진 채 출력되는 부품이 있습니다).
- 자동 서포트는 끄고 `guide/서포트_요청.png`에 표시한 부품에만 칠하기 서포트를 씁니다. 볼트·너트, 모터 베어링, 스프링, 기어에는 서포트가 들어가면 안 됩니다.

## 라이선스

[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/deed.ko) (저작자표시-비영리 4.0 국제) — 원문은 [LICENSE](LICENSE).

- 출처(이 저장소 링크)만 밝히면 누구나 출력하고, 고치고, 다시 공유할 수 있습니다.
- 판매 등 **상업적 이용은 할 수 없습니다.**
- 설계 파일(OpenSCAD·STL), 스크립트, 그림, 설명서에 모두 같은 조건이 적용됩니다.
- 이 설계는 실제 출력·조립으로 검증 중인 모형이며, 그대로 써서 생기는 문제에 대한 보증은 없습니다.
