"""将结构化评估结果渲染为 Markdown 报告（内嵌雷达图）。"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from app.services.report_radar_charts import save_radar_images_and_get_links


def build_interview_report_markdown(data: dict[str, Any]) -> str:
    jd = (data.get("jd") or "").strip()
    # 手机端展示：报告 Markdown 中不再展示简历链接（避免冗余/隐私）。
    overall = data.get("overall_score", 0)
    tr = data.get("technical_radar") or {}
    nr = data.get("non_technical_radar") or {}
    ab = data.get("ability_analysis") or {}
    dc = data.get("dimension_commentary") or {}
    replay = data.get("interview_replay") or []
    fs = data.get("final_summary") or {}
    sid = str(data.get("session_id") or "report_preview")
    pressure_mode = str(data.get("pressure_mode") or "normal").strip().lower()

    def _rewrite_pronouns(text: str) -> str:
        """保留评估原始人称：报告统一使用第三人称（候选人）。"""
        return str(text or "")

    def _pressure_mode_zh(mode: str) -> str:
        mapping = {
            "gentle": "温和模式",
            "normal": "标准模式",
            "stress": "高压模式",
        }
        return mapping.get(mode, "标准模式")

    def _radar_image_lines(link: str | None, alt: str) -> list[str]:
        if not link:
            return ["*（雷达图生成失败或依赖缺失，未能生成图片文件。）*", ""]
        return [f"![{alt}]({link})", ""]

    assets_dir = Path(__file__).resolve().parents[2] / ".cache" / "report_assets"
    tech_link, nontech_link = save_radar_images_and_get_links(
        session_id=sid,
        technical_radar=tr,
        non_technical_radar=nr,
        assets_dir=assets_dir,
    )

    lines: list[str] = [
        "# 模拟面试评估报告",
        "",
        "## 1. 面试配置",
        "",
        f"- **压力模式**：{_pressure_mode_zh(pressure_mode)}",
        "",
        f"- **岗位描述**：\n\n```text\n{jd[:8000]}\n```",
        "",
    ]
    lines.extend(["", "---", ""])

    lines.append("## 2. 逐题复盘")
    lines.append("")
    for i, item in enumerate(replay, 1):
        lines.append(f"### 第 {i} 题")
        lines.append("")
        segs = item.get("segments")
        if isinstance(segs, list) and segs:
            qm = item.get("question", "")
            am = _rewrite_pronouns(item.get("answer", ""))
            scm = item.get("score", 0)
            evm = _rewrite_pronouns(item.get("evaluation", ""))
            impm = _rewrite_pronouns(item.get("improvement", ""))
            lines.append("#### 主问")
            lines.append("")
            lines.append(f"**题目**：{qm}")
            lines.append("")
            lines.append("**回答全文**：")
            lines.append("")
            lines.append(f"```text\n{am}\n```")
            lines.append("")
            lines.append(f"**评估要点**：{evm}")
            lines.append("")
            lines.append(f"**本题得分**：{scm}")
            lines.append("")
            lines.append(f"**优化建议**：{impm}")
            lines.append("")
            for j, seg in enumerate(segs, start=1):
                sq = _rewrite_pronouns(seg.get("question", ""))
                sa = _rewrite_pronouns(seg.get("answer", ""))
                s_ev = _rewrite_pronouns(seg.get("evaluation", ""))
                s_imp = _rewrite_pronouns(seg.get("improvement", ""))
                s_sc = seg.get("score", 0)
                lines.append(f"#### 追问 {j}")
                lines.append("")
                lines.append(f"**题目**：{sq}")
                lines.append("")
                lines.append("**回答全文**：")
                lines.append("")
                lines.append(f"```text\n{sa}\n```")
                lines.append("")
                lines.append(f"**评估要点**：{s_ev}")
                lines.append("")
                lines.append(f"**本题得分**：{s_sc}")
                lines.append("")
                lines.append(f"**优化建议**：{s_imp}")
                lines.append("")
            lines.extend(["", "---", ""])
            continue
        q = item.get("question", "")
        ans = _rewrite_pronouns(item.get("answer", ""))
        sc = item.get("score", 0)
        imp = _rewrite_pronouns(item.get("improvement", ""))
        ev = _rewrite_pronouns(item.get("evaluation", ""))
        lines.append(f"**题目**：{q}")
        lines.append("")
        lines.append("**回答全文**：")
        lines.append("")
        lines.append(f"```text\n{ans}\n```")
        lines.append("")
        lines.append(f"**评估要点**：{ev}")
        lines.append("")
        lines.append(f"**本题得分**：{sc}")
        lines.append("")
        lines.append(f"**优化建议**：{imp}")
        lines.extend(["", "---", ""])

    lines.extend(
        [
            "## 3. 总体评分与评价",
            "",
            f"- **综合得分（0~100）**：**{overall}**",
            "",
            f"**总体评价**：{_rewrite_pronouns(fs.get('total_comment', ''))}",
            "",
            "---",
            "",
            "## 4. 维度评分（雷达图）",
            "",
        ]
    )

    lines.extend(
        [
            "### 技术维度雷达图",
            "",
            *_radar_image_lines(tech_link, "技术维度雷达图"),
            "#### 技术维度分数（0~10）",
            "",
        ]
    )
    tech_labels = {
        "language_core": "语言核心",
        "data_structure_algorithm": "数据结构与算法",
        "system_design": "系统设计",
        "network_concurrency": "网络与并发",
        "engineering_tools": "工程与工具",
    }
    for k, label in tech_labels.items():
        lines.append(f"- **{label}**：{tr.get(k, 0)}")
    lines.extend(
        [
            "",
            _rewrite_pronouns(dc.get("technical_overview", "")),
            "",
            "### 非技术维度雷达图",
            "",
            *_radar_image_lines(nontech_link, "非技术维度雷达图"),
            "#### 非技术维度分数（0~10）",
            "",
        ]
    )
    ntech_labels = {
        "self_awareness": "自我认知",
        "learning_ability": "学习能力",
        "project_retrospective": "项目复盘",
        "teamwork": "团队协作",
        "stress_resistance": "抗压能力",
    }
    for k, label in ntech_labels.items():
        lines.append(f"- **{label}**：{nr.get(k, 0)}")
    lines.extend(
        [
            "",
            _rewrite_pronouns(dc.get("non_technical_overview", "")),
            "",
            "---",
            "",
            "## 5. 各维度简评",
            "",
        ]
    )

    ab_t = ab.get("technical") or {}
    ab_n = ab.get("non_technical") or {}
    lines.append("### 技术维度")
    lines.append("")
    for k, label in tech_labels.items():
        lines.append(f"- **{label}**：{_rewrite_pronouns(ab_t.get(k, ''))}")
    lines.extend(["", "### 非技术维度", ""])
    for k, label in ntech_labels.items():
        lines.append(f"- **{label}**：{_rewrite_pronouns(ab_n.get(k, ''))}")

    lines.extend(
        [
            "",
            "---",
            "",
            "## 6. 综合建议",
            "",
            _rewrite_pronouns(fs.get("comprehensive_suggestions", "")),
            "",
        ]
    )
    return "\n".join(lines).strip()
