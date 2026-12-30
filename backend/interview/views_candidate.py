"""Candidate endpoints. They never return scores or rubrics."""
import uuid
from pathlib import Path

from django.conf import settings
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.decorators import api_view, parser_classes
from rest_framework.exceptions import NotFound
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response

from interview.models import Answer, Candidate, Question, ScoringJob
from interview.serializers import SubmitAnswerSerializer
from interview.services import scorer


def _candidate(token):
    candidate = Candidate.objects.select_related("role").filter(access_token=token).first()
    if not candidate:
        raise NotFound("Interview session not found.")
    return candidate


def _progress(candidate):
    """Return (next unanswered question, answered ids, total, completed)."""
    answered = list(candidate.answers.values_list("question_id", flat=True))
    questions = list(Question.objects.all())
    pending = next((q for q in questions if q.id not in answered), None)
    completed = pending is None and len(answered) >= len(questions)
    return pending, answered, len(questions), completed


def _mark_completed(candidate):
    if candidate.status == Candidate.Status.IN_PROGRESS:
        candidate.status = Candidate.Status.AWAITING_DECISION
        candidate.save(update_fields=["status"])


@api_view(["GET"])
def interview_session(request, token):
    candidate = _candidate(token)
    question, answered, total, completed = _progress(candidate)
    if completed:
        _mark_completed(candidate)
    return Response({
        "candidate": {"id": candidate.id, "full_name": candidate.full_name,
                      "role_title": candidate.role.title},
        "current_question": question and {
            "id": question.id, "order_index": question.order_index,
            "total_questions": total, "prompt": question.prompt,
        },
        "answered_question_ids": answered,
        "is_completed": completed,
    })


def _save_audio(candidate, upload) -> str:
    directory = settings.UPLOAD_DIR / "audio"
    directory.mkdir(parents=True, exist_ok=True)
    # The client's file name is never used, only its (validated) extension.
    name = f"{candidate.id}_{uuid.uuid4().hex}{Path(upload.name).suffix.lower()}"
    with open(directory / name, "wb") as target:
        for chunk in upload.chunks():
            target.write(chunk)
    return f"audio/{name}"


@transaction.atomic
def _store_answer(candidate, question, fields):
    answer = Answer.objects.filter(candidate=candidate, question=question).first()
    if answer:
        for name, value in fields.items():
            setattr(answer, name, value)
        answer.version += 1
        answer.save()
    else:
        answer = Answer.objects.create(id=f"A_{uuid.uuid4().hex[:8].upper()}",
                                       candidate=candidate, question=question, **fields)
    ScoringJob.objects.update_or_create(
        answer=answer,
        defaults={"status": ScoringJob.Status.QUEUED, "suggested_score": None, "error_message": None},
    )
    scorer.enqueue(answer.id)


@api_view(["POST"])
@parser_classes([JSONParser, MultiPartParser, FormParser])
def submit_answer(request, token):
    candidate = _candidate(token)
    serializer = SubmitAnswerSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    question = get_object_or_404(Question, pk=data["question_id"])
    audio = data.get("audio_file")

    fields = {
        "input_type": "audio" if audio else "text",
        "text_content": None if audio else data.get("text_content"),
        "duration_seconds": data["duration_seconds"],
        "submitted_at": timezone.now(),
    }
    if audio:
        fields["audio_path"] = _save_audio(candidate, audio)

    try:
        _store_answer(candidate, question, fields)
    except IntegrityError:
        # A parallel submit created the row first; the retry updates it instead.
        _store_answer(candidate, question, fields)

    next_question, _, _, completed = _progress(candidate)
    if completed:
        _mark_completed(candidate)
    return Response({
        "status": "received",
        "message": "Answer received and queued for review.",
        "question_id": question.id,
        "next_question_id": next_question.id if next_question else None,
        "is_completed": completed,
    }, status=202)
