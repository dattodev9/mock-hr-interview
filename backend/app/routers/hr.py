import csv
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, status
from fastapi.responses import FileResponse
from sqlmodel import Session, select

from backend.app.config import settings
from backend.app.database import get_session
from backend.app.models import Role, Question, Candidate, Answer, ScoringJob, HROverride
from backend.app.schemas.hr import (
    RoleSummaryResponse,
    CandidateSummaryItem,
    CandidateDetailResponse,
    AnswerDetailItem,
    ScoringJobInfo,
    OverrideInfo,
    HROverridePayload,
    HROverrideResponse,
    RetryJobResponse,
    HRLoginPayload,
    HRLoginResponse,
)
from backend.app.services import auth
from backend.app.services.scorer import evaluate_answer

# Login is the only HR route that does not require a token.
auth_router = APIRouter(prefix="/api/v1/hr", tags=["HR Authentication"])
router = APIRouter(
    prefix="/api/v1/hr",
    tags=["HR Administration"],
    dependencies=[Depends(auth.require_hr)],
)

ROOT_DIR = Path(__file__).resolve().parent.parent.parent.parent
REFERENCE_SCORES_CSV = ROOT_DIR / "sample-data" / "hr_reference_scores.csv"

@auth_router.post("/login", response_model=HRLoginResponse)
def login(payload: HRLoginPayload):
    """Exchange the HR password for a signed token."""
    if not auth.is_configured():
        raise HTTPException(status_code=503, detail="HR sign-in is not configured.")
    if not auth.check_password(payload.password):
        raise HTTPException(status_code=401, detail="Wrong password.")
    return HRLoginResponse(token=auth.create_token(payload.email), email=payload.email)

@router.get("/answers/{answer_id}/audio")
def get_answer_audio(answer_id: str, session: Session = Depends(get_session)):
    """Stream a candidate's recording to a signed-in HR user."""
    answer = session.get(Answer, answer_id)
    if not answer or not answer.audio_path:
        raise HTTPException(status_code=404, detail="Recording not found.")
    root = settings.UPLOAD_DIR.resolve()
    path = (root / answer.audio_path).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise HTTPException(status_code=404, detail="Recording not found.")
    return FileResponse(path)

@router.get("/roles", response_model=List[RoleSummaryResponse])
def get_hr_roles(session: Session = Depends(get_session)):
    """List all open roles with candidate volume and scoring progress metrics."""
    roles = session.exec(select(Role)).all()
    result = []
    for r in roles:
        candidates = session.exec(select(Candidate).where(Candidate.role_id == r.id)).all()
        cand_ids = [c.id for c in candidates]

        answers = session.exec(select(Answer).where(Answer.candidate_id.in_(cand_ids))).all() if cand_ids else []
        ans_ids = [a.id for a in answers]

        jobs = session.exec(select(ScoringJob).where(ScoringJob.answer_id.in_(ans_ids))).all() if ans_ids else []
        pending = sum(1 for j in jobs if j.status in ("queued", "failed", "needs_a_person"))
        completed = sum(1 for j in jobs if j.status == "scored")

        result.append(
            RoleSummaryResponse(
                id=r.id,
                slug=r.slug,
                title=r.title,
                department=r.department,
                total_candidates=len(candidates),
                pending_scoring=pending,
                completed_scoring=completed,
            )
        )
    return result

@router.get("/candidates", response_model=List[CandidateSummaryItem])
def get_hr_candidates(
    role_id: Optional[str] = None,
    status_filter: Optional[str] = None,
    session: Session = Depends(get_session),
):
    """Retrieve list of candidates with composite scoring progress and job status badges."""
    query = select(Candidate)
    if role_id:
        query = query.where(Candidate.role_id == role_id)
    if status_filter:
        query = query.where(Candidate.status == status_filter)

    candidates = session.exec(query).all()
    all_questions = session.exec(select(Question)).all()
    total_q_count = len(all_questions)

    summary_list = []
    for cand in candidates:
        role = session.get(Role, cand.role_id)
        role_title = role.title if role else "Unknown"

        answers = session.exec(select(Answer).where(Answer.candidate_id == cand.id)).all()
        ans_ids = [a.id for a in answers]

        jobs = session.exec(select(ScoringJob).where(ScoringJob.answer_id.in_(ans_ids))).all() if ans_ids else []
        overrides = session.exec(select(HROverride).where(HROverride.answer_id.in_(ans_ids))).all() if ans_ids else []
        override_map = {ov.answer_id: ov.override_score for ov in overrides}

        job_counts = {"scored": 0, "queued": 0, "failed": 0, "needs_a_person": 0}
        effective_scores = []

        for j in jobs:
            if j.status in job_counts:
                job_counts[j.status] += 1
            if j.answer_id in override_map:
                effective_scores.append(override_map[j.answer_id])
            elif j.status == "scored" and j.suggested_score is not None:
                effective_scores.append(j.suggested_score)

        avg_score = round(sum(effective_scores) / len(effective_scores), 2) if effective_scores else None
        latest_submitted = max([a.submitted_at for a in answers]) if answers else None

        summary_list.append(
            CandidateSummaryItem(
                id=cand.id,
                full_name=cand.full_name,
                email=cand.email,
                role_id=cand.role_id,
                role_title=role_title,
                status=cand.status,
                progress=f"{len(answers)}/{total_q_count}",
                average_score=avg_score,
                has_overrides=len(overrides) > 0,
                job_status_summary=job_counts,
                submitted_at=latest_submitted,
            )
        )
    return summary_list

@router.get("/candidates/{candidate_id}", response_model=CandidateDetailResponse)
def get_candidate_detail(candidate_id: str, session: Session = Depends(get_session)):
    """Retrieve full evaluation details for candidate: answers, audio URLs, AI suggested scores, and overrides."""
    candidate = session.get(Candidate, candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found.")

    role = session.get(Role, candidate.role_id)
    role_title = role.title if role else "Open Role"

    answers = session.exec(select(Answer).where(Answer.candidate_id == candidate.id)).all()
    answer_items = []
    effective_scores = []

    for ans in answers:
        q = session.get(Question, ans.question_id)
        q_prompt = q.prompt if q else ans.question_id

        job = session.exec(select(ScoringJob).where(ScoringJob.answer_id == ans.id)).first()
        job_info = None
        if job:
            job_info = ScoringJobInfo(
                id=job.id,
                status=job.status,
                suggested_score=job.suggested_score,
                suggested_reason=job.suggested_reason,
                error_message=job.error_message,
                retry_count=job.retry_count,
            )

        override = session.exec(
            select(HROverride).where(HROverride.answer_id == ans.id).order_by(HROverride.overridden_at.desc())
        ).first()

        override_info = None
        effective_score = None
        if override:
            override_info = OverrideInfo(
                id=override.id,
                hr_email=override.hr_email,
                original_score=override.original_score,
                override_score=override.override_score,
                reason=override.reason,
                overridden_at=override.overridden_at,
            )
            effective_score = override.override_score
        elif job and job.status == "scored" and job.suggested_score is not None:
            effective_score = job.suggested_score

        if effective_score is not None:
            effective_scores.append(effective_score)

        audio_url = f"/api/v1/hr/answers/{ans.id}/audio" if ans.audio_path else None

        answer_items.append(
            AnswerDetailItem(
                answer_id=ans.id,
                question_id=ans.question_id,
                question_prompt=q_prompt,
                input_type=ans.input_type,
                text_content=ans.text_content,
                audio_url=audio_url,
                duration_seconds=ans.duration_seconds,
                version=ans.version,
                scoring_job=job_info,
                effective_score=effective_score,
                override=override_info,
            )
        )

    avg = round(sum(effective_scores) / len(effective_scores), 2) if effective_scores else None

    return CandidateDetailResponse(
        id=candidate.id,
        full_name=candidate.full_name,
        email=candidate.email,
        role_id=candidate.role_id,
        role_title=role_title,
        status=candidate.status,
        average_score=avg,
        answers=answer_items,
    )

@router.post("/answers/{answer_id}/override", response_model=HROverrideResponse)
def override_score(
    answer_id: str,
    payload: HROverridePayload,
    session: Session = Depends(get_session),
    hr_email: str = Depends(auth.require_hr),
):
    """Authoritative score override by HR. Enforces mandatory justification reason."""
    answer = session.get(Answer, answer_id)
    if not answer:
        raise HTTPException(status_code=404, detail="Answer not found.")

    job = session.exec(select(ScoringJob).where(ScoringJob.answer_id == answer_id)).first()
    original_score = job.suggested_score if job else None

    now_utc = datetime.now(timezone.utc)
    override = HROverride(
        answer_id=answer_id,
        hr_email=hr_email,
        original_score=original_score,
        override_score=payload.override_score,
        reason=payload.reason,
        overridden_at=now_utc,
    )
    session.add(override)
    session.commit()

    return HROverrideResponse(
        answer_id=answer_id,
        effective_score=payload.override_score,
        overridden_by=hr_email,
        overridden_at=now_utc,
    )

@router.post("/scoring-jobs/{job_id}/retry", response_model=RetryJobResponse, status_code=status.HTTP_202_ACCEPTED)
def retry_scoring_job(
    job_id: str,
    background_tasks: BackgroundTasks,
    session: Session = Depends(get_session),
):
    """Re-queue a failed or needs_a_person scoring job for LLM evaluation."""
    job = session.get(ScoringJob, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Scoring job not found.")

    job.status = "queued"
    job.error_message = None
    job.updated_at = datetime.now(timezone.utc)
    session.add(job)
    session.commit()

    # Trigger background evaluation
    background_tasks.add_task(evaluate_answer, job.answer_id)

    return RetryJobResponse(
        job_id=job.id,
        status="queued",
        message="Scoring job successfully re-queued for evaluation.",
    )

@router.get("/benchmark")
def get_benchmark_comparison(session: Session = Depends(get_session)):
    """Compare automated AI suggested scores against the 10 reference scores in hr_reference_scores.csv."""
    if not REFERENCE_SCORES_CSV.exists():
        raise HTTPException(status_code=404, detail="hr_reference_scores.csv not found.")

    reference_rows = []
    with open(REFERENCE_SCORES_CSV, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            reference_rows.append({
                "answer_id": r["answer_id"],
                "question_id": r["question_id"],
                "cto_score": int(r["score"]),
                "scored_by": r["scored_by"],
            })

    results = []
    exact_matches = 0
    within_one = 0
    total_compared = 0

    for item in reference_rows:
        ans_id = item["answer_id"]
        job = session.exec(select(ScoringJob).where(ScoringJob.answer_id == ans_id)).first()
        ai_score = job.suggested_score if (job and job.status == "scored") else None

        diff = None
        if ai_score is not None:
            total_compared += 1
            diff = abs(ai_score - item["cto_score"])
            if diff == 0:
                exact_matches += 1
            if diff <= 1:
                within_one += 1

        results.append({
            "answer_id": ans_id,
            "question_id": item["question_id"],
            "cto_score": item["cto_score"],
            "ai_score": ai_score,
            "status": job.status if job else "missing",
            "delta": diff,
            "rationale": job.suggested_reason if job else None,
        })

    exact_pct = round((exact_matches / total_compared) * 100, 1) if total_compared else 0.0
    within_one_pct = round((within_one / total_compared) * 100, 1) if total_compared else 0.0

    return {
        "total_reference_answers": len(reference_rows),
        "total_scored_by_ai": total_compared,
        "exact_match_rate_pct": exact_pct,
        "within_one_point_rate_pct": within_one_pct,
        "comparisons": results,
    }
