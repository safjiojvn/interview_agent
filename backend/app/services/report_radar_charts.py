"""将技术/非技术维度分数渲染为雷达图 PNG。"""

from __future__ import annotations

import io
import logging
import time
from pathlib import Path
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


def _render_radar_png_bytes(
    *,
    scores: dict[str, Any],
    keys: list[str],
    label_map: dict[str, str],
    title: str,
    max_r: float = 10.0,
) -> bytes | None:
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

        angles = np.linspace(0, 2 * np.pi, n, endpoint=False)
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

        fig, ax = plt.subplots(figsize=(6.0, 6.0), subplot_kw=dict(projection="polar"))
        # 固定为完整圆形雷达：从顶部开始，顺时针方向。
        ax.set_theta_offset(np.pi / 2.0)
        ax.set_theta_direction(-1)
        ax.set_thetamin(0)
        ax.set_thetamax(360)
        # 视觉优化：柔和背景 + 更清晰的主线与填充
        ax.set_facecolor("#f8fafc")
        ax.plot(
            angles_closed,
            vals_closed,
            "o-",
            linewidth=2.6,
            color="#2563eb",
            markerfacecolor="#1d4ed8",
            markeredgecolor="white",
            markeredgewidth=1.2,
            markersize=6.5,
            zorder=3,
        )
        ax.fill(angles_closed, vals_closed, alpha=0.24, color="#60a5fa", zorder=2)
        ax.set_xticks(angles)
        ax.set_xticklabels(labels, fontsize=12, color="#0f172a")
        ax.set_ylim(0, max_r)
        ax.set_yticks([2, 4, 6, 8, 10])
        ax.set_yticklabels(["2", "4", "6", "8", "10"], fontsize=10, color="#64748b")
        ax.set_rlabel_position(15)
        ax.set_title(title, fontsize=16, fontweight="bold", color="#0f172a", pad=6, y=1.11)
        ax.grid(True, linestyle="--", linewidth=1.0, color="#94a3b8", alpha=0.55)
        ax.spines["polar"].set_color("#334155")
        ax.spines["polar"].set_linewidth(1.2)
        fig.subplots_adjust(top=0.84)

        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=180, facecolor="white")
        plt.close(fig)
        buf.seek(0)
        return buf.read()
    except Exception as e:
        logger.warning("雷达图生成失败: %s", e)
        return None


def _safe_stem(name: str) -> str:
    s = "".join(ch if ch.isalnum() or ch in {"-", "_"} else "_" for ch in (name or "report"))
    return s[:80] or "report"


def _save_png_file(data: bytes, out_file: Path) -> bool:
    try:
        out_file.parent.mkdir(parents=True, exist_ok=True)
        out_file.write_bytes(data)
        return True
    except Exception as e:
        logger.warning("写入雷达图文件失败: %s", e)
        return False


def technical_radar_png(technical_radar: dict[str, Any]) -> bytes | None:
    return _render_radar_png_bytes(
        scores=technical_radar,
        keys=TECHNICAL_DIMS,
        label_map=TECH_LABELS,
        title="技术维度雷达（0~10）",
    )


def nontechnical_radar_png(non_technical_radar: dict[str, Any]) -> bytes | None:
    return _render_radar_png_bytes(
        scores=non_technical_radar,
        keys=NON_TECHNICAL_DIMS,
        label_map=NONTECH_LABELS,
        title="非技术维度雷达（0~10）",
    )


def save_radar_images_and_get_links(
    *,
    session_id: str,
    technical_radar: dict[str, Any],
    non_technical_radar: dict[str, Any],
    assets_dir: Path | None = None,
) -> tuple[str | None, str | None]:
    """保存雷达图 PNG，并返回用于 Markdown 的相对路径链接。"""
    base = assets_dir or (Path(__file__).resolve().parents[2] / ".cache" / "report_assets")
    sid = _safe_stem(session_id)

    tech_bytes = technical_radar_png(technical_radar)
    nontech_bytes = nontechnical_radar_png(non_technical_radar)

    tech_link: str | None = None
    nontech_link: str | None = None

    if tech_bytes:
        tech_name = f"{sid}_technical_radar.png"
        if _save_png_file(tech_bytes, base / tech_name):
            tech_link = f"report_assets/{tech_name}"

    if nontech_bytes:
        nontech_name = f"{sid}_nontechnical_radar.png"
        if _save_png_file(nontech_bytes, base / nontech_name):
            nontech_link = f"report_assets/{nontech_name}"

    return tech_link, nontech_link


def cleanup_report_assets_for_session(
    session_id: str,
    *,
    assets_dir: Path | None = None,
) -> int:
    """删除某个会话对应的雷达图文件，返回删除数量。"""
    base = assets_dir or (Path(__file__).resolve().parents[2] / ".cache" / "report_assets")
    sid = _safe_stem(session_id)
    targets = [
        base / f"{sid}_technical_radar.png",
        base / f"{sid}_nontechnical_radar.png",
    ]
    removed = 0
    for p in targets:
        try:
            if p.exists() and p.is_file():
                p.unlink()
                removed += 1
        except Exception as e:
            logger.warning("删除会话雷达图失败: %s", e)
    return removed


def cleanup_expired_report_assets(
    *,
    ttl_seconds: int = 86400,
    assets_dir: Path | None = None,
) -> int:
    """清理过期雷达图文件，返回删除数量。"""
    base = assets_dir or (Path(__file__).resolve().parents[2] / ".cache" / "report_assets")
    if ttl_seconds <= 0:
        return 0
    if not base.exists() or not base.is_dir():
        return 0
    now = time.time()
    removed = 0
    for p in base.glob("*.png"):
        try:
            age = now - p.stat().st_mtime
            if age >= float(ttl_seconds):
                p.unlink()
                removed += 1
        except Exception as e:
            logger.warning("清理过期雷达图失败: %s", e)
    return removed
