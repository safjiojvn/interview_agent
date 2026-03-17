"""Resume-related schemas."""

from pydantic import BaseModel, Field


class ContactInfo(BaseModel):
    """联系方式"""

    phone: str | None = Field(default=None, description="电话")
    email: str | None = Field(default=None, description="邮箱")
    address: str | None = Field(default=None, description="地址")


class EducationItem(BaseModel):
    """教育经历"""

    school: str = Field(..., description="学校名称")
    major: str = Field(..., description="专业")
    degree: str = Field(..., description="学历（本科/硕士/博士）")
    period: str = Field(..., description="时间（如：2020-2024）")


class ExperienceItem(BaseModel):
    """工作/项目经历"""

    company: str = Field(..., description="公司/项目名称")
    position: str = Field(..., description="职位/角色")
    period: str = Field(..., description="时间")
    description: str = Field(..., description="工作内容/项目描述")


class StructuredResume(BaseModel):
    """结构化的简历 JSON"""

    name: str = Field(default="", description="姓名")
    contact: ContactInfo = Field(default_factory=ContactInfo, description="联系方式")
    education: list[EducationItem] = Field(default_factory=list, description="教育经历")
    experience: list[ExperienceItem] = Field(default_factory=list, description="工作/项目经历")
    skills: list[str] = Field(default_factory=list, description="技能列表")
    summary: str = Field(default="", description="个人简介或自我评价")
    raw_text: str = Field(default="", description="原始文本（保留）")

