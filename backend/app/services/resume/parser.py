"""Resume parsing service (PDF -> text -> structured JSON)."""

from __future__ import annotations

import io
import json
import os
from typing import TYPE_CHECKING, Any

from dotenv import load_dotenv

try:
    import pdfplumber

    _PDF_AVAILABLE = True
except ImportError:
    pdfplumber = None  # type: ignore[assignment]
    _PDF_AVAILABLE = False

if TYPE_CHECKING:
    from agno.agent import Agent  # pragma: no cover
else:
    Agent = Any  # type: ignore[misc,assignment]


_resume_agent: Agent | None = None


def _init_resume_agent() -> Agent | None:
    global _resume_agent
    if _resume_agent is not None:
        return _resume_agent

    load_dotenv()
    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        return None

    try:
        from agno.agent import Agent  # type: ignore
        from agno.models.deepseek import DeepSeek  # type: ignore
    except Exception:
        return None

    try:
        model = DeepSeek(id="deepseek-chat", api_key=api_key, timeout=10)
        _resume_agent = Agent(
            name="ResumeParser",
            model=model,
            instructions="你是一个专业的简历解析专家。请将简历文本提取为结构化的 JSON 格式。",
        )
        return _resume_agent
    except Exception:
        return None


def _extract_text_with_pdfplumber(file_content: bytes) -> str:
    """使用 pdfplumber 提取 PDF 文本（可能因字体不完整而失败）。"""
    text_parts: list[str] = []
    with pdfplumber.open(io.BytesIO(file_content)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
    return "\n\n".join(text_parts)


def _extract_text_with_pypdf(file_content: bytes) -> str:
    """使用 PyPDF2/pypdf 作为 pdfplumber 的备选提取器。"""
    try:
        from pypdf import PdfReader
    except ImportError:
        try:
            from PyPDF2 import PdfReader
        except ImportError:
            raise RuntimeError("PDF 解析失败且缺少备选引擎（pypdf）。请安装：pip install pypdf")

    text_parts: list[str] = []
    reader = PdfReader(io.BytesIO(file_content))
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            text_parts.append(page_text)
    return "\n\n".join(text_parts)


def parse_pdf(file_content: bytes) -> str:
    if not _PDF_AVAILABLE:
        raise RuntimeError("PDF 解析功能不可用。请安装 pdfplumber: pip install pdfplumber")

    try:
        return _extract_text_with_pdfplumber(file_content)
    except Exception as pdfplumber_error:
        err_msg = str(pdfplumber_error)
        if "FontBBox" in err_msg or "cannot be parsed as" in err_msg:
            try:
                return _extract_text_with_pypdf(file_content)
            except Exception as pypdf_error:
                raise RuntimeError(
                    f"PDF 字体信息损坏（{err_msg}），备选解析也失败：{pypdf_error}"
                ) from pdfplumber_error
        raise RuntimeError(f"PDF 解析失败: {err_msg}") from pdfplumber_error


def extract_text_from_file(file_content: bytes, file_type: str) -> str:
    file_type_lower = file_type.lower()
    if "pdf" in file_type_lower or file_type_lower.endswith(".pdf"):
        return parse_pdf(file_content)

    raise ValueError(
        f"不支持的文件类型: {file_type}\n\n"
        "目前仅支持 PDF 格式的简历文件。\n"
        "请将简历转换为 PDF 格式后重新上传。"
    )


def structure_resume_text(resume_text: str) -> dict[str, Any]:
    agent = _init_resume_agent()
    if agent is None:
        return {
            "raw_text": resume_text,
            "name": "",
            "contact": {},
            "education": [],
            "experience": [],
            "skills": [],
            "summary": "",
        }

    prompt = f"""请将以下简历文本提取为结构化的 JSON 格式。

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

    try:
        response = agent.run(prompt)
        json_str = (response.content or "").strip()

        if json_str.startswith("```json"):
            json_str = json_str[7:]
        if json_str.startswith("```"):
            json_str = json_str[3:]
        if json_str.endswith("```"):
            json_str = json_str[:-3]
        json_str = json_str.strip()

        structured = json.loads(json_str)
        structured["raw_text"] = resume_text
        return structured
    except json.JSONDecodeError as e:
        return {
            "raw_text": resume_text,
            "name": "",
            "contact": {},
            "education": [],
            "experience": [],
            "skills": [],
            "summary": "",
            "parse_error": f"JSON 解析失败: {str(e)}",
        }
    except Exception as e:
        raise RuntimeError(f"简历结构化提取失败: {str(e)}") from e


def parse_resume_file(file_content: bytes, file_type: str) -> dict[str, Any]:
    resume_text = extract_text_from_file(file_content, file_type)
    structured_resume = structure_resume_text(resume_text)
    return structured_resume

