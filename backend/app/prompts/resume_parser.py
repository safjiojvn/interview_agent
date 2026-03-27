"""简历解析相关提示词。"""

from __future__ import annotations


def resume_parser_instructions() -> str:
    return "你是一个专业的简历解析专家。请将简历文本提取为结构化的 JSON 格式。"


def build_resume_structure_prompt(*, resume_text: str) -> str:
    return f"""请将以下简历文本提取为结构化的 JSON 格式。

简历文本：
{resume_text}

请提取以下信息并返回 JSON 格式：
{{
    "name": "姓名",
    "contact": {{
        "phone": "电话",
        "email": "邮箱",
        "address": "地址（可选）"
    }},
    "education": [
        {{
            "school": "学校名称",
            "major": "专业",
            "degree": "学历（本科/硕士/博士）",
            "period": "时间（如：2020-2024）"
        }}
    ],
    "experience": [
        {{
            "company": "公司/项目名称",
            "position": "职位/角色",
            "period": "时间",
            "description": "工作内容/项目描述"
        }}
    ],
    "skills": ["技能1", "技能2", ...],
    "summary": "个人简介或自我评价"
}}

只返回 JSON，不要其他说明文字。如果某项信息不存在，使用空字符串或空数组。"""

