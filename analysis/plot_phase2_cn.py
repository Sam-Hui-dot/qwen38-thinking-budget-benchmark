"""从冻结 Phase 2 JSONL 重新计算并导出四张中文统计图。

纯离线脚本：不导入 runner，不包含网络调用，不修改输入数据。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import statistics as stats
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap


FROZEN_RAW_SHA256 = "FEB44260B013A0416729DFE2C71E32660B80C75A4A587F52577A14EC1A64A4CA"
CONDITIONS = ("A", "B", "C")
TASKS = tuple([f"C{i}" for i in range(1, 7)] + [f"R{i}" for i in range(1, 4)] + [f"S{i}" for i in range(1, 4)])
COLORS = {"A": "#4C78A8", "B": "#F2B134", "C": "#E07A5F"}
Z95 = 1.959963984540054


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def load_rows(path: Path, require_frozen_hash: bool) -> list[dict]:
    if require_frozen_hash and sha256(path) != FROZEN_RAW_SHA256:
        raise SystemExit("输入文件与冻结 Phase 2 raw SHA-256 不一致")
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    combos = {(r["task_id"], r["condition"], r["repetition"]) for r in rows}
    expected = {(task, condition, rep) for task in TASKS for condition in CONDITIONS for rep in (1, 2)}
    if len(rows) != 72 or combos != expected:
        raise SystemExit("输入必须是完整、唯一的 12×3×2 Phase 2 数据")
    return rows


def wilson(successes: int, n: int) -> tuple[float, float]:
    p = successes / n
    denominator = 1 + Z95 * Z95 / n
    center = (p + Z95 * Z95 / (2 * n)) / denominator
    half = Z95 * math.sqrt(p * (1 - p) / n + Z95 * Z95 / (4 * n * n)) / denominator
    return center - half, center + half


def summaries(rows: list[dict]):
    overall = {}
    for condition in CONDITIONS:
        subset = [r for r in rows if r["condition"] == condition]
        successes = sum(bool(r["success"]) for r in subset)
        overall[condition] = {
            "n": len(subset),
            "successes": successes,
            "rate": successes / len(subset),
            "wilson": wilson(successes, len(subset)),
            "total_median": stats.median(r["total_tokens"] for r in subset),
            "latency_median": stats.median(r["latency_ms"] for r in subset),
        }
    by_category = {}
    for category in ("coding", "reasoning", "structured"):
        for condition in CONDITIONS:
            subset = [r for r in rows if r["category"] == category and r["condition"] == condition]
            successes = sum(bool(r["success"]) for r in subset)
            by_category[(category, condition)] = {"n": len(subset), "successes": successes, "rate": successes / len(subset)}
    heatmap = {(task, condition): sum(bool(r["success"]) for r in rows if r["task_id"] == task and r["condition"] == condition) for task in TASKS for condition in CONDITIONS}
    return overall, by_category, heatmap


def configure_style() -> None:
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Microsoft YaHei", "SimHei", "DengXian", "DejaVu Sans"],
        "axes.unicode_minus": False,
        "font.size": 10.5,
        "axes.titleweight": "bold",
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "savefig.facecolor": "white",
        "figure.dpi": 150,
        "savefig.dpi": 220,
    })


def render(rows: list[dict], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    configure_style()
    overall, by_category, heatmap = summaries(rows)

    # 图 1：与英文版完全相同的数据范围和 Wilson 95% CI。
    fig, ax = plt.subplots(figsize=(8.6, 5.4))
    xs = list(range(3))
    rates = [overall[c]["rate"] * 100 for c in CONDITIONS]
    lows = [(overall[c]["rate"] - overall[c]["wilson"][0]) * 100 for c in CONDITIONS]
    highs = [(overall[c]["wilson"][1] - overall[c]["rate"]) * 100 for c in CONDITIONS]
    bars = ax.bar(xs, rates, color=[COLORS[c] for c in CONDITIONS], edgecolor="#263238", linewidth=.8)
    ax.errorbar(xs, rates, yerr=[lows, highs], fmt="none", ecolor="#263238", capsize=5, linewidth=1.2)
    ax.set_xticks(xs, ["A · 关闭 Thinking", "B · 4K", "C · 16K"])
    ax.set_ylabel("机器判定通过率（%）")
    ax.set_ylim(0, 100)
    ax.set_title("不同 Thinking 条件下的总体通过率", pad=30)
    ax.text(0, 1.01, "每个条件 24 次观测；误差线为 Wilson 95% 置信区间", transform=ax.transAxes, color="#546E7A")
    ax.grid(axis="y", color="#DDE3E8", linewidth=.8); ax.set_axisbelow(True)
    for bar, condition in zip(bars, CONDITIONS):
        item = overall[condition]
        ax.text(bar.get_x()+bar.get_width()/2, bar.get_height()+3, f"{item['successes']}/{item['n']}\n{item['rate']*100:.1f}%", ha="center", va="bottom")
    fig.tight_layout(); fig.savefig(output_dir / "fig01_success_rate_cn.png", bbox_inches="tight"); plt.close(fig)

    # 图 2：三个类别的条件内通过率。
    fig, ax = plt.subplots(figsize=(9.2, 5.7))
    categories = ("coding", "reasoning", "structured")
    category_labels = ("编程 / 调试", "推理 / 规划", "结构化 / 办公")
    centers = list(range(3)); width = .23
    for j, condition in enumerate(CONDITIONS):
        values = [by_category[(category, condition)]["rate"] * 100 for category in categories]
        bars = ax.bar([x + (j-1)*width for x in centers], values, width, label=condition, color=COLORS[condition], edgecolor="#263238", linewidth=.6)
        for bar, category in zip(bars, categories):
            item = by_category[(category, condition)]
            ax.text(bar.get_x()+bar.get_width()/2, bar.get_height()+2, f"{item['successes']}/{item['n']}", ha="center", fontsize=8.5)
    ax.set_xticks(centers, [f"{label}\n（每条件 n={12 if category == 'coding' else 6}）" for label, category in zip(category_labels, categories)])
    ax.set_ylabel("机器判定通过率（%）"); ax.set_ylim(0, 112)
    ax.set_title("不同任务类别的 A/B/C 通过率", pad=30)
    ax.text(0, 1.01, "类别切片样本较小，仅作描述性比较；柱顶标注通过数", transform=ax.transAxes, color="#546E7A")
    ax.legend(title="实验条件", ncol=3, frameon=False, loc="upper left")
    ax.grid(axis="y", color="#DDE3E8", linewidth=.8); ax.set_axisbelow(True)
    fig.tight_layout(); fig.savefig(output_dir / "fig02_success_by_category_cn.png", bbox_inches="tight"); plt.close(fig)

    # 图 3：中位 total token、通过率和中位延迟。
    fig, ax = plt.subplots(figsize=(8.6, 5.6))
    for condition in CONDITIONS:
        item = overall[condition]
        x, y = item["total_median"], item["rate"] * 100
        ax.scatter(x, y, s=190, color=COLORS[condition], edgecolor="#263238", linewidth=1, zorder=3)
        if condition == "C":
            offset, align = (-120, 10), "left"
        else:
            offset, align = (8, 8), "left"
        ax.annotate(f"{condition}：{y:.1f}%\n中位延迟 {item['latency_median']/1000:.1f} 秒", (x, y), xytext=offset, textcoords="offset points", ha=align)
    ax.plot([overall[c]["total_median"] for c in CONDITIONS], [overall[c]["rate"]*100 for c in CONDITIONS], color="#90A4AE", linewidth=1, zorder=1)
    ax.set_xlabel("每次观测的中位总 Token")
    ax.set_ylabel("机器判定通过率（%）")
    ax.set_title("质量—Token—延迟权衡", pad=30)
    ax.text(0, 1.01, "每个点汇总 24 次观测；点旁标注中位延迟", transform=ax.transAxes, color="#546E7A")
    ax.set_xlim(left=0); ax.set_ylim(0, 75)
    ax.grid(color="#DDE3E8", linewidth=.8); ax.set_axisbelow(True)
    fig.tight_layout(); fig.savefig(output_dir / "fig03_quality_cost_tradeoff_cn.png", bbox_inches="tight"); plt.close(fig)

    # 图 4：12×3，两次重复的通过数。
    values = [[heatmap[(task, condition)] for condition in CONDITIONS] for task in TASKS]
    fig, ax = plt.subplots(figsize=(7.4, 8.0))
    ax.imshow(values, cmap=ListedColormap(["#ECEFF1", "#F2B134", "#4C78A8"]), vmin=0, vmax=2, aspect="auto")
    ax.set_xticks(range(3), ["A · 关闭", "B · 4K", "C · 16K"]); ax.set_yticks(range(12), TASKS)
    ax.set_title("12 个任务在三种条件下的重复结果", pad=30)
    ax.text(0, 1.015, "单元格为两次重复中的通过次数：灰=0、金=1、蓝=2", transform=ax.transAxes, color="#546E7A")
    for i in range(12):
        for j in range(3):
            ax.text(j, i, f"{values[i][j]}/2", ha="center", va="center", color="white" if values[i][j] == 2 else "#263238", fontweight="bold")
    ax.set_xticks([-.5,.5,1.5,2.5], minor=True); ax.set_yticks([x-.5 for x in range(13)], minor=True)
    ax.grid(which="minor", color="white", linewidth=2); ax.tick_params(which="minor", bottom=False, left=False)
    fig.tight_layout(); fig.savefig(output_dir / "fig04_task_heatmap_cn.png", bbox_inches="tight"); plt.close(fig)


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=root / "results" / "phase2_results.jsonl")
    parser.add_argument("--output-dir", type=Path, default=root / "article_assets")
    parser.add_argument("--allow-sanitized", action="store_true", help="允许公开脱敏数据（不要求原 raw 哈希，但仍检查 72 个组合）")
    args = parser.parse_args()
    rows = load_rows(args.input, require_frozen_hash=not args.allow_sanitized)
    render(rows, args.output_dir)
    print(json.dumps({"offline_only": True, "figures": 4, "input_rows": len(rows)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
