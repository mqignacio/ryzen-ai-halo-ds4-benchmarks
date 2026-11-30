#!/usr/bin/env python3
"""Generate the vision test images and their known answers.

Every image is drawn here, so the correct answer is known exactly and never
comes from a public dataset. The answer for each case is written into
`cases.json` next to the PNG.

Five cases are short exact answers (a number or a word). One case is a
free-text description, which is graded against a written reference answer by
the `aiand` API model, with that model's verdict and reasoning recorded.

Usage:
    python3 bench/make_vision_cases.py
"""

import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "cases", "vision")

DPI = 100
FIGSIZE = (6.4, 4.0)
BASE_RC = {
    "font.size": 13,
    "axes.titlesize": 15,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "savefig.facecolor": "white",
}


def _save(fig, name):
    path = os.path.join(OUT, name)
    fig.savefig(path, dpi=DPI, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path


# 1 ---------------------------------------------------------------- bar chart
def bar_max():
    labels = ["A", "B", "C", "D", "E"]
    values = [23, 47, 12, 68, 35]
    fig, ax = plt.subplots(figsize=FIGSIZE)
    ax.bar(labels, values, color="#2f6f9f")
    ax.set_title("Samples per site")
    ax.set_ylabel("count")
    ax.set_ylim(0, 80)
    for x, v in zip(labels, values):
        ax.text(x, v + 1.5, str(v), ha="center", fontsize=12)
    ax.grid(axis="y", alpha=0.25)
    return _save(fig, "v1_bar_max.png"), {
        "question": "What is the largest value shown in the bar chart? "
                    "Reply with the number only.",
        "answer": "68",
        "kind": "exact_number",
    }


# 2 --------------------------------------------------------- line crossing y=50
def line_crossing():
    xs = list(range(11))
    ys = [10, 20, 30, 40, 45, 48, 50, 62, 70, 80, 90]
    fig, ax = plt.subplots(figsize=FIGSIZE)
    ax.plot(xs, ys, marker="o", color="#b3402f", linewidth=2)
    ax.axhline(50, color="#555555", linestyle="--", linewidth=1)
    ax.set_xticks(xs)
    ax.set_xlabel("x")
    ax.set_ylabel("y")
    ax.set_title("Signal reading")
    ax.grid(alpha=0.25)
    return _save(fig, "v2_line_crossing.png"), {
        "question": "At which x value does the line reach y = 50? "
                    "Reply with the number only.",
        "answer": "6",
        "kind": "exact_number",
    }


# 3 -------------------------------------------------------------- shape count
def shape_count():
    # 4 triangles and 7 circles, laid out deterministically.
    triangles = [(0, 0), (2, 0), (1, 2), (3, 2)]
    circles = [(1, 0), (3, 0), (0, 2), (2, 2), (0, 1), (3, 1), (1, 1)]
    fig, ax = plt.subplots(figsize=FIGSIZE)
    for (cx, cy) in circles:
        ax.add_patch(Circle((cx, cy), 0.34, facecolor="#3d7fb5", edgecolor="black"))
    for (cx, cy) in triangles:
        ax.add_patch(Polygon([[cx - 0.36, cy - 0.30], [cx + 0.36, cy - 0.30], [cx, cy + 0.38]],
                             closed=True, facecolor="#d9a13b", edgecolor="black"))
    ax.set_xlim(-0.6, 3.6)
    ax.set_ylim(-0.6, 2.6)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("Shapes")
    return _save(fig, "v3_shape_count.png"), {
        "question": "How many triangles are in the image? Reply with the number only.",
        "answer": "4",
        "kind": "exact_number",
    }


# 4 ------------------------------------------------------------- rendered word
def rendered_word():
    fig, ax = plt.subplots(figsize=FIGSIZE)
    ax.text(0.5, 0.5, "KESTREL", ha="center", va="center",
            fontsize=64, fontweight="bold", family="DejaVu Sans", color="#111111")
    ax.axis("off")
    return _save(fig, "v4_word.png"), {
        "question": "What word is written in the image? Reply with the word only.",
        "answer": "KESTREL",
        "kind": "exact_word",
    }


# 5 ---------------------------------------------------------------- flowchart
def flowchart():
    fig, ax = plt.subplots(figsize=(6.4, 6.0))

    def diamond(cx, cy, w=1.7, h=0.95):
        ax.add_patch(Polygon([[cx, cy + h / 2], [cx + w / 2, cy],
                              [cx, cy - h / 2], [cx - w / 2, cy]],
                             closed=True, facecolor="#f3e2c0", edgecolor="black"))

    def box(cx, cy, text, w=1.9, h=0.6, rounded=False):
        if rounded:
            ax.add_patch(FancyBboxPatch((cx - w / 2, cy - h / 2), w, h,
                                        boxstyle="round,pad=0.02,rounding_size=0.25",
                                        facecolor="#cfe3f2", edgecolor="black"))
        else:
            ax.add_patch(Rectangle((cx - w / 2, cy - h / 2), w, h,
                                   facecolor="#cfe3f2", edgecolor="black"))
        ax.text(cx, cy, text, ha="center", va="center", fontsize=11)

    def arrow(x1, y1, x2, y2):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="->",
                                     mutation_scale=14, color="black", linewidth=1.2))

    box(0, 5.2, "Start", rounded=True)
    arrow(0, 4.9, 0, 4.4)
    diamond(0, 3.9)                       # decision 1
    ax.text(0, 3.9, "input\nvalid?", ha="center", va="center", fontsize=10)
    arrow(0, 3.42, 0, 2.95)
    diamond(0, 2.45)                      # decision 2
    ax.text(0, 2.45, "stock\n> 0?", ha="center", va="center", fontsize=10)
    arrow(0, 1.97, 0, 1.5)
    diamond(0, 1.0)                       # decision 3
    ax.text(0, 1.0, "credit\nok?", ha="center", va="center", fontsize=10)
    arrow(0, 0.52, 0, 0.1)
    box(0, -0.2, "Ship order", rounded=True)
    arrow(1.0, 3.9, 2.4, 3.9)
    box(3.1, 3.9, "Reject")
    arrow(1.0, 2.45, 2.4, 2.45)
    box(3.1, 2.45, "Backorder")
    arrow(1.0, 1.0, 2.4, 1.0)
    box(3.1, 1.0, "Hold")

    ax.set_xlim(-1.6, 4.3)
    ax.set_ylim(-0.9, 5.7)
    ax.set_aspect("equal")
    ax.axis("off")
    return _save(fig, "v5_flowchart.png"), {
        "question": "How many decision diamonds are in the flowchart? "
                    "Reply with the number only.",
        "answer": "3",
        "kind": "exact_number",
    }


# 6 ------------------------------------------------- free text: describe trend
def trend_free_text():
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
              "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    values = [18, 24, 31, 39, 47, 52, 33, 44, 58, 66, 74, 83]
    fig, ax = plt.subplots(figsize=FIGSIZE)
    ax.plot(months, values, marker="o", color="#2f6f9f", linewidth=2)
    ax.set_title("Monthly throughput")
    ax.set_ylabel("units")
    ax.set_ylim(0, 95)
    ax.grid(alpha=0.25)
    plt.setp(ax.get_xticklabels(), rotation=45)
    return _save(fig, "v6_trend.png"), {
        "question": "Describe the overall trend of this chart in one sentence.",
        "answer": "The values rise across the year from about 18 to about 83, "
                  "with one clear dip in the middle around July before the rise resumes.",
        "kind": "free_text",
    }


def main():
    os.makedirs(OUT, exist_ok=True)
    plt.rcParams.update(BASE_RC)
    builders = [
        ("v1_bar_max", bar_max),
        ("v2_line_crossing", line_crossing),
        ("v3_shape_count", shape_count),
        ("v4_word", rendered_word),
        ("v5_flowchart", flowchart),
        ("v6_trend", trend_free_text),
    ]
    cases = []
    for case_id, fn in builders:
        path, spec = fn()
        cases.append({
            "case_id": case_id,
            "image": os.path.relpath(path, HERE),
            "image_bytes": os.path.getsize(path),
            "question": spec["question"],
            "answer": spec["answer"],
            "kind": spec["kind"],
        })
        print(f"{case_id:<18} {os.path.basename(path):<24} "
              f"{os.path.getsize(path):>7} bytes  answer={spec['answer']!r}")

    with open(os.path.join(OUT, "cases.json"), "w", encoding="utf-8") as f:
        json.dump(cases, f, indent=2)
        f.write("\n")
    print(f"\nwrote {len(cases)} cases to {os.path.join(OUT, 'cases.json')}")


if __name__ == "__main__":
    main()