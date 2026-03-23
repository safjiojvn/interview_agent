"""将结构化评估结果渲染为 Markdown 报告。

雷达图不内嵌图片：使用占位注释，由 App/Web 解析后在对应位置插入根据
`technical_radar` / `non_technical_radar` 自绘的图表。
"""

from __future__ import annotations

from typing import Any

# 客户端按行查找并替换为雷达图视图（或拆分为多段渲染）
REPORT_RADAR_PLACEHOLDER_TECHNICAL = "<!-- interview-agent-radar:technical -->"
REPORT_RADAR_PLACEHOLDER_NON_TECHNICAL = "<!-- interview-agent-radar:non_technical -->"


def build_interview_report_markdown(data: dict[str, Any]) -> str:
    jd = (data.get("jd") or "").strip()
    resume_url = data.get("resume_url")
    overall = data.get("overall_score", 0)
    tr = data.get("technical_radar") or {}
    nr = data.get("non_technical_radar") or {}
    ab = data.get("ability_analysis") or {}
    dc = data.get("dimension_commentary") or {}
    replay = data.get("interview_replay") or []
    fs = data.get("final_summary") or {}

    lines: list[str] = [
        "# 模拟面试评估报告",
        "",
        "## 1. 面试配置",
        "",
        f"- **岗位描述**：\n\n```text\n{jd[:8000]}\n```",
        "",
    ]
    if resume_url:
        lines.append(f"- **简历链接**：{resume_url}")
    else:
        lines.append("- **简历链接**：未提供")
    lines.extend(["", "---", ""])

    lines.append("## 2. 逐题复盘")
    lines.append("")
    for i, item in enumerate(replay, 1):
        q = item.get("question", "")
        summ = item.get("answer_summary", "")
        sc = item.get("score", 0)
        imp = item.get("improvement_suggestion", "")
        ev = item.get("evaluation", "")
        opt = item.get("optimization_note", "")
        lines.append(f"### 第 {i} 题")
        lines.append("")
        lines.append(f"**题目**：{q}")
        lines.append("")
        lines.append(f"**回答摘要**：{summ}")
        lines.append("")
        if ev:
            lines.append(f"**评估要点**：{ev}")
            lines.append("")
        lines.append(f"**本题得分**：{sc}")
        lines.append("")
        lines.append(f"**优化建议**：{imp}")
        if opt:
            lines.append("")
            lines.append(f"**综合说明**：{opt}")
        lines.extend(["", "---", ""])

    lines.extend(
        [
            "## 3. 总体评分与评价",
            "",
            f"- **综合得分（0~100）**：**{overall}**",
            "",
            f"**总体评价**：{fs.get('total_comment', '')}",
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
            REPORT_RADAR_PLACEHOLDER_TECHNICAL,
            "",
            "*（此处由客户端根据 `technical_radar` 绘制并插入雷达图；下方为各维度分数。）*",
            "",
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
            dc.get("technical_overview", ""),
            "",
            "### 非技术维度雷达图",
            "",
            REPORT_RADAR_PLACEHOLDER_NON_TECHNICAL,
            "",
            "*（此处由客户端根据 `non_technical_radar` 绘制并插入雷达图；下方为各维度分数。）*",
            "",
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
    lines.extend(["", dc.get("non_technical_overview", ""), "", "---", "", "## 5. 各维度简评", ""])

    ab_t = ab.get("technical") or {}
    ab_n = ab.get("non_technical") or {}
    lines.append("### 技术维度")
    lines.append("")
    for k, label in tech_labels.items():
        lines.append(f"- **{label}**：{ab_t.get(k, '')}")
    lines.extend(["", "### 非技术维度", ""])
    for k, label in ntech_labels.items():
        lines.append(f"- **{label}**：{ab_n.get(k, '')}")

    lines.extend(
        [
            "",
            "---",
            "",
            "## 6. 综合建议",
            "",
            fs.get("comprehensive_suggestions", ""),
            "",
        ]
    )
    return "\n".join(lines).strip()
