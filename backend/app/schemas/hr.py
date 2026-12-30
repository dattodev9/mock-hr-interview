from datetime import datetime
from typing import Optional, List, Dict
from pydantic import BaseModel, Field

class RoleSummaryResponse(BaseModel):
    id: str
    slug: str
    title: str
    department: str
    total_candidates: int
    pending_scoring: int
    completed_scoring: int

class CandidateSummaryItem(BaseModel):
    id: str
    full_name: str
    email: str
    role_id: str
    role_title: str
    status: str
    progress: str  # e.g., "6/6"
    average_score: Optional[float] = None
    has_overrides: bool = False
    job_status_summary: Dict[str, int]
    submitted_at: Optional[datetime] = None

class ScoringJobInfo(BaseModel):
    id: str
    status: str
    suggested_score: Optional[int] = None
    suggested_reason: Optional[str] = None
    error_message: Optional[str] = None
    retry_count: int = 0

class OverrideInfo(BaseModel):
    id: str
    hr_email: str
    original_score: Optional[int] = None
    override_score: int
    reason: str
    overridden_at: datetime

class AnswerDetailItem(BaseModel):
    answer_id: str
    question_id: str
    question_prompt: str
    input_type: str
    text_content: Optional[str] = None
    audio_url: Optional[str] = None
    duration_seconds: int = 0
    version: int = 1
    scoring_job: Optional[ScoringJobInfo] = None
    effective_score: Optional[int] = None
    override: Optional[OverrideInfo] = None

class CandidateDetailResponse(BaseModel):
    id: str
    full_name: str
    email: str
    role_id: str
    role_title: str
    status: str
    average_score: Optional[float] = None
    answers: List[AnswerDetailItem]

class HROverridePayload(BaseModel):
    override_score: int = Field(ge=1, le=4, description="Score from 1 to 4")
    reason: str = Field(min_length=10, description="Mandatory reason of at least 10 characters")

class HROverrideResponse(BaseModel):
    answer_id: str
    effective_score: int
    overridden_by: str
    overridden_at: datetime

class RetryJobResponse(BaseModel):
    job_id: str
    status: str
    message: str

class HRLoginPayload(BaseModel):
    email: str = Field(min_length=3, max_length=120, pattern=r"^[^@|\s]+@[^@|\s]+$")
    password: str = Field(min_length=1, max_length=200)

class HRLoginResponse(BaseModel):
    token: str
    email: str
