"""将简历统一为可送入 LLM 的文本。"""

from __future__ import annotations

from typing import Any


def format_resume_for_prompt(resume: str | dict[str, Any] | Any) -> str:
    if isinstance(resume, str):
        return resume

    if hasattr(resume, "model_dump"):
        resume = resume.model_dump()
    elif hasattr(resume, "dict"):
        resume = resume.dict()

    if isinstance(resume, dict):
        parts: list[str] = []
        if resume.get("name"):
            parts.append(f"姓名：{resume['name']}")
        if resume.get("contact"):
            contact = resume["contact"]
            if isinstance(contact, dict):
                if contact.get("phone"):
                    parts.append(f"电话：{contact['phone']}")
                if contact.get("email"):
                    parts.append(f"邮箱：{contact['email']}")
        if resume.get("education"):
            parts.append("\n教育经历：")
            for edu in resume["education"]:
                if isinstance(edu, dict):
                    parts.append(
                        f"  - {edu.get('school', '')} | {edu.get('major', '')} | "
                        f"{edu.get('degree', '')} | {edu.get('period', '')}"
                    )
        if resume.get("experience"):
            parts.append("\n工作/项目经历：")
            for exp in resume["experience"]:
                if isinstance(exp, dict):
                    parts.append(
                        f"  - {exp.get('company', '')} | {exp.get('position', '')} | "
                        f"{exp.get('period', '')}\n    {exp.get('description', '')}"
                    )
        if resume.get("skills"):
            parts.append(f"\n技能：{', '.join(resume['skills'])}")
        if resume.get("summary"):
            parts.append(f"\n个人简介：{resume['summary']}")

        if not parts and resume.get("raw_text"):
            return resume["raw_text"]

        return "\n".join(parts) if parts else str(resume)

    return str(resume)
