import uuid
from datetime import datetime, timezone
from typing import Optional, List
from sqlmodel import SQLModel, Field, Relationship
from sqlalchemy import UniqueConstraint, CheckConstraint, Column, String, Text

def get_utc_now() -> datetime:
    return datetime.now(timezone.utc)

class Role(SQLModel, table=True):
    __tablename__ = "roles"

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    slug: str = Field(unique=True, index=True, nullable=False)
    title: str = Field(nullable=False)
    department: str = Field(nullable=False)
    created_at: datetime = Field(default_factory=get_utc_now)

    # Relationships
    candidates: List["Candidate"] = Relationship(back_populates="role")

class Question(SQLModel, table=True):
    __tablename__ = "questions"

    id: str = Field(primary_key=True)  # e.g., 'Q1', 'Q2', etc.
    prompt: str = Field(sa_column=Column(Text, nullable=False))
    rubric_1: str = Field(sa_column=Column(Text, nullable=False))
    rubric_2: str = Field(sa_column=Column(Text, nullable=False))
    rubric_3: str = Field(sa_column=Column(Text, nullable=False))
    rubric_4: str = Field(sa_column=Column(Text, nullable=False))
    order_index: int = Field(unique=True, nullable=False)

    # Relationships
    answers: List["Answer"] = Relationship(back_populates="question")

class Candidate(SQLModel, table=True):
    __tablename__ = "candidates"
    __table_args__ = (
        CheckConstraint(
            "status IN ('in_progress', 'completed', 'awaiting_decision', 'advanced', 'rejected', 'withdrew')",
            name="chk_candidate_status"
        ),
    )

    id: str = Field(primary_key=True)  # e.g., 'C2041'
    full_name: str = Field(nullable=False)
    email: str = Field(unique=True, index=True, nullable=False)
    role_id: str = Field(foreign_key="roles.id", index=True, nullable=False)
    access_token: str = Field(unique=True, index=True, nullable=False)
    status: str = Field(default="in_progress", nullable=False)
    created_at: datetime = Field(default_factory=get_utc_now)

    # Relationships
    role: Optional[Role] = Relationship(back_populates="candidates")
    answers: List["Answer"] = Relationship(back_populates="candidate")

class Answer(SQLModel, table=True):
    __tablename__ = "answers"
    __table_args__ = (
        UniqueConstraint("candidate_id", "question_id", name="uq_candidate_question"),
        CheckConstraint("input_type IN ('text', 'audio')", name="chk_input_type"),
    )

    id: str = Field(primary_key=True)  # e.g., 'A001' or uuid
    candidate_id: str = Field(foreign_key="candidates.id", index=True, nullable=False)
    question_id: str = Field(foreign_key="questions.id", index=True, nullable=False)
    input_type: str = Field(default="text", nullable=False)
    text_content: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    audio_path: Optional[str] = Field(default=None, sa_column=Column(String(500), nullable=True))
    duration_seconds: int = Field(default=0)
    version: int = Field(default=1)
    submitted_at: datetime = Field(default_factory=get_utc_now)

    # Relationships
    candidate: Optional[Candidate] = Relationship(back_populates="answers")
    question: Optional[Question] = Relationship(back_populates="answers")
    scoring_job: Optional["ScoringJob"] = Relationship(back_populates="answer")
    overrides: List["HROverride"] = Relationship(back_populates="answer")

class ScoringJob(SQLModel, table=True):
    __tablename__ = "scoring_jobs"
    __table_args__ = (
        CheckConstraint(
            "status IN ('queued', 'scored', 'failed', 'needs_a_person')",
            name="chk_job_status"
        ),
        CheckConstraint(
            "suggested_score IS NULL OR (suggested_score BETWEEN 1 AND 4)",
            name="chk_score_range"
        ),
    )

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    answer_id: str = Field(foreign_key="answers.id", unique=True, index=True, nullable=False)
    status: str = Field(default="queued", index=True, nullable=False)
    suggested_score: Optional[int] = Field(default=None)
    suggested_reason: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    error_message: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    retry_count: int = Field(default=0)
    created_at: datetime = Field(default_factory=get_utc_now)
    updated_at: datetime = Field(default_factory=get_utc_now)

    # Relationships
    answer: Optional[Answer] = Relationship(back_populates="scoring_job")

class HROverride(SQLModel, table=True):
    __tablename__ = "hr_overrides"
    __table_args__ = (
        CheckConstraint("override_score BETWEEN 1 AND 4", name="chk_override_score"),
        CheckConstraint("length(trim(reason)) >= 10", name="chk_override_reason_length"),
    )

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    answer_id: str = Field(foreign_key="answers.id", index=True, nullable=False)
    hr_email: str = Field(nullable=False)
    original_score: Optional[int] = Field(default=None)
    override_score: int = Field(nullable=False)
    reason: str = Field(sa_column=Column(Text, nullable=False))
    overridden_at: datetime = Field(default_factory=get_utc_now)

    # Relationships
    answer: Optional[Answer] = Relationship(back_populates="overrides")
