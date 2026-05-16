"""HTTP 请求/响应 Pydantic 模型（按主题拆分为 resume / session / evaluation / upload）。"""

from app.schemas.evaluation import (
    AbilityAnalysis,
    DimensionCommentary,
    FinalSummary,
    InterviewEvaluationResponse,
    InterviewReplayItem,
    NonTechnicalRadar,
    TechnicalRadar,
)
from app.schemas.resume import (
    ContactInfo,
    EducationItem,
    ExperienceItem,
    StructuredResume,
)
from app.schemas.session import (
    CreateSessionRequest,
    CreateSessionResponse,
    EvaluationResult,
    NextQuestionRequest,
    NextQuestionResponse,
    SessionSummaryResponse,
)
from app.schemas.upload import ParseResumeResponse

__all__ = [
    "ContactInfo",
    "EducationItem",
    "ExperienceItem",
    "StructuredResume",
    "ParseResumeResponse",
    "CreateSessionRequest",
    "CreateSessionResponse",
    "EvaluationResult",
    "NextQuestionRequest",
    "NextQuestionResponse",
    "SessionSummaryResponse",
    "TechnicalRadar",
    "NonTechnicalRadar",
    "AbilityAnalysis",
    "DimensionCommentary",
    "InterviewReplayItem",
    "FinalSummary",
    "InterviewEvaluationResponse",
]
