from typing import Optional, List
from pydantic import BaseModel

class CandidatePublicInfo(BaseModel):
    id: str
    full_name: str
    role_title: str

class QuestionPublicInfo(BaseModel):
    id: str
    order_index: int
    total_questions: int
    prompt: str

class InterviewSessionResponse(BaseModel):
    candidate: CandidatePublicInfo
    current_question: Optional[QuestionPublicInfo]
    answered_question_ids: List[str]
    is_completed: bool

class AnswerSubmissionPayload(BaseModel):
    question_id: str
    text_content: Optional[str] = None
    duration_seconds: int = 0

class SubmissionAckResponse(BaseModel):
    status: str = "received"
    message: str = "Answer received successfully."
    question_id: str
    next_question_id: Optional[str] = None
    is_completed: bool = False
