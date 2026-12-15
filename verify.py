"""arm750.urdf 를 읽어 순기구학으로 도달 거리와 질량을 확인하고, 측면도·베드 배치도를 그린다.

실행: python3 verify.py   ->  arm750_layout.png 생성
"""
import math
import xml.etree.ElementTree as ET
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, Polygon, Rectangle

HERE = Path(__file__).parent
import sys
URDF = HERE / (sys.argv[1] if len(sys.argv) > 1 else "arm750.urdf")   # python3 verify.py arm750_7ax.urdf (7축)


def rot(axis, q):
    x, y, z = axis
    c, s, v = math.cos(q), math.sin(q), 1 - math.cos(q)
    return np.array([
        [c + x * x * v, x * y * v - z * s, x * z * v + y * s],
        [y * x * v + z * s, c + y * y * v, y * z * v - x * s],
        [z * x * v - y * s, z * y * v + x * s, c + z * z * v],
    ])


def load_chain():
    root = ET.parse(URDF).getroot()
    joints = {}
    for j in root.findall("joint"):
        xyz = [float(v) for v in j.find("origin").get("xyz").split()]
        axis_el = j.find("axis")
        axis = [float(v) for v in axis_el.get("xyz").split()] if axis_el is not None else None
        parent, child = j.find("parent").get("link"), j.find("child").get("link")
        joints[parent] = (j.get("name"), child, np.array(xyz), axis)
    masses = {l.get("name"): float(l.find("inertial/mass").get("value"))
              for l in root.findall("link") if l.find("inertial") is not None}
    return joints, masses


def fk(joints, q):
    """base_link 부터 tcp 까지 각 프레임의 원점 좌표 목록."""
    T_p, T_R = np.zeros(3), np.eye(3)
    pts, link = [("base_link", T_p.copy())], "base_link"
    while link in joints:
        name, child, xyz, axis = joints[link]
        T_p = T_p + T_R @ xyz
        if axis is not None:
            T_R = T_R @ rot(axis, q.get(name, 0.0))
        pts.append((child, T_p.copy()))
        link = child
    return pts


def main():
    joints, masses = load_chain()

    stretched = {"joint2": math.radians(90)}
    pts = fk(joints, stretched)
    pos = dict(pts)
    j2 = pos["link2"]
    reach_tcp = pos["tcp"][0] - j2[0]
    reach_flange = pos["tool0"][0] - j2[0]
    print(f"수평으로 편 자세: J2 축 높이 {j2[2] * 1000:.0f} mm, "
          f"플랜지 도달 {reach_flange * 1000:.0f} mm, TCP 도달 {reach_tcp * 1000:.0f} mm")
    upright = dict(fk(joints, {}))
    print(f"영점(직립) 자세 전체 높이: {upright['tcp'][2] * 1000:.0f} mm")
    moving = sum(m for k, m in masses.items() if k not in ("base_link", "link1"))
    print(f"J2 이후 질량(URDF): {moving:.2f} kg (+ 가반하중 0.5 kg = {moving + 0.5:.2f} kg)")
    assert abs(reach_tcp - 0.75) < 1e-6, "TCP 도달 거리가 750 mm 가 아님"

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 6))

    # --- 측면도: 직립 자세와 수평 자세 ---
    for q, style, label in (({}, "o-", "zero pose (upright)"),
                            (stretched, "s-", "J2 = 90° (fully stretched)"),
                            ({"joint2": math.radians(45), "joint3": math.radians(60), "joint5": math.radians(-15)},
                             "^-", "work pose example")):
        xyz = np.array([p for _, p in fk(joints, q)])
        ax1.plot(xyz[:, 0] * 1000, xyz[:, 2] * 1000, style, lw=2, ms=5, label=label)
    reach_circle = Circle((j2[0] * 1000, j2[2] * 1000), 750, fill=False, ls="--", color="grey")
    ax1.add_patch(reach_circle)
    ax1.add_patch(Rectangle((-450, -30), 1300, 30, color="saddlebrown", alpha=0.3))
    ax1.text(-430, -22, "desk", fontsize=9)
    ax1.set_title("ARM-750 side view (X-Z), dashed = 750 mm reach from J2")
    ax1.set_xlabel("x [mm]"); ax1.set_ylabel("z [mm]")
    ax1.set_aspect("equal"); ax1.grid(alpha=0.3); ax1.legend(loc="upper right", fontsize=8)
    ax1.set_xlim(-450, 850); ax1.set_ylim(-50, 1050)

    # --- Prusa XL 베드 배치: 상완을 대각선으로 ---
    s, margin = 360, 10
    ax2.add_patch(Rectangle((0, 0), s, s, fill=False, lw=2))
    ax2.add_patch(Rectangle((margin, margin), s - 2 * margin, s - 2 * margin, fill=False, ls="--", color="grey"))
    c, r1, r2, w = 300, 60, 50, 60  # 상완: 축간 300, 끝 반지름 60/50, 몸통 폭 60
    u = np.array([1, 1]) / math.sqrt(2)
    n = np.array([-1, 1]) / math.sqrt(2)
    p1 = np.array([margin + r1, margin + r1]) + u * ((s - 2 * margin - r1 - r2) * math.sqrt(2) - c) / 2
    p2 = p1 + u * c
    body = [p1 + n * w / 2, p2 + n * w / 2, p2 - n * w / 2, p1 - n * w / 2]
    ax2.add_patch(Polygon(body, color="tab:orange", alpha=0.6))
    ax2.add_patch(Circle(p1, r1, color="tab:orange", alpha=0.6))
    ax2.add_patch(Circle(p2, r2, color="tab:orange", alpha=0.6))
    ax2.plot(*zip(p1, p2), "k+-", ms=10)
    ax2.text(*(p1 + p2) / 2 + n * 45, "upper arm\nJ2-J3 = 300 mm", ha="center", rotation=45)
    ax2.text(5, s + 6, "Prusa XL bed 360 x 360 (dashed: 10 mm margin)")
    ax2.set_title("Largest part: upper arm placed diagonally (max axis distance 325 mm)")
    ax2.set_aspect("equal"); ax2.set_xlim(-10, 380); ax2.set_ylim(-10, 385)
    ax2.set_xlabel("[mm]")

    fig.tight_layout()
    out = HERE / ("arm750_layout.png" if URDF.name == "arm750.urdf" else URDF.stem + "_layout.png")
    fig.savefig(out, dpi=130)
    print(f"그림 저장: {out.name}")


if __name__ == "__main__":
    main()
