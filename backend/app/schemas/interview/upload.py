"""Upload/parse resume schemas."""

from pydantic import BaseModel, Field

from app.schemas.interview.resume import StructuredResume


class ParseResumeResponse(BaseModel):
    """简历解析响应"""

    structured_resume: StructuredResume = Field(..., description="结构化的简历 JSON")
    raw_text: str = Field(..., description="从文件中提取的原始文本")

