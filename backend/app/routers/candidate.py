import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Request, UploadFile, File, Form, status
from sqlmodel import Session, select

from backend.app.database import get_session
from backend.app.config import settings
from backend.app.models import Candidate, Question, Answer, Role, ScoringJob
from backend.app.schemas.candidate import (
    CandidatePublicInfo,
    QuestionPublicInfo,
    InterviewSessionResponse,
    SubmissionAckResponse,
)
from backend.app.services.scorer import evaluate_answer

router = APIRouter(prefix="/api/v1/interview", tags=["Candidate Interview"])

@router.get("/{token}", response_model=InterviewSessionResponse)
def get_interview_session(token: str, session: Session = Depends(get_session)):
    """Retrieve candidate session by secure token. Returns current question and progress."""
    candidate = session.exec(select(Candidate).where(Candidate.access_token == token)).first()
    if not candidate:
        raise HTTPException(status_code=404, detail="Interview session not found.")

    role = session.get(Role, candidate.role_id)
    role_title = role.title if role else "Open Role"

    # Fetch all questions sorted by sequence
    questions = session.exec(select(Question).order_by(Question.order_index)).all()
    total_q = len(questions)

    # Fetch already answered questions
    submitted_answers = session.exec(
        select(Answer).where(Answer.candidate_id == candidate.id)
    ).all()
    answered_ids = [a.question_id for a in submitted_answers]

    # Find the first unanswered question
    current_q = None
    for q in questions:
        if q.id not in answered_ids:
            current_q = q
            break

    is_completed = (current_q is None) and (len(answered_ids) >= total_q)
    if is_completed and candidate.status == "in_progress":
        candidate.status = "awaiting_decision"
        session.add(candidate)
        session.commit()

    current_q_info = None
    if current_q:
        current_q_info = QuestionPublicInfo(
            id=current_q.id,
            order_index=current_q.order_index,
            total_questions=total_q,
            prompt=current_q.prompt,
        )

    return InterviewSessionResponse(
        candidate=CandidatePublicInfo(
            id=candidate.id,
            full_name=candidate.full_name,
            role_title=role_title,
        ),
        current_question=current_q_info,
        answered_question_ids=answered_ids,
        is_completed=is_completed,
    )

@router.post("/{token}/answers", response_model=SubmissionAckResponse, status_code=status.HTTP_202_ACCEPTED)
async def submit_candidate_answer(
    token: str,
    request: Request,
    background_tasks: BackgroundTasks,
    session: Session = Depends(get_session),
    question_id: Optional[str] = Form(None),
    duration_seconds: Optional[int] = Form(0),
    audio_file: Optional[UploadFile] = File(None),
):
    """Idempotent submission of an answer (typed text or audio file). Triggers async background scoring."""
    candidate = session.exec(select(Candidate).where(Candidate.access_token == token)).first()
    if not candidate:
        raise HTTPException(status_code=404, detail="Interview session not found.")

    content_type = request.headers.get("content-type", "")

    text_content = None
    audio_rel_path = None
    input_type = "text"
    actual_q_id = question_id
    actual_duration = duration_seconds or 0

    if "application/json" in content_type:
        body = await request.json()
        actual_q_id = body.get("question_id")
        text_content = body.get("text_content")
        actual_duration = body.get("duration_seconds", 0)
        input_type = "text"
    elif audio_file:
        input_type = "audio"
        audio_dir = settings.UPLOAD_DIR / "audio"
        audio_dir.mkdir(parents=True, exist_ok=True)
        suffix = Path(audio_file.filename or "").suffix.lower()
        if suffix not in {".m4a", ".mp3", ".wav"}:
            raise HTTPException(status_code=422, detail="Upload an .m4a, .mp3 or .wav file.")
        filename = f"{candidate.id}_{uuid.uuid4().hex}{suffix}"
        dest_path = audio_dir / filename
        content = await audio_file.read()
        dest_path.write_bytes(content)
        audio_rel_path = f"audio/{filename}"

    if not actual_q_id:
        raise HTTPException(status_code=422, detail="question_id is required.")

    # Validate that question exists
    target_q = session.get(Question, actual_q_id)
    if not target_q:
        raise HTTPException(status_code=404, detail="Question not found.")

    # Idempotent Upsert: Check if an answer for this candidate + question already exists
    existing_answer = session.exec(
        select(Answer).where(
            Answer.candidate_id == candidate.id,
            Answer.question_id == actual_q_id
        )
    ).first()

    now_utc = datetime.now(timezone.utc)

    if existing_answer:
        answer_id = existing_answer.id
        existing_answer.input_type = input_type
        existing_answer.text_content = text_content
        if audio_rel_path:
            existing_answer.audio_path = audio_rel_path
        existing_answer.duration_seconds = actual_duration
        existing_answer.version += 1
        existing_answer.submitted_at = now_utc
        session.add(existing_answer)
        session.flush()

        job = session.exec(select(ScoringJob).where(ScoringJob.answer_id == answer_id)).first()
        if not job:
            job = ScoringJob(answer_id=answer_id, status="queued")
        else:
            job.status = "queued"
            job.suggested_score = None
            job.error_message = None
            job.updated_at = now_utc
        session.add(job)
        session.commit()
    else:
        answer_id = f"A_{uuid.uuid4().hex[:8].upper()}"
        new_answer = Answer(
            id=answer_id,
            candidate_id=candidate.id,
            question_id=actual_q_id,
            input_type=input_type,
            text_content=text_content,
            audio_path=audio_rel_path,
            duration_seconds=actual_duration,
            submitted_at=now_utc,
        )
        session.add(new_answer)
        session.flush()

        job = ScoringJob(
            answer_id=answer_id,
            status="queued",
            created_at=now_utc,
            updated_at=now_utc,
        )
        session.add(job)
        session.commit()

    # Trigger asynchronous background scoring job
    background_tasks.add_task(evaluate_answer, answer_id)

    # Determine next question in sequence
    all_questions = session.exec(select(Question).order_by(Question.order_index)).all()
    answered_records = session.exec(
        select(Answer.question_id).where(Answer.candidate_id == candidate.id)
    ).all()
    answered_set = set(answered_records)

    next_q_id = None
    for q in all_questions:
        if q.id not in answered_set:
            next_q_id = q.id
            break

    is_completed = (next_q_id is None) and (len(answered_set) >= len(all_questions))
    if is_completed:
        candidate.status = "awaiting_decision"
        session.add(candidate)
        session.commit()

    return SubmissionAckResponse(
        status="received",
        message="Answer received and queued for review.",
        question_id=actual_q_id,
        next_question_id=next_q_id,
        is_completed=is_completed,
    )
