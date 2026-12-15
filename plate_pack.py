"""출력판 배치(플레이트 패킹) — 여러 부품을 한 판에 모아 '판 1장 = STL 1개'로 만든다.

센터는 한 번에 STL 5개까지 받으므로, 부품을 판 단위로 묶으면 신청 횟수가 줄어든다.
  - 부품 사이 간격 GAP, 베드 가장자리 여유 MARGIN 을 둔다 (출력 품질·노즐 이동 간섭 방지)
  - 한 판의 출력 시간이 MAX_HOURS 를 넘지 않게 한다 (긴 출력일수록 실패 위험과 재출력 부담이 커진다)
  - print_priority.py 의 신청 차수 순서대로 채워, 앞 신청일수록 중요한 부품이 들어가게 한다
  - 상완은 Prusa XL 대각선 배치가 필요해 단독 판으로 둔다

배치 방식: MaxRects (최소 짧은 변 우선), 90° 회전 허용, 부품 바닥면은 외곽 상자로 근사.

실행: python3 plate_pack.py           -> 프린터별 판 수·신청 횟수, plate_plan.csv, plate_layout.png
      python3 plate_pack.py --demo    -> 실제 NEMA23-76 STL 31개를 한 판 STL로 합침 (plates/)
      python3 plate_pack.py --export ["Prusa XL"]  -> 모든 부품 STL 을 신청용 판 STL 로 (plates/<프린터>/, plates.csv)
"""
import csv
import math
import struct
import sys
from pathlib import Path

import numpy as np

import mockup
import print_priority as pp
import sizing

HERE = Path(__file__).parent
GAP = 6          # 부품 사이 간격 [mm]
MARGIN = 10      # 베드 가장자리 여유 [mm]
MAX_HOURS = 48   # 판 1장 최대 출력 시간
FILES_PER_REQUEST = 5
# 신청 경로: 사이트 장비 신청서 (dganchor.kr 장비활용 -> Prusa XL). "파일당 20MB 제한 (초과시 담당자 개별 연락 필수)".
# 구글 폼(파일당 1 GB)은 2026-11-27 닫힘. 20 MB 가 MiB 인지 모르니 20e6 바이트보다 조금 아래로 잡는다.
FORM_MAX_BYTES = 19.5e6
# 고운 노즐 이름: 설계는 0.25 mm 기준. Bambu 는 0.25 가 없고 0.2 가 있다 (0.2 로 출력해도 맞음새는 같거나 더 정확)
FINE_NOZZLE = {"Prusa XL": "0.25", "Bambu": "0.2", "Prusa MK4": "0.25"}
# 1회차는 Prusa XL 로 출력해 받음 — 어느 프린터로 내보내든 이 목록을 빼고 2회차부터 묶는다
SUBMITTED = HERE / "plates" / "prusaxl" / "submitted.json"


def nz_label(nz, printer):
    return FINE_NOZZLE.get(printer, "0.25") if nz == "0.25" else nz


class MaxRects:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.free = [(0.0, 0.0, w, h)]
        self.used = []

    def insert(self, w, h):
        best = None
        for fx, fy, fw, fh in self.free:
            for rw, rh, rot in ((w, h, False), (h, w, True)):
                if rw <= fw and rh <= fh:
                    score = (min(fw - rw, fh - rh), max(fw - rw, fh - rh))
                    if best is None or score < best[0]:
                        best = (score, fx, fy, rw, rh, rot)
        if best is None:
            return None
        _, x, y, rw, rh, rot = best
        self._split(x, y, rw, rh)
        self.used.append((x, y, rw, rh))
        return x, y, rot

    def _split(self, x, y, w, h):
        new = []
        for fx, fy, fw, fh in self.free:
            if x >= fx + fw or x + w <= fx or y >= fy + fh or y + h <= fy:
                new.append((fx, fy, fw, fh))
                continue
            if x > fx:
                new.append((fx, fy, x - fx, fh))
            if x + w < fx + fw:
                new.append((x + w, fy, fx + fw - x - w, fh))
            if y > fy:
                new.append((fx, fy, fw, y - fy))
            if y + h < fy + fh:
                new.append((fx, y + h, fw, fy + fh - y - h))
        # 다른 빈 영역에 완전히 포함되는 영역 제거
        self.free = [a for i, a in enumerate(new)
                     if not any(i != j and a[0] >= b[0] and a[1] >= b[1] and a[0] + a[2] <= b[0] + b[2]
                                and a[1] + a[3] <= b[1] + b[3] for j, b in enumerate(new))]


def footprint(dims, printer):
    """출력 방향의 바닥 크기(가로, 세로)와 높이. 높이가 Z 한도를 넘으면 눕힌다."""
    if len(dims) == 4:
        c, r1, r2, h = dims
        return c + r1 + r2, 2 * max(r1, r2), h
    _, _, Z = (v - 2 * MARGIN for v in sizing.PRINTERS[printer])
    l, w, h = dims
    for a, b, c in ((l, w, h), (l, h, w), (w, h, l)):
        if c <= Z:
            return a, b, c
    return l, w, h


def expand_parts():
    """print_priority 순서대로 부품을 1개씩 펼친다: (차수, 이름, 바닥 가로, 세로, 높이, 무게, 최소 프린터)"""
    items = []
    for group, name, qty, dims, nozzle, note in mockup.all_parts():
        unit_g, _ = pp.estimate(group, name, dims)
        items.append(dict(group=group, name=name, qty=qty, dims=dims, unit_g=unit_g,
                          min_printer=mockup.printer_for(dims)))
    order = {"Prusa XL": 0, "Bambu": 1, "Prusa MK4": 2}
    items.sort(key=lambda r: (order[r["min_printer"]], -r["unit_g"] * r["qty"]))
    total = sum(r["unit_g"] * r["qty"] for r in items)
    acc = 0.0
    for r in items:
        acc += r["unit_g"] * r["qty"]
        share = acc / total
        r["batch"] = 1 if (share <= 0.50 or r["min_printer"] != "Prusa MK4") else 2 if share <= 0.80 else 3 if share <= 0.95 else 4
    return items


def pack(printer, items):
    """한 프린터에 모든 부품을 담는다. 그 프린터에 안 들어가는 부품은 제외하고 따로 돌려준다."""
    X, Y, _ = (v - 2 * MARGIN for v in sizing.PRINTERS[printer])
    plates, skipped = [], []
    for batch in (1, 2, 3, 4):
        open_plates = []
        pieces = []
        for r in (i for i in items if i["batch"] == batch):
            if not sizing.fits("stadium" if len(r["dims"]) == 4 else "box", r["dims"], printer):
                skipped.append(r)
                continue
            fw, fd, fh = footprint(r["dims"], printer)
            pieces += [(r, fw, fd, fh)] * r["qty"]
        pieces.sort(key=lambda p: -p[1] * p[2])
        for r, fw, fd, fh in pieces:
            hours = r["unit_g"] / pp.GRAMS_PER_HOUR
            if r["name"].startswith("상완"):          # 대각선 배치 단독 판
                open_plates.append(dict(batch=batch, rects=None, items=[(r, 0, 0, False, fw, fd)], hours=hours, solo=True))
                continue
            placed = False
            for pl in open_plates:
                if pl.get("solo") or pl["hours"] + hours > MAX_HOURS:
                    continue
                pos = pl["rects"].insert(fw + GAP, fd + GAP)
                if pos:
                    pl["items"].append((r, *pos, fw, fd))
                    pl["hours"] += hours
                    placed = True
                    break
            if not placed:
                rects = MaxRects(X + GAP, Y + GAP)
                pos = rects.insert(fw + GAP, fd + GAP)
                if pos is None:
                    skipped.append(r)
                    continue
                open_plates.append(dict(batch=batch, rects=rects, items=[(r, *pos, fw, fd)], hours=hours))
        plates += open_plates
    return plates, skipped


def check_plate(pl, printer):
    """배치 검증: 베드 범위 안, 부품 바닥면끼리 GAP 이상 떨어짐."""
    if pl.get("solo"):
        return True
    X, Y, _ = (v - 2 * MARGIN for v in sizing.PRINTERS[printer])
    boxes = []
    for r, x, y, rot, fw, fd in pl["items"]:
        w, d = (fd, fw) if rot else (fw, fd)
        if x < -1e-6 or y < -1e-6 or x + w > X + 1e-6 or y + d > Y + 1e-6:
            return False
        boxes.append((x, y, x + w, y + d))
    for i, a in enumerate(boxes):
        for b in boxes[i + 1:]:
            if a[0] < b[2] + GAP - 1e-6 and b[0] < a[2] + GAP - 1e-6 and a[1] < b[3] + GAP - 1e-6 and b[1] < a[3] + GAP - 1e-6:
                return False
    return True


def plan():
    items = expand_parts()
    results = {}
    for printer in ("Prusa XL", "Bambu", "Prusa MK4"):
        plates, skipped = pack(printer, items)
        assert all(check_plate(p, printer) for p in plates), f"{printer}: 배치 검증 실패"
        results[printer] = (plates, skipped)
    return items, results


def main_plan():
    items, results = plan()
    n_parts = sum(r["qty"] for r in items)
    print(f"부품 {n_parts}개, 부품별 STL {len(items)}종 -> 신청 {math.ceil(len(items) / FILES_PER_REQUEST)}회 (5개씩)\n")
    print(f"판 단위로 묶으면 (간격 {GAP} mm, 가장자리 {MARGIN} mm, 판당 최대 {MAX_HOURS} h):")
    for printer, (plates, skipped) in results.items():
        per_batch = [sum(1 for p in plates if p["batch"] == b) for b in (1, 2, 3, 4)]
        fill = np.mean([sum(fw * fd for _, _, _, _, fw, fd in p["items"]) /
                        np.prod([v - 2 * MARGIN for v in sizing.PRINTERS[printer][:2]]) for p in plates if not p.get("solo")])
        extra = f", 이 프린터에 안 들어가는 부품 {len({s['name'] for s in skipped})}종 별도" if skipped else ""
        print(f"  {printer:10s}: 판 {len(plates):3d}장 (차수별 {per_batch}) -> 신청 {math.ceil(len(plates) / FILES_PER_REQUEST):2d}회, "
              f"평균 바닥 사용률 {fill * 100:.0f}%{extra}")

    # 조합안: 큰 부품은 XL, 나머지는 판 수가 가장 적은 결과를 쓰는 대신 XL 결과를 기준으로 기록
    plates, _ = results["Prusa XL"]
    out = HERE / "plate_plan.csv"
    with out.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["신청 회차", "판 번호", "신청 차수", "프린터", "예상 시간(h)", "부품 수", "들어가는 부품"])
        for i, p in enumerate(plates, 1):
            names = {}
            for r, *_ in p["items"]:
                key = f"{r['group']} / {r['name']}"
                names[key] = names.get(key, 0) + 1
            w.writerow([math.ceil(i / FILES_PER_REQUEST), i, p["batch"], "Prusa XL", round(p["hours"], 1),
                        len(p["items"]), "; ".join(f"{k} x{v}" for k, v in names.items())])
    print(f"\n저장: {out.name} (Prusa XL 기준 판 목록)")
    draw(results["Prusa XL"][0][:8], "Prusa XL", HERE / "plate_layout.png")


def draw(plates, printer, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    X, Y, _ = (v - 2 * MARGIN for v in sizing.PRINTERS[printer])
    cols = 4
    fig, axes = plt.subplots(math.ceil(len(plates) / cols), cols, figsize=(4 * cols, 4 * math.ceil(len(plates) / cols)))
    palette = {1: "tab:red", 2: "tab:orange", 3: "tab:blue", 4: "tab:green"}
    for ax, (i, p) in zip(np.ravel(axes), enumerate(plates, 1)):
        ax.add_patch(Rectangle((-MARGIN, -MARGIN), X + 2 * MARGIN, Y + 2 * MARGIN, fill=False, lw=2))
        ax.add_patch(Rectangle((0, 0), X, Y, fill=False, ls="--", color="grey"))
        if p.get("solo"):
            ax.plot([20, X - 20], [20, Y - 20], lw=40, color=palette[p["batch"]], alpha=0.6, solid_capstyle="round")
            ax.text(X / 2, Y / 2 + 50, "upper arm (diagonal)", ha="center", rotation=45)
        for r, x, y, rot, fw, fd in p.get("rects") and p["items"] or []:
            w, d = (fd, fw) if rot else (fw, fd)
            ax.add_patch(Rectangle((x, y), w, d, color=palette[p["batch"]], alpha=0.55, ec="k", lw=0.4))
        ax.set_title(f"plate {i}  batch {p['batch']}  {len(p['items'])} parts  {p['hours']:.0f} h", fontsize=9)
        ax.set_xlim(-15, X + 15); ax.set_ylim(-15, Y + 15); ax.set_aspect("equal"); ax.axis("off")
    for ax in np.ravel(axes)[len(plates):]:
        ax.axis("off")
    fig.suptitle(f"{printer} plates (first {len(plates)}), color = request batch", fontsize=12)
    fig.tight_layout()
    fig.savefig(out, dpi=110)
    print(f"그림: {out.name}")


# ---------------------------------------------------------------------------
# 데모: 실제 STL 들을 한 판으로 합친다
# ---------------------------------------------------------------------------
def write_stl(path, tris):
    # 이진 STL 은 float32: 부품 STL(OpenSCAD, 소수 많은 글자 STL)의 아주 가는 삼각형이 반올림되면 넓이 0 이 되어
    # 한 변을 3장 이상이 나눠 쓰는 것처럼 보인다 (슬라이서 '자동 수리' 대상). 반올림한 뒤 두 꼭짓점이 같아진 삼각형만 뺀다
    # (세 점이 서로 다른 일직선 삼각형은 이웃 변을 잇고 있어 빼면 구멍이 난다).
    tris = np.asarray(tris, dtype=np.float32).astype(np.float64)
    same = lambda i, j: np.all(tris[:, i] == tris[:, j], axis=1)  # noqa: E731
    tris = tris[~(same(0, 1) | same(1, 2) | same(0, 2))]
    with path.open("wb") as f:
        f.write(b"PLA print plate".ljust(80, b" "))
        f.write(struct.pack("<I", len(tris)))
        n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
        rec = np.zeros(len(tris), dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))
        rec["n"], rec["v"] = n, tris.reshape(-1, 9)
        f.write(rec.tobytes())


def merge_plates(meshes, printer, prefix):
    """실제 STL 삼각형들을 판에 배치해 '판 1장 = STL 1개'로 저장. meshes = [(이름, 삼각형 배열)]."""
    X, Y, _ = (v - 2 * MARGIN for v in sizing.PRINTERS[printer])
    meshes = [(n, t - t.reshape(-1, 3).min(0)) for n, t in meshes]   # 바닥 z=0, 모서리를 원점으로
    meshes.sort(key=lambda m: -np.prod(m[1].reshape(-1, 3).max(0)[:2]))
    plates = []
    for name, tri in meshes:
        size = tri.reshape(-1, 3).max(0)
        for pl in plates + [None]:
            if pl is None:
                pl = dict(rects=MaxRects(X + GAP, Y + GAP), tris=[], names=[])
                plates.append(pl)
            pos = pl["rects"].insert(size[0] + GAP, size[1] + GAP)
            if pos:
                x, y, rot = pos
                t = tri.copy()
                if rot:   # 90° 회전 후 다시 원점으로
                    t = t[:, :, [1, 0, 2]] * np.array([-1, 1, 1])
                    t[:, :, 0] += size[1]
                t[:, :, 0] += x + MARGIN
                t[:, :, 1] += y + MARGIN
                pl["tris"].append(t)
                pl["names"].append(name)
                break
    out_dir = HERE / "plates"
    out_dir.mkdir(exist_ok=True)
    report = []
    for i, pl in enumerate(plates, 1):
        tris = np.concatenate(pl["tris"])
        p = tris.reshape(-1, 3)
        lo, hi = p.min(0), p.max(0)
        # 검증: 베드 안, 부품별 외곽 상자끼리 GAP 이상 떨어짐
        boxes = [(t.reshape(-1, 3).min(0), t.reshape(-1, 3).max(0)) for t in pl["tris"]]
        clash = sum(1 for a in range(len(boxes)) for b in range(a + 1, len(boxes))
                    if all(boxes[a][0][k] < boxes[b][1][k] + GAP - 1e-3 and boxes[b][0][k] < boxes[a][1][k] + GAP - 1e-3 for k in (0, 1)))
        bed = sizing.PRINTERS[printer]
        inside = lo[0] >= MARGIN - 1e-3 and lo[1] >= MARGIN - 1e-3 and hi[0] <= bed[0] - MARGIN + 1e-3 and hi[1] <= bed[1] - MARGIN + 1e-3 and hi[2] <= bed[2]
        path = out_dir / f"{prefix}_plate{i}_{printer.replace(' ', '')}.stl"
        write_stl(path, tris)
        report.append((path, len(pl["names"]), inside and clash == 0))
        print(f"  {path.name}: 부품 {len(pl['names'])}개, 범위 x {lo[0]:.0f}~{hi[0]:.0f}, y {lo[1]:.0f}~{hi[1]:.0f}, "
              f"높이 {hi[2]:.0f} mm, 베드 안 {'OK' if inside else '벗어남!'}, 간격 위반 {clash}건")
    return report


def demo(printer="Prusa MK4"):
    from cad.build import PARTS, hand_drive_part, read_stl
    meshes = []
    for name, qty, _ in PARTS:
        name = hand_drive_part("nema23_76") if name == "hand_drive" else name
        meshes += [(name, read_stl(HERE / "cad" / "stl" / "nema23_76" / f"{name}.stl"))] * qty
    return merge_plates(meshes, printer, "nema23_76")


# ---------------------------------------------------------------------------
# 신청용: 모든 부품 STL 을 판 STL 로 묶는다
# ---------------------------------------------------------------------------
# 시험편 대신: 1회차의 J2 하우징(치 일체)에 실제 원판 A·캠을 끼워 돌려 보도록 1차로 당긴다.
# 결과가 나쁘면 2회차가 출력되기 전에 공차를 고친다.
# 이미 출력했지만 다시 넣을 부품 (라벨 앞부분 일치: 수량). 1회차 J2 원판 A 는 공차 0.15 로 빡빡해 0.25 로 다시 출력
REPRINT = {("감속기 J2 (핀리스 사이클로이드 1:60)", "사이클로이드 원판 A"): 1}
# 먼저 출력할 부품 (그룹, 이름 앞부분). 1회차에 J2 하우징·캠·원판 A 를 받았으므로 J2 감속기 나머지 전부를 다음 신청에 넣어
# J2 하나를 완성해 돌려 본다 (고리·롤러 같은 작은 부품이 뒤 회차로 밀리지 않게)
EARLY_CHECK = [("감속기 J2 (핀리스 사이클로이드 1:60)", "")]


def stl_of(group, name):
    """mockup 부품 -> cad/stl 아래 STL (없으면 None: 아직 설계 안 한 부품)"""
    if (group, name) in mockup.CAD_STL:
        return mockup.CAD_STL[(group, name)]
    return next((stl for (g, prefix), stl in pp.CAD_STL.items() if group == g and name.startswith(prefix)), None)


def shells(tri):
    """연결된 조각 수. 1 이 아니면 출력 센터 슬라이서가 객체로 나눌 때 조각이 따로 떨어져 출력된다 (2026-11-30 1회차 사고)."""
    v = np.round(tri.reshape(-1, 3), 3)
    _, inv = np.unique(v, axis=0, return_inverse=True)
    inv = inv.reshape(-1, 3)
    parent = np.arange(inv.max() + 1)
    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for a, b, c in inv:
        ra = find(a)
        parent[find(b)] = ra
        parent[find(c)] = ra
    return len({find(a) for a in inv[:, 0]})


def turn_to_fit(tri, X, Y):
    """바닥 외곽 상자가 베드에 안 들어가면 z 축으로 돌려 들어가는 가장 작은 각도를 찾는다 (상완 대각선 배치)."""
    pts = tri.reshape(-1, 3)
    w, d = pts.max(0)[:2] - pts.min(0)[:2]
    if (w <= X and d <= Y) or (w <= Y and d <= X):
        return tri
    for a in np.radians(np.arange(1, 90.5, 1)):
        rot = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
        t = tri @ rot.T
        p = t.reshape(-1, 3)
        w, d = p.max(0)[:2] - p.min(0)[:2]
        if w <= X and d <= Y:
            return t
    raise ValueError("베드에 들어가지 않음")


def export(printer="Prusa XL"):
    """판 1장 = STL 1개. 노즐(0.4 / 0.25)이 다른 부품은 섞지 않고, 신청 차수 순서로 채우며, 판당 MAX_HOURS 이하."""
    from cad.build import filament_g, read_stl
    X, Y, Z = (v - 2 * MARGIN for v in sizing.PRINTERS[printer])
    import shutil
    tag = printer.replace(" ", "").lower()
    out_dir = HERE / "plates" / tag
    out_dir.mkdir(parents=True, exist_ok=True)
    # 이미 신청한 회차(submitted.json)는 그대로 둔다: 폴더를 지우지 않고, 그 부품은 남은 목록에서 뺀 뒤 다음 회차부터 다시 묶는다
    import hashlib
    import json
    import unicodedata
    man = SUBMITTED
    frozen = json.loads(man.read_text(encoding="utf-8")) if man.exists() else None
    keep = frozen["folder"] if frozen else None
    for old in out_dir.glob("plate*.stl"):
        old.unlink()
    for old in out_dir.iterdir():
        name = unicodedata.normalize("NFC", old.name)
        if old.is_dir() and name.startswith("신청") and not (out_dir == man.parent and name == keep):
            shutil.rmtree(old)
    left, ok_frozen = {}, True
    if frozen:
        fdir = next(d for d in man.parent.iterdir() if unicodedata.normalize("NFC", d.name) == keep)
        for p in frozen["plates"]:
            same = hashlib.sha256((fdir / p["file"]).read_bytes()).hexdigest() == p["sha256"]
            ok_frozen &= same
            for lab, q in p["parts"].items():
                left[lab] = left.get(lab, 0) + q
        print(f"  신청 {frozen['request']:2d}  {keep}/ 이미 신청함 ({frozen['submitted']}) — 판 {len(frozen['plates'])}장 그대로 "
              f"(파일 확인 {'OK' if ok_frozen else '바뀜!'})")

    nozzle_of = {(g, n): nz for g, n, _, _, nz, _ in mockup.all_parts()}
    multi, too_big = [], []
    groups, missing, want = {}, [], {}
    for r in expand_parts():
        rel = stl_of(r["group"], r["name"])
        if rel is None:
            missing.append(r)
            continue
        label = f"{r['group']} / {r['name']}"
        want[label] = want.get(label, 0) + r["qty"] + sum(q for (g, n), q in REPRINT.items() if r["group"] == g and r["name"].startswith(n))
        done = min(left.get(label, 0), r["qty"])     # 이미 신청한 회차에 들어간 수
        left[label] = left.get(label, 0) - done
        done -= sum(q for (g, n), q in REPRINT.items() if r["group"] == g and r["name"].startswith(n))
        if r["qty"] - done == 0:                      # 모두 이미 출력함 (예: 상완은 Bambu 베드에 안 들어가지만 1회차에 XL 로 출력함)
            continue
        tri = read_stl(HERE / "cad" / "stl" / f"{rel}.stl")
        n_sh = shells(tri)
        if n_sh != 1:
            multi.append(f"{r['group']} / {r['name']} ({rel}: 조각 {n_sh}개)")
        if 84 + 50 * len(tri) > FORM_MAX_BYTES:
            raise ValueError(f"{r['name']}: 부품 하나가 {(84 + 50 * len(tri)) / 1e6:.1f} MB — 파일당 한도 초과")
        try:
            tri = turn_to_fit(tri - tri.reshape(-1, 3).min(0), X, Y)
        except ValueError:
            too_big.append(f"{label} ({rel})")
            continue
        tri = tri - tri.reshape(-1, 3).min(0)
        nz = "0.25" if nozzle_of[(r["group"], r["name"])].startswith("0.25") else "0.4"
        batch = 1 if any(r["group"] == g and r["name"].startswith(n) for g, n in EARLY_CHECK) else r["batch"]
        # 이미 신청한 회차가 있으면 남은 부품은 차수 구분 없이 노즐별로만 묶는다 (판 수를 줄여 신청 횟수를 줄임)
        key = (0 if frozen else batch, nz)
        groups.setdefault(key, []).extend([(label, tri, filament_g(tri), batch)] * (r["qty"] - done))

    def area(p):
        return float(np.prod(p[1].reshape(-1, 3).max(0)[:2]))

    def pack_group(batch, nz, pieces, big_area, small_key, choose):
        """big_area 이상 부품은 넓은 것부터 먼저, 나머지는 small_key 순서로. choose: 'first' 앞 판부터 /
        'least_hours' 출력 시간이 가장 짧은 판부터 (파일당 바이트 한도 때문에 나사류를 고르게 나눈다)."""
        if big_area is None:
            order = sorted(pieces, key=lambda p: -area(p))
        else:
            order = sorted([p for p in pieces if area(p) >= big_area], key=lambda p: -area(p)) \
                  + sorted([p for p in pieces if area(p) < big_area], key=small_key)
        open_plates = []
        for label, tri, g, pb in order:
            size = tri.reshape(-1, 3).max(0)
            hours = g / pp.GRAMS_PER_HOUR
            cands = [pl for pl in open_plates if pl["grams"] / pp.GRAMS_PER_HOUR + hours <= MAX_HOURS
                     and 84 + 50 * (pl["ntri"] + len(tri)) <= FORM_MAX_BYTES]   # 판 STL 1개 = 파일 1개 (이진 STL 삼각형당 50 바이트)
            if choose == "least_hours" and big_area is not None and area((label, tri)) < big_area:
                cands.sort(key=lambda pl: pl["grams"])
            for pl in cands + [None]:
                if pl is None:
                    pl = dict(batch=batch, nozzle=nz, rects=MaxRects(X + GAP, Y + GAP), tris=[], names=[], grams=0.0, ntri=0)
                    open_plates.append(pl)
                pos = pl["rects"].insert(size[0] + GAP, size[1] + GAP)
                if pos:
                    x, y, rot = pos
                    t = tri.copy()
                    if rot:
                        t = t[:, :, [1, 0, 2]] * np.array([-1, 1, 1])
                        t[:, :, 0] += size[1]
                    t[:, :, 0] += x + MARGIN
                    t[:, :, 1] += y + MARGIN
                    pl["tris"].append(t)
                    pl["names"].append(label)
                    pl["grams"] += g
                    pl["ntri"] += len(tri)
                    pl["pb"] = min(pl.get("pb", pb), pb)
                    break
                if not pl["tris"]:
                    raise ValueError(f"{label}: 빈 판에도 안 들어감")
        for pl in open_plates:
            pl["batch"] = pl.get("pb", pl["batch"])
        return open_plates

    plates = []
    for (batch, nz), pieces in sorted(groups.items()):
        # 여러 배치 순서를 시험해 판(= 파일)이 가장 적고, 그다음 가장 무거운 판이 가벼운 것을 고른다
        trials = [(None, None, "first")] + [(ba, sk, ch) for ba in (900, 1600, 2500, 3600)
                                             for sk in (lambda p: -len(p[1]), lambda p: -area(p))
                                             for ch in ("first", "least_hours")]
        best = min((pack_group(batch, nz, pieces, *t) for t in trials),
                   key=lambda pls: (len(pls), max(pl["grams"] for pl in pls)))
        plates += best

    # 신청: 같은 노즐 판끼리 차수 순서로 5개씩 묶고, 앞 차수 판이 든 신청부터
    requests = []
    for nz in ("0.4", "0.25"):
        same = sorted((p for p in plates if p["nozzle"] == nz), key=lambda p: p["batch"])   # 앞 차수 판부터 신청에 채움
        requests += [same[i:i + FILES_PER_REQUEST] for i in range(0, len(same), FILES_PER_REQUEST)]
    requests.sort(key=lambda req: min(p["batch"] for p in req))

    ok, got = ok_frozen and not any(left.values()) and not multi and not too_big, {}
    if too_big:
        print(f"  {printer} 베드에 안 들어가는 부품: " + "; ".join(too_big))
    print(f"  부품 STL 한 덩어리 검사: {'OK (모두 조각 1개)' if not multi else '여러 조각! ' + '; '.join(multi)}")
    if any(left.values()):
        print("  이미 신청한 부품 중 목록에 없는 것: " + ", ".join(k for k, v in left.items() if v))
    rows = []
    first = 1
    if frozen:
        first = frozen["request"] + 1
        for p in frozen["plates"]:
            for lab, q in p["parts"].items():
                got[lab] = got.get(lab, 0) + q
            rows.append([frozen["request"], p["file"], p["batch"], p["nozzle"], round(p["grams"]), p["hours"], sum(p["parts"].values()),
                         round(p["height"]), "신청함", "; ".join(f"{k} x{v}" for k, v in p["parts"].items())])
    n_total = len(requests) + first - 1
    for ri, req in enumerate(requests, first):
        req_dir = out_dir / f"신청{ri}_노즐{nz_label(req[0]['nozzle'], printer)}"
        req_dir.mkdir()
        for pi, pl in enumerate(req, 1):
            tris = np.concatenate(pl["tris"])
            lo, hi = tris.reshape(-1, 3).min(0), tris.reshape(-1, 3).max(0)
            boxes = [(t.reshape(-1, 3).min(0), t.reshape(-1, 3).max(0)) for t in pl["tris"]]
            clash = sum(1 for a in range(len(boxes)) for b in range(a + 1, len(boxes))
                        if all(boxes[a][0][k] < boxes[b][1][k] + GAP - 1e-3 and boxes[b][0][k] < boxes[a][1][k] + GAP - 1e-3 for k in (0, 1)))
            bed = sizing.PRINTERS[printer]
            inside = (lo[0] >= MARGIN - 1e-3 and lo[1] >= MARGIN - 1e-3 and hi[0] <= bed[0] - MARGIN + 1e-3
                      and hi[1] <= bed[1] - MARGIN + 1e-3 and hi[2] <= Z + 1e-3)
            good = inside and clash == 0 and pl["grams"] / pp.GRAMS_PER_HOUR <= MAX_HOURS + 1e-6
            ok &= good
            name = f"plate_r{ri:02d}_{pi}_noz{nz_label(pl['nozzle'], printer)}_b{pl['batch']}.stl"
            write_stl(req_dir / name, tris)
            pl["file"], pl["size"], pl["hours"] = name, hi, pl["grams"] / pp.GRAMS_PER_HOUR
            pl["bytes"] = (req_dir / name).stat().st_size
            pl["dims"] = hi - lo
            counts = {}
            for n in pl["names"]:
                counts[n] = counts.get(n, 0) + 1
                got[n] = got.get(n, 0) + 1
            rows.append([ri, name, pl["batch"], pl["nozzle"], round(pl["grams"]), round(pl["grams"] / pp.GRAMS_PER_HOUR, 1),
                         len(pl["names"]), round(hi[2]), "OK" if good else "문제",
                         "; ".join(f"{k} x{v}" for k, v in counts.items())])
            print(f"  신청 {ri:2d}  {name:32s} 부품 {len(pl['names']):3d}개 {pl['grams']:5.0f} g {pl['grams'] / pp.GRAMS_PER_HOUR:4.1f} h "
                  f"높이 {hi[2]:3.0f} mm  {'OK' if good else '베드 밖 또는 겹침!'}")
        nbytes = sum((req_dir / p["file"]).stat().st_size for p in req)
        fits = len(req) <= FILES_PER_REQUEST and all((req_dir / p["file"]).stat().st_size <= FORM_MAX_BYTES for p in req)
        ok &= fits
        (req_dir / "신청서.txt").write_text(form_text(ri, n_total, req, printer, nbytes), encoding="utf-8")
        print(f"  신청 {ri:2d}  -> {req_dir.name}/ 파일 {len(req)}개, {nbytes / 1e6:.0f} MB "
              f"(파일 {FILES_PER_REQUEST}개 이하·파일당 {FORM_MAX_BYTES / 1e6:.1f} MB 이하 {'OK' if fits else '초과!'}) + 신청서.txt")

    with (out_dir / "plates.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["신청 회차", "판 STL", "신청 차수", "노즐(mm)", "무게(g)", "예상 시간(h)", "부품 수", "높이(mm)", "검사", "들어가는 부품"])
        w.writerows(rows)
        for r in missing:
            w.writerow(["", "(STL 없음)", r["batch"], "", "", "", r["qty"], "", "미설계", f"{r['group']} / {r['name']}"])
    same = got == want
    ok &= same
    n04 = sum(1 for p in plates if p["nozzle"] == "0.4")
    if frozen:
        print(f"\n이미 신청: {frozen['request']}회차 판 {len(frozen['plates'])}장 (부품 {sum(sum(p['parts'].values()) for p in frozen['plates'])}개)")
    print(f"{printer}: 새로 묶은 판 {len(plates)}장 (노즐 0.4: {n04}, 0.25: {len(plates) - n04}) -> 신청 {first}~{n_total}회차, "
          f"전체 부품 {sum(got.values())}개, 새 판 {sum(p['grams'] for p in plates) / 1000:.2f} kg")
    print(f"  부품 수 대조 (STL 종류별 목록 수량 = 판에 들어간 수): {'일치' if same else '다름!'}")
    if missing:
        print("  STL 없어 빠진 부품: " + ", ".join(f"{r['name']} x{r['qty']}" for r in missing))
    print(f"  저장: plates/{tag}/신청N_노즐*/ (판 STL {len(plates)}개, 신청마다 신청서.txt) + plates.csv")
    return ok


def form_text(ri, n_req, req, printer, nbytes):
    """사이트 장비 신청서 (장비활용 -> 프린터 -> 장비 신청) 항목 순서대로 채울 내용.
    지원 대상·이름·연락처·소속은 로그인한 계정 정보로 들어간다."""
    nz = nz_label(req[0]["nozzle"], printer)
    fine = req[0]["nozzle"] == "0.25"
    bed = sizing.PRINTERS[printer]
    layer = "0.1" if fine else "0.2"
    names = {n for p in req for n in p["names"]}
    grams, hours = sum(p["grams"] for p in req), sum(p["hours"] for p in req)
    big = max(req, key=lambda p: p["dims"][0] * p["dims"][1])["dims"]
    notes = [f"{printer}, 노즐 {nz} mm, 층 {layer} mm, 벽 3겹, 채움 15%",
             "자동 서포트 끔 — guide/서포트_요청.png 의 부품(손목 몸체, 모터 전면 엔드벨, 서보 출력 기어)에만 칠하기 서포트. 맞물린 채 출력되는 부품·나사·스프링·기어에는 서포트 금지 (굳어서 돌지 않음)",
             f"STL 1개 = 판 1장 ({len(req)}장), 파일 안 부품 위치·방향 그대로 출력",
             "STL 을 여러 객체로 나누지 말고(객체 분리·자동 배치 금지) 그대로 출력 — 끼워진 채 출력되는 부품이 있고, "
             "일부는 출력 후 끊는 가는 연결 탭으로 이어져 있음 (1회차에 나뉘어 출력되어 다시 만든 부품이 있음)"
             + (" (상완은 대각선 배치라 회전 금지)" if any(n.startswith("팔 구조 / 상완") for n in names) else "")]
    if fine:
        notes.append(f"{nz} mm 노즐 필요 (작은 나사·기어) — 0.4 mm 노즐만 있으면 출력 전 연락 부탁드립니다")
    lines = [
        f"[사이트 장비 신청 — {printer} — {ri}회차 / 전체 {n_req}회]",
        f"경로: dganchor.kr 로그인 -> 신청 -> 장비활용 -> {printer} -> 장비 신청",
        "",
        "제작목적: 연구개발",
        f"신청 제품명: {ri}/{n_req}회차 출력 판 {len(req)}장 (PLA)",
        "지원 신청 내용:",
        "  a. 용도: 디자인 목업제작 (1:1 작동 모형 부품)",
        f"  b. 제작물 크기: 판 {len(req)}장, 가장 큰 판 {big[0]:.0f}mm*{big[1]:.0f}mm*{big[2]:.0f}mm (모두 {bed[0]}mm*{bed[1]}mm 베드 안)",
        f"  c. 재료: 필라멘트(PLA) 약 {grams:.0f} g",
        "  d. 기타 제작참고사항: " + " / ".join(notes),
        f"파일 첨부 ({len(req)}개, 파일당 20 MB 이하, 합계 {nbytes / 1e6:.0f} MB):",
    ]
    lines += [f"  {p['file']}  ({p['bytes'] / 1e6:.1f} MB)" for p in req]
    lines += ["약관 동의 3개 체크 후 신청", "",
              f"참고 (신청서에 넣지 않음): 예상 약 {hours:.0f}시간"
              + (" (0.4 mm 노즐 속도 기준, 0.25 mm 에서는 더 걸림)" if nz == "0.25" else ""), "판별 내용:"]
    lines += [f" - {p['file']}: 부품 {len(p['names'])}개, {p['grams']:.0f} g, 약 {p['hours']:.0f}시간, "
              f"{p['dims'][0]:.0f}x{p['dims'][1]:.0f}x{p['dims'][2]:.0f} mm" for p in req]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    if "--demo" in sys.argv:
        demo()
    elif "--export" in sys.argv:
        sys.exit(0 if export(next((a for a in sys.argv[2:] if not a.startswith("--")), "Prusa XL")) else 1)
    else:
        main_plan()
