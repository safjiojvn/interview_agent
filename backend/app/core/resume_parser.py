"""
简历解析模块：支持 PDF 格式的简历解析（后续可以添加图片识别）
- PDF 解析：提取文本内容
- 结构化提取：使用 AI Agent 将文本转换为结构化 JSON
"""
from __future__ import annotations
import io
import json
import os
from typing import Any

from agno.agent import Agent
from agno.models.deepseek import DeepSeek
from dotenv import load_dotenv

# PDF 解析
try:
    import pdfplumber  #pdfplumber: 强大的PDF文本提取库
    _PDF_AVAILABLE = True
except ImportError:
    pdfplumber = None  # type: ignore[assignment]
    _PDF_AVAILABLE = False


# 模块级 Agent 单例（用于结构化提取）
_resume_agent: Agent | None = None


def _init_resume_agent() -> Agent | None:
    """初始化简历结构化提取 Agent。"""
    global _resume_agent
    if _resume_agent is not None:
        return _resume_agent
    
    load_dotenv()
    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        return None
    
    try:
        model = DeepSeek(id="deepseek-chat", api_key=api_key)
        _resume_agent = Agent(
            name="ResumeParser",
            model=model,
            instructions="你是一个专业的简历解析专家。请将简历文本提取为结构化的 JSON 格式。",
        )
        return _resume_agent
    except Exception:
        return None


def parse_pdf(file_content: bytes) -> str:
    """
    解析 PDF 文件，提取文本内容。
    
    Args:
        file_content: PDF 文件的二进制内容
        
    Returns:
        提取的文本内容
        
    Raises:
        RuntimeError: 如果 PDF 解析库未安装或解析失败
    """
    if not _PDF_AVAILABLE:
        raise RuntimeError(
            "PDF 解析功能不可用。请安装 pdfplumber: pip install pdfplumber"
        )
    
    try:
        text_parts = []
        with pdfplumber.open(io.BytesIO(file_content)) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
        return "\n\n".join(text_parts)
    except Exception as e:
        raise RuntimeError(f"PDF 解析失败: {str(e)}") from e


def extract_text_from_file(file_content: bytes, file_type: str) -> str:
    """
    根据文件类型提取文本内容。
    仅支持 PDF 格式。
    
    Args:
        file_content: 文件二进制内容
        file_type: 文件类型（MIME type 或扩展名），如 'application/pdf', 'pdf'
        
    Returns:
        提取的文本内容
        
    Raises:
        ValueError: 如果文件类型不是 PDF
    """
    file_type_lower = file_type.lower()
    
    # 仅支持 PDF 文件
    if 'pdf' in file_type_lower or file_type_lower.endswith('.pdf'):
        return parse_pdf(file_content)
    
    # 其他格式不支持
    raise ValueError(
        f"不支持的文件类型: {file_type}\n\n"
        "目前仅支持 PDF 格式的简历文件。\n"
        "请将简历转换为 PDF 格式后重新上传。"
    )


def structure_resume_text(resume_text: str) -> dict[str, Any]:
    """
    使用 AI Agent 将简历文本转换为结构化 JSON。
    
    Args:
        resume_text: 从 PDF 中提取的原始文本
        
    Returns:
        结构化的简历 JSON 字典，包含：
        - name: 姓名
        - contact: 联系方式（电话、邮箱等）
        - education: 教育经历
        - experience: 工作/项目经历
        - skills: 技能列表
        - summary: 个人简介/自我评价
        - raw_text: 原始文本（保留）
    """
    agent = _init_resume_agent()
    if agent is None:
        # 如果 Agent 不可用，返回原始文本的简单结构化版本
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
        
        # 尝试解析 JSON（Agent 可能返回带 markdown 代码块的 JSON）
        if json_str.startswith("```json"):
            json_str = json_str[7:]
        if json_str.startswith("```"):
            json_str = json_str[3:]
        if json_str.endswith("```"):
            json_str = json_str[:-3]
        json_str = json_str.strip()
        
        structured = json.loads(json_str)
        
        # 确保包含原始文本
        structured["raw_text"] = resume_text
        
        return structured
    except json.JSONDecodeError as e:
        # 如果 JSON 解析失败，返回原始文本的结构化版本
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
    """
    解析简历文件（仅支持 PDF），返回结构化 JSON。
    
    Args:
        file_content: 文件二进制内容
        file_type: 文件类型（MIME type 或扩展名）
        
    Returns:
        结构化的简历 JSON 字典
    """
    # 1. 提取文本
    resume_text = extract_text_from_file(file_content, file_type)
    
    # 2. 结构化提取
    structured_resume = structure_resume_text(resume_text)
    
    return structured_resume
