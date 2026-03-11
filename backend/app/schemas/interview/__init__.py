"""Interview domain Pydantic schemas."""

from app.schemas.interview.analysis import AnalyzeAnswerReportRequest, AnalyzeAnswerReportResponse
from app.schemas.interview.evaluation import (
    AbilityAnalysis,
    FinalSummary,
    InterviewEvaluationResponse,
    InterviewReplayItem,
    NonTechnicalRadar,
    TechnicalRadar,
)
from app.schemas.interview.resume import (
    ContactInfo,
    EducationItem,
    ExperienceItem,
    StructuredResume,
)
from app.schemas.interview.session import (
    CreateSessionRequest,
    CreateSessionResponse,
    NextQuestionRequest,
    NextQuestionResponse,
    SessionSummaryResponse,
)
from app.schemas.interview.stubs import EmotionResultStub, FollowUpRequest, FollowUpResponse
from app.schemas.interview.upload import ParseResumeResponse

__all__ = [
    # resume
    "ContactInfo",
    "EducationItem",
    "ExperienceItem",
    "StructuredResume",
    # analysis
    "AnalyzeAnswerReportRequest",
    "AnalyzeAnswerReportResponse",
    # stubs
    "EmotionResultStub",
    "FollowUpRequest",
    "FollowUpResponse",
    # upload
    "ParseResumeResponse",
    # session
    "CreateSessionRequest",
    "CreateSessionResponse",
    "NextQuestionRequest",
    "NextQuestionResponse",
    "SessionSummaryResponse",
    # evaluation
    "TechnicalRadar",
    "NonTechnicalRadar",
    "AbilityAnalysis",
    "InterviewReplayItem",
    "FinalSummary",
    "InterviewEvaluationResponse",
]

