"""1회차 부품 조립법 한 장: 부품 묶음표 + 지금 할 것 (베이스 가조립, J2 확인, 팔 올려보기) + 2회차 뒤 순서."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from raster import font
W = 2400
ROWS = [  # 묶음, 1회차에 받은 것, 지금 할 것, 2회차(아이메이커)에 오는 짝
    ("베이스", "스커트 · 상판 · 어깨 터렛", "가조립 (②)", "M5 볼트·너트"),
    ("J1 감속기", "하우징 · 출력 플랜지 · 덮개 · 외륜 반쪽 2", "가조립 (②)", "원판 A·B, 가운데 고리 2, 캠, 플랜지 가운데 조각, 롤러 68"),
    ("J2 감속기", "하우징 · 편심 캠 · 원판 A (빡빡함)", "맞물림 확인 (③)", "새 원판 A (틈 0.25), 원판 B, 고리 2, 출력 플랜지, 외륜 2, 덮개, 롤러 52"),
    ("J3 감속기", "출력 플랜지", "보관", "하우징, 원판 A·B, 고리 2, 캠, 외륜 2, 덮개, 롤러 40"),
    ("J4·J5 감속기", "하우징 2 · 출력 플랜지 2", "보관", "원판 A 2·B 2, 고리 4, 캠 2, 외륜 4, 덮개 2, 롤러 80"),
    ("팔", "상완 · 전완 앞", "올려 보기 (④)", "전완 뒤, 손목, 덮개 4, 모형 모터 6"),
    ("그리퍼", "몸체", "보관", "서보 모형, 피니언, 랙 2, 손가락 2, 어댑터"),
    ("책상 클램프", "클램프 1 · M8 나사 2", "보관", "클램프 1, M8 너트 2, 패드 2"),
]
f_h, f_b, f_s = font(30, True), font(24), font(24, True)
cols = [30, 250, 820, 1110]
rh = 46
top = 150
table_h = rh * (len(ROWS) + 1) + 20
imgs = [("② 베이스 가조립 — 볼트 없이 올려 보기", HERE / "베이스_가조립.png"),
        ("③ J2 맞물림 확인 — 원판 A + 하우징", HERE / "J2_간단확인.png"),
        ("④ 팔 올려 보기 — 1회차 부품만 (옅은 파랑 = 아직 없음)", HERE.parent / "cad" / "arm_stage1.png")]
th = 620
tiles = []
for cap, p in imgs:
    im = Image.open(p).convert("RGB"); im.thumbnail((W // 3 - 30, th)); tiles.append((cap, im))
H = top + table_h + 300 + th + 90 + 360
out = Image.new("RGB", (W, H), (250, 250, 248)); d = ImageDraw.Draw(out)
d.text((30, 20), "1회차 부품 조립법 — 지금은 볼트 없이 '가조립'과 맞물림 확인까지", font=font(48, True), fill=(20, 20, 20))
d.text((30, 88), "1회차(Prusa XL 5장)에는 볼트·너트, 감속기 속 원판·롤러·캠, 모형 모터가 없다 -> 진짜 조립은 2회차(아이메이커 8장)를 받은 뒤.",
       font=font(26), fill=(70, 70, 70))
# 표
for j, h in enumerate(["묶음", "1회차에 받은 것", "지금 할 것", "2회차에 오는 짝 부품"]):
    d.text((cols[j], top), h, font=f_s, fill=(20, 20, 20))
d.line([(30, top + 38), (W - 30, top + 38)], fill=(180, 180, 180), width=2)
for i, r in enumerate(ROWS):
    y = top + rh * (i + 1)
    if i % 2 == 0: d.rectangle([(24, y - 6), (W - 24, y + rh - 10)], fill=(240, 240, 236))
    for j, t in enumerate(r):
        col = (214, 39, 40) if (j == 2 and t != "보관") else (40, 40, 40)
        d.text((cols[j], y), t, font=f_s if j in (0, 2) else f_b, fill=col)
# ① 손질
y0 = top + table_h + 10
d.text((30, y0), "① 먼저 손질 (가운데조각_해결.png 참고)", font=f_h, fill=(20, 20, 20))
for k, t in enumerate(["· 판에서 떼어 묶음별로 나눠 둔다. 감속기마다 지퍼백 하나 (J1 / J2 / J3 / J4·J5).",
                       "· 출력 플랜지에서 따로 떨어져 나온 가운데 조각 4개(J1·J3·J4·J5)는 쓰지 않는다 — 2회차에 캠에 붙이는 새 조각이 온다.",
                       "· 따로 떨어져 나온 J2 원판 고리: V자 띠만 줄·사포로 갈아내 바깥 지름 30.4 mm 로 (J2 확인에 씀).",
                       "· J1 외륜 반쪽 2개는 롤러가 없어 지금은 겹쳐서 하우징 위에 얹어만 둔다. 실·거스러미는 칼로 정리."]):
    d.text((40, y0 + 50 + k * 40), t, font=f_b, fill=(50, 50, 50))
# 그림 3장
y1 = y0 + 300
for k, (cap, im) in enumerate(tiles):
    x = 20 + k * (W // 3)
    d.text((x + 10, y1), cap, font=f_s, fill=(214, 39, 40))
    out.paste(im, (x, y1 + 45))
# 2회차 뒤 순서
y2 = y1 + th + 90
d.text((30, y2), "2회차를 받은 뒤 — 진짜 조립 순서", font=f_h, fill=(20, 20, 20))
steps = ["1. 감속기 5개를 각각 조립: 하우징 -> 원판 A(+고리) -> 원판 B(+고리) -> 캠(가운데 조각 접착, 굳힌 뒤) -> 외륜 반쪽 + 롤러 + 출력 플랜지 -> 덮개 볼트",
         "2. 모형 모터를 감속기 캠에 끼우고 모터 볼트 (D컷 축 맞춤)",
         "3. 베이스: 스커트 <- 상판(너트 8개 아래에서) <- J1 감속기 <- 어깨 터렛",
         "4. 팔: J2 감속기 -> 상완 -> J3 -> 전완 뒤 -> J4 -> 전완 앞 -> J5 -> 손목 -> J6 -> 그리퍼(빠른 교체 판)",
         "5. 덮개 4개를 눌러 끼우고, 책상 클램프 2개로 책상에 고정"]
for k, t in enumerate(steps):
    d.text((40, y2 + 50 + k * 42), t, font=f_b, fill=(50, 50, 50))
out.save(HERE / "1회차_조립법.png"); print(out.size)
