"""会话创建、答题、摘要等请求/响应模型。"""

from typing import Any, Literal

from pydantic import BaseModel, Field

from app.schemas.resume import StructuredResume


class CreateSessionRequest(BaseModel):
    jd: str = Field(..., description="岗位描述（JD）")
    resume: str | StructuredResume | dict[str, Any] = Field(
        ...,
        description="候选人简历（字符串或结构化 JSON）",
    )
    resume_url: str | None = Field(default=None, description="简历链接（展示于报告）")
    pressure_mode: Literal["gentle", "normal", "stress"] | None = Field(
        default=None,
        description="语气模式：gentle / normal / stress，默认 normal",
    )
    interview_mode: Literal["full", "practice"] = Field(
        default="full",
        description="全真模式：仅依据 JD+简历，不利用历史薄弱点；练习模式：结合 Postgres 中积累的薄弱维度与 MySQL 题库定向出题",
    )
    job_id: str | None = Field(
        default=None,
        description="可选：关联用户在服务端保存的岗位（POST /api/user/jobs），用于按岗统计",
    )


class CreateSessionResponse(BaseModel):
    session_id: str = Field(..., description="会话 ID")
    first_question: str = Field(
        ...,
        description="第一题：开场欢迎语（含「欢迎参加本次……的面试」）+ 请候选人自我介绍",
    )
    interview_mode: str = Field(
        default="full",
        description="与请求一致：full 全真 / practice 练习",
    )
    phase: str = Field(
        ...,
        description="当前环节：创建后为 self_intro（欢迎与自我介绍）；答题后进入 technical_rag 等",
    )


class NextQuestionRequest(BaseModel):
    session_id: str = Field(..., description="会话 ID")
    user_answer: str = Field(..., description="对上一题的回答")


class NextQuestionResponse(BaseModel):
    question: str = Field(..., description="下一题或结束提示")
    question_number: int = Field(..., description="当前已累计题目数")
    is_follow_up: bool = Field(
        default=False,
        description=(
            "是否为追问：项目深挖以服务端判定为准——承接上一轮同一项目/话题的深挖为 true，"
            "新开一段项目经历的首问为 false；情景故事第 2 轮及以后同线深挖为 true；"
            "技术/行为 RAG、首轮情景题为 false"
        ),
    )
    interview_ended: bool = Field(default=False, description="面试是否结束")
    end_message: str | None = Field(default=None, description="结束语")
    phase: str = Field(default="", description="当前环节")


class SessionSummaryResponse(BaseModel):
    session_id: str = Field(..., description="会话 ID")
    jd: str = Field(..., description="岗位描述")
    resume_url: str | None = Field(default=None, description="简历链接")
    interview_mode: str = Field(default="full", description="全真或练习")
    phase: str = Field(..., description="当前环节")
    question_count: int = Field(..., description="问题总数")
    created_at: str = Field(..., description="创建时间")
    updated_at: str = Field(..., description="更新时间")
    qa_history: list[dict[str, Any]] = Field(..., description="问答与异步评估")
