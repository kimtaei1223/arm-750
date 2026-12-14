"""그리퍼 한 장: 조립 그림(열림·닫힘) + 부품마다 어느 판에서 나오는지 (1회차 받음 / 이번 아이메이커 XL n)."""
import subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image, ImageDraw
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from raster import font
G = HERE.parent / "cad" / "stl" / "gripper"
T = Path(tempfile.mkdtemp())
# 파일, 이름, 수량, 어디서 (plates/prusaxl·imaker_prusaxl plates.csv 기준)
P = [("body", "그리퍼 몸체 (서보 칸 + 랙 레일)", 1, "1회차 · 받음"),
     ("adapter", "툴 플랜지 어댑터", 1, "XL 6"),
     ("slider", "랙 슬라이더", 2, "XL 3, 4"),
     ("finger", "손가락", 2, "XL 4"),
     ("pinion", "피니언 16T", 1, "XL 4"),
     ("case_top", "서보 케이스 위 덮개", 1, "XL 3"),
     ("case_mid", "서보 가운데 틀 + 기어 판", 1, "XL 4"),
     ("case_bottom", "서보 케이스 아래 덮개", 1, "XL 3"),
     ("output", "출력 기어 22T + 스플라인", 1, "XL 4"),
     ("idler", "중간 기어 22T + 9T", 1, "XL 4"),
     ("motor_pinion", "모터 피니언 9T", 1, "XL 4"),
     ("motor_rotor", "코어리스 모터 회전자", 1, "XL 4"),
     ("motor_can", "모터 캔 + 자석 심", 1, "XL 4"),
     ("motor_cap", "모터 브러시 캡", 1, "XL 4"),
     ("case_screw", "케이스 나사 M2.5x32", 4, "XL 5"),
     ("idler_pin", "중간 축 핀", 1, "XL 5"),
     ("encoder_chip", "자기 엔코더 IC 형상", 1, "XL 5")]
def r(p):
    s = T / f"{p[0]}.scad"
    col = "#9aa3ad" if p[3].startswith("1회차") else "#f07020"
    s.write_text(f'color("{col}") import("{G / (p[0] + ".stl")}");')
    subprocess.run(["openscad", "-o", str(T / f"{p[0]}.png"), "--imgsize", "520,420", "--camera", "0,0,0,55,0,25,0",
                    "--viewall", "--autocenter", "--projection=p", "--colorscheme=Tomorrow", str(s)], check=True, capture_output=True)
with ThreadPoolExecutor(8) as ex:
    list(ex.map(r, P))
TW, TH, NC = 300, 300, 6
NR = -(-len(P) // NC)
LW = 900
W = LW + NC * TW + 40
H = 130 + max(2 * 560, NR * TH) + 40
out = Image.new("RGB", (W, H), (250, 250, 248)); d = ImageDraw.Draw(out)
d.text((30, 20), "그리퍼 — 이번 아이메이커 8장에 같이 출력 (몸체만 1회차에 이미 받음)", font=font(44, True), fill=(20, 20, 20))
d.text((30, 80), "평행 집게: STS3215 서보 모형 -> 피니언 16T -> 랙 슬라이더 2개가 반대로 움직임 · 손가락 사이 0~50 mm · J6 끝 ISO 9409 플랜지에 볼트",
       font=font(24), fill=(70, 70, 70))
for k, (f, cap) in enumerate([("gripper_open.png", "열림"), ("gripper_closed.png", "닫힘")]):
    im = Image.open(HERE.parent / "cad" / f).convert("RGB"); im.thumbnail((LW - 20, 520))
    y = 130 + k * 560
    out.paste(im, (20, y + 30)); d.text((30, y), cap, font=font(30, True), fill=(20, 20, 20))
for i, p in enumerate(P):
    x, y = LW + (i % NC) * TW, 130 + (i // NC) * TH
    im = Image.open(T / f"{p[0]}.png").convert("RGB"); im.thumbnail((TW - 20, TH - 90))
    out.paste(im, (x + 10, y + 70))
    first = p[3].startswith("1회차")
    d.rounded_rectangle((x + 10, y + 6, x + TW - 14, y + 36), 8, fill=(154, 163, 173) if first else (240, 112, 32))
    d.text((x + 20, y + 9), p[3], font=font(20, True), fill=(255, 255, 255))
    d.text((x + 12, y + 42), p[1] + (f" x{p[2]}" if p[2] > 1 else ""), font=font(19), fill=(30, 30, 30))
y = 130 + NR * TH + 10
d.text((LW, y), "주황 = 이번 아이메이커 판 (XL 번호)   회색 = 1회차에 이미 받은 부품", font=font(24, True), fill=(60, 60, 60))
out.save(HERE / "그리퍼_출력.png"); print(out.size)
