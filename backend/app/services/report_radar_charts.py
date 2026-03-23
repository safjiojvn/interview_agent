"""将技术/非技术维度分数渲染为雷达图 PNG，并以 data URI 形式嵌入 Markdown。"""

from __future__ import annotations

import base64
import io
import logging
from typing import Any

from app.services.evaluator import NON_TECHNICAL_DIMS, TECHNICAL_DIMS

logger = logging.getLogger(__name__)

TECH_LABELS: dict[str, str] = {
    "language_core": "语言核心",
    "data_structure_algorithm": "数据结构与算法",
    "system_design": "系统设计",
    "network_concurrency": "网络与并发",
    "engineering_tools": "工程与工具",
}

NONTECH_LABELS: dict[str, str] = {
    "self_awareness": "自我认知",
    "learning_ability": "学习能力",
    "project_retrospective": "项目复盘",
    "teamwork": "团队协作",
    "stress_resistance": "抗压能力",
}


def _radar_png_data_uri(
    *,
    scores: dict[str, Any],
    keys: list[str],
    label_map: dict[str, str],
    title: str,
    max_r: float = 10.0,
) -> str | None:
    try:
        import numpy as np
        from matplotlib import pyplot as plt
    except ImportError:
        logger.warning("matplotlib/numpy 未安装，跳过雷达图生成。请安装: pip install matplotlib numpy")
        return None

    try:
        vals: list[float] = []
        labels: list[str] = []
        for k in keys:
            raw = scores.get(k, 0)
            try:
                v = float(raw)
            except (TypeError, ValueError):
                v = 0.0
            v = max(0.0, min(max_r, v))
            vals.append(v)
            labels.append(label_map.get(k, k))

        n = len(keys)
        if n < 3:
            return None

        angles = np.linspace(0, 2 * np.pi, n, endpoint=False) + np.pi / 2
        vals_closed = vals + [vals[0]]
        angles_closed = np.concatenate([angles, [angles[0]]])

        plt.rcParams["axes.unicode_minus"] = False
        plt.rcParams["font.sans-serif"] = [
            "Microsoft YaHei",
            "SimHei",
            "PingFang SC",
            "Noto Sans CJK SC",
            "Arial Unicode MS",
            "DejaVu Sans",
        ]

        fig, ax = plt.subplots(figsize=(5.2, 5.2), subplot_kw=dict(projection="polar"))
        ax.plot(angles_closed, vals_closed, "o-", linewidth=2, color="#2563eb")
        ax.fill(angles_closed, vals_closed, alpha=0.22, color="#3b82f6")
        ax.set_xticks(angles)
        ax.set_xticklabels(labels, fontsize=9)
        ax.set_ylim(0, max_r)
        ax.set_yticks([2, 4, 6, 8, 10])
        ax.set_yticklabels(["2", "4", "6", "8", "10"], fontsize=8, color="gray")
        ax.set_title(title, fontsize=12, pad=16)
        ax.grid(True, linestyle="--", alpha=0.5)

        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=120, bbox_inches="tight", facecolor="white")
        plt.close(fig)
        buf.seek(0)
        b64 = base64.b64encode(buf.read()).decode("ascii")
        return f"data:image/png;base64,{b64}"
    except Exception as e:
        logger.warning("雷达图生成失败: %s", e)
        return None


def technical_radar_data_uri(technical_radar: dict[str, Any]) -> str | None:
    return _radar_png_data_uri(
        scores=technical_radar,
        keys=TECHNICAL_DIMS,
        label_map=TECH_LABELS,
        title="技术维度雷达（0~10）",
    )


def nontechnical_radar_data_uri(non_technical_radar: dict[str, Any]) -> str | None:
    return _radar_png_data_uri(
        scores=non_technical_radar,
        keys=NON_TECHNICAL_DIMS,
        label_map=NONTECH_LABELS,
        title="非技术维度雷达（0~10）",
    )
