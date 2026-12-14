"""구매 부품(bom.csv) -> 모형에서 대신 출력하는 부품 (mockup.all_parts) 대응표. 수량·무게·신청 회차."""
import csv, re, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "cad"))
import mockup, print_priority as pp
parts = mockup.all_parts()
req = {}
for r in csv.DictReader(open(HERE / "plates/prusaxl/plates.csv", encoding="utf-8-sig")):
    for p in r["들어가는 부품"].split("; "):
        lab, q = p.rsplit(" x", 1); req.setdefault(lab, set()).add(r["신청 회차"] or "-")
bom = list(csv.DictReader(open(HERE / "bom.csv", encoding="utf-8-sig")))
def price(match):
    lo = hi = 0
    for b in bom:
        if b["품목"] and any(m in b["품목"] + b["규격"] for m in match):
            lo += int(b["소계_하한(원)"] or 0); hi += int(b["소계_상한(원)"] or 0)
    return lo, hi
# (구매품, bom 매칭 키, 출력 대체 설명, 부품 고르는 함수)
def g(prefix): return lambda G, N: G.startswith(prefix)
MAP = [
 ("스테퍼 모터 6대 (NEMA23 2, NEMA17 4)", ["스테퍼 모터"], "모터 모형 6대: 엔드벨·고정자·회전자 컵·자석 링·축·코일 껍데기·크랭크/노브 (J2~J5는 브레이크 포함)",
  lambda G, N: G.startswith("모터 ") and "베어링" not in N and "관통 볼트" not in N),
 ("박형 베어링 13개 (61816·61812·61808·61806)", ["박형 베어링"], "크로스 롤러 베어링: 외륜 반쪽 + 롤러 (내륜은 출력 플랜지에 일체, J6은 하우징 안에 일체)",
  lambda G, N: "크로스 롤러" in N and "플랜지" not in N),
 ("편심 베어링 10개 (6805·6803)", ["편심 베어링"], "사이클로이드 원판 A·B 가운데 고리 (원판과 함께 출력)",
  lambda G, N: "사이클로이드 원판" in N),
 ("소형 베어링 세트 (625ZZ·608ZZ)", ["소형 베어링"], "모터 축 베어링 (끼워진 채 출력) + 출력 플랜지 가운데 베어링 (일체)",
  lambda G, N: "축 베어링" in N),
 ("출력 핀 베어링 + 강철 다웰핀 3종", ["출력 핀 롤러", "다웰핀"], "핀리스 감속기: 하우징 안 톱니 일체 + 출력 플랜지에 핀 일체",
  lambda G, N: "하우징 (치 일체)" in N or "출력 플랜지" in N),
 ("볼트·너트 세트 + 열압입 인서트", ["볼트·너트", "열압입"], "출력 볼트·너트 (M5·M3), 모터 관통 볼트, 서보 케이스 나사, 클램프 M8 나사·너트 / 인서트 대신 너트 포켓",
  lambda G, N: G == "체결" or "관통 볼트" in N or "나사" in N or "클램프 너트" in N),
 ("알루미늄 모터 마운트 판 6장", ["알루미늄 모터"], "링크 벽에 모터 자리 일체 (터렛·상완·전완 뒤·손목·베이스 상판)", lambda G, N: False),
 ("베이스 고정판 + C클램프", ["베이스 고정판"], "베이스 스커트·상판 + 책상 클램프 2개 + 패드", lambda G, N: N.startswith(("베이스", "책상 클램프", "클램프 패드"))),
 ("버스 서보 STS3215 (그리퍼)", ["버스 서보\"", "STS3215"], "서보 모형: 케이스 3장, 기어 3개, 코어리스 모터 형상, 엔코더 IC 형상",
  lambda G, N: G.startswith("그리퍼 서보") and "나사" not in N),
]
used = set()
rows = []
for name, keys, how, sel in MAP:
    lo, hi = price(keys)
    q = g_ = 0; rq = set()
    for G, N, Q, dims, nz, note in parts:
        lab = f"{G} / {N}"
        if lab in used or not sel(G, N): continue
        used.add(lab); q += Q; g_ += pp.estimate(G, N, dims)[0] * Q; rq |= req.get(lab, set())
    rows.append((name, lo, hi, how, q, g_, ",".join(sorted(rq))))
with open(HERE / "guide" / "구매대체_목록.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(["원래 사는 부품", "가격 하한(원)", "가격 상한(원)", "대신 출력하는 것", "출력 부품 수", "PLA(g)", "신청 회차"])
    for r in rows: w.writerow([r[0], r[1], r[2], r[3], r[4], round(r[5]), r[6]])
for r in rows:
    print(f"{r[0]} | {r[1]:,}~{r[2]:,} | {r[3]} | {r[4]}개 | {r[5]:.0f} g | 회차 {r[6]}")
lo, hi = price(["스테퍼", "박형", "편심", "소형", "출력 핀 롤러", "다웰핀", "볼트·너트", "열압입", "알루미늄 모터", "베이스 고정판", "STS3215"])
print("출력 대체 합계", f"{lo:,}~{hi:,}")
for k in (["폐루프 드라이버"], ["SMPS", "USB-CAN", "비상정지", "원점 센서", "배선", "퓨즈"], ["버스 서보 어댑터", "강압"], ["가스 스프링"], ["그리스"]):
    print(k, "%s~%s" % tuple(f"{v:,}" for v in price(k)))
