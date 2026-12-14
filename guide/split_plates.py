"""1회차 판 STL 을 부품별로 나눈다: 연결 성분 -> (프린트 인 플레이스처럼 안에 든 성분은 바깥 부품에 합침) -> 부품 STL 치수로 이름 맞추기."""
import json, sys, unicodedata, os
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "cad"))
from build import read_stl
import mockup, plate_pack as P

def components(tri):
    v = np.round(tri.reshape(-1, 3), 3)
    _, inv = np.unique(v, axis=0, return_inverse=True)
    inv = inv.reshape(-1, 3)
    parent = np.arange(inv.max() + 1)
    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    for a, b, c in inv:
        ra, rb, rc = find(a), find(b), find(c)
        parent[rb] = ra; parent[rc] = ra
    roots = np.array([find(a) for a in inv[:, 0]])
    return [np.nonzero(roots == r)[0] for r in np.unique(roots)]

def groups(tri):
    comps = components(tri)
    boxes = [(tri[c].reshape(-1, 3).min(0), tri[c].reshape(-1, 3).max(0)) for c in comps]
    order = sorted(range(len(comps)), key=lambda i: -np.prod(boxes[i][1][:2] - boxes[i][0][:2]))
    owner = {}
    for i in order:   # 큰 것부터: 다른 성분의 XY 상자 안에 들어가면 그 성분에 합친다
        for j in order:
            if j == i or j in owner or np.prod(boxes[j][1][:2] - boxes[j][0][:2]) <= np.prod(boxes[i][1][:2] - boxes[i][0][:2]):
                continue
            if np.all(boxes[i][0][:2] >= boxes[j][0][:2] - 0.5) and np.all(boxes[i][1][:2] <= boxes[j][1][:2] + 0.5):
                owner[i] = j; break
    def top(i):
        while i in owner: i = owner[i]
        return i
    out = {}
    for i in range(len(comps)):
        out.setdefault(top(i), []).append(comps[i])
    return [np.concatenate(v) for v in out.values()]

def main():
    fr = json.load(open(HERE / "plates/prusaxl/submitted.json"))
    fdir = next(d for d in (HERE / "plates/prusaxl").iterdir() if unicodedata.normalize("NFC", d.name) == fr["folder"])
    # 부품 이름 -> 치수 (출력 방향, XY 는 정렬해서 회전 무시)
    ref = {}
    for g, n, q, dims, nz, note in mockup.all_parts():
        rel = P.stl_of(g, n)
        if rel:
            t = read_stl(HERE / "cad" / "stl" / f"{rel}.stl"); p = t.reshape(-1, 3); d = p.max(0) - p.min(0)
            ref[f"{g} / {n}"] = (d, len(t))
    result = []
    for pi, pl in enumerate(fr["plates"], 1):
        tri = read_stl(fdir / pl["file"])
        gs = groups(tri)
        want = dict(pl["parts"])
        items = []
        for gi in gs:
            t = tri[gi]; p = t.reshape(-1, 3); lo, hi = p.min(0), p.max(0); d = hi - lo
            best = None
            for lab, q in want.items():
                if q <= 0: continue
                rd, rn = ref[lab]
                # 판 위에서 z 축으로 돌아갔을 수 있으니 XY 는 정렬 비교 (대각선 상완은 상자가 커지므로 부피로 보조)
                err = abs(rd[2] - d[2]) + np.abs(np.sort(rd[:2]) - np.sort(d[:2])).sum()
                err2 = abs(rn - len(gi)) / max(rn, 1) * 50
                e = min(err, err2 + abs(rd[2] - d[2]))
                if best is None or e < best[0]: best = (e, lab)
            want[best[1]] -= 1
            items.append(dict(label=best[1], lo=lo.tolist(), hi=hi.tolist(), idx=gi, err=best[0]))
        print(f"판 {pi} {pl['file']}: 부품 {len(items)}개 (목록 {sum(pl['parts'].values())}), 남은 짝 {[(k, v) for k, v in want.items() if v]}")
        for it in items:
            print(f"   {it['err']:6.2f}  {it['label']}")
        np.save(HERE / "guide" / f"plate{pi}_tri.npy", tri)
        result.append(dict(file=pl["file"], items=[{k: v for k, v in it.items() if k != "idx"} | {"idx_file": f"plate{pi}_g{k}.npy"} for k, it in enumerate(items)]))
        for k, it in enumerate(items):
            np.save(HERE / "guide" / f"plate{pi}_g{k}.npy", it["idx"])
    json.dump(result, open(HERE / "guide" / "plates_r01.json", "w"), ensure_ascii=False, indent=1)

main()
