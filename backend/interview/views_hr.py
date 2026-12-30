"""HR endpoints. Everything except login requires a signed token."""
import csv

from django.conf import settings
from django.db.models import Count, Q
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.exceptions import APIException, NotFound
from rest_framework.response import Response

from interview.auth import (HRAuthentication, IsHR, check_password, create_demo_token,
                            create_token, is_configured)
from interview.benchmark import compare_with_reference
from interview.models import Answer, Candidate, HROverride, Question, Role, ScoringJob
from interview.serializers import LoginSerializer, OverrideSerializer
from interview.services import scorer


def hr_view(methods):
    """api_view that requires a signed-in HR user."""
    def decorator(func):
        func = permission_classes([IsHR])(func)
        func = authentication_classes([HRAuthentication])(func)
        return api_view(methods)(func)
    return decorator


class WrongPassword(APIException):
    # Not AuthenticationFailed: DRF turns that into 403 on views without an authenticator.
    status_code = 401
    default_detail = "Wrong password."


class NotConfigured(APIException):
    status_code = 503
    default_detail = "HR sign-in is not configured."


@api_view(["POST"])
def login(request):
    serializer = LoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    if not is_configured():
        raise NotConfigured()
    if not check_password(data["password"]):
        raise WrongPassword()
    return Response({"token": create_token(data["email"]), "email": data["email"]})


@api_view(["POST"])
def demo_login(request):
    """Read-only access for people trying the demo; no password."""
    if not settings.HR_DEMO_ENABLED:
        raise NotFound()
    return Response({"token": create_demo_token()})


def _job(answer):
    return getattr(answer, "scoring_job", None)


def _latest_override(answer):
    overrides = list(answer.overrides.all())  # newest first, see HROverride.Meta
    return overrides[0] if overrides else None


def _effective_score(answer):
    override, job = _latest_override(answer), _job(answer)
    if override:
        return override.override_score
    if job and job.status == ScoringJob.Status.SCORED:
        return job.suggested_score
    return None


def _average(scores):
    scores = [s for s in scores if s is not None]
    return round(sum(scores) / len(scores), 2) if scores else None


def _candidates():
    return Candidate.objects.select_related("role").prefetch_related(
        "answers__scoring_job", "answers__overrides", "answers__question")


@hr_view(["GET"])
def roles(request):
    pending = Q(candidates__answers__scoring_job__status__in=["queued", "failed", "needs_a_person"])
    scored = Q(candidates__answers__scoring_job__status="scored")
    queryset = Role.objects.annotate(
        total_candidates=Count("candidates", distinct=True),
        pending_scoring=Count("candidates__answers__scoring_job", filter=pending, distinct=True),
        completed_scoring=Count("candidates__answers__scoring_job", filter=scored, distinct=True),
    ).order_by("title")
    return Response(list(queryset.values(
        "id", "slug", "title", "department",
        "total_candidates", "pending_scoring", "completed_scoring")))


@hr_view(["GET"])
def candidates(request):
    queryset = _candidates()
    if role_id := request.query_params.get("role_id"):
        queryset = queryset.filter(role_id=role_id)
    if status_filter := request.query_params.get("status_filter"):
        queryset = queryset.filter(status=status_filter)

    total = Question.objects.count()
    result = []
    for candidate in queryset:
        answers = list(candidate.answers.all())
        counts = dict.fromkeys(ScoringJob.Status.values, 0)
        for answer in answers:
            if job := _job(answer):
                counts[job.status] += 1
        result.append({
            "id": candidate.id, "full_name": candidate.full_name, "email": candidate.email,
            "role_id": candidate.role_id, "role_title": candidate.role.title,
            "status": candidate.status,
            "progress": f"{len(answers)}/{total}",
            "average_score": _average(_effective_score(a) for a in answers),
            "has_overrides": any(_latest_override(a) for a in answers),
            "job_status_summary": counts,
            "submitted_at": max((a.submitted_at for a in answers), default=None),
        })
    return Response(result)


@hr_view(["GET"])
def candidate_detail(request, candidate_id):
    candidate = _candidates().filter(pk=candidate_id).first()
    if not candidate:
        raise NotFound("Candidate not found.")
    items = []
    for answer in candidate.answers.all():
        job, override = _job(answer), _latest_override(answer)
        items.append({
            "answer_id": answer.id,
            "question_id": answer.question_id,
            "question_prompt": answer.question.prompt,
            "input_type": answer.input_type,
            "text_content": answer.text_content,
            "audio_url": f"/api/v1/hr/answers/{answer.id}/audio" if answer.audio_path else None,
            "duration_seconds": answer.duration_seconds,
            "version": answer.version,
            "scoring_job": job and {
                "id": job.id, "status": job.status, "suggested_score": job.suggested_score,
                "suggested_reason": job.suggested_reason, "error_message": job.error_message,
                "retry_count": job.retry_count,
            },
            "effective_score": _effective_score(answer),
            "override": override and {
                "id": override.id, "hr_email": override.hr_email,
                "original_score": override.original_score,
                "override_score": override.override_score, "reason": override.reason,
                "overridden_at": override.overridden_at,
            },
        })
    return Response({
        "id": candidate.id, "full_name": candidate.full_name, "email": candidate.email,
        "role_id": candidate.role_id, "role_title": candidate.role.title,
        "status": candidate.status,
        "average_score": _average(item["effective_score"] for item in items),
        "answers": items,
    })


@hr_view(["GET"])
def answer_audio(request, answer_id):
    answer = get_object_or_404(Answer, pk=answer_id)
    root = settings.UPLOAD_DIR.resolve()
    path = (root / (answer.audio_path or "")).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise NotFound("Recording not found.")
    return FileResponse(open(path, "rb"))


@hr_view(["POST"])
def override_score(request, answer_id):
    answer = get_object_or_404(Answer, pk=answer_id)
    serializer = OverrideSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    job = _job(answer)
    override = HROverride.objects.create(
        answer=answer, hr_email=request.user,
        original_score=job.suggested_score if job else None,
        overridden_at=timezone.now(), **data)
    return Response({
        "answer_id": answer.id, "effective_score": override.override_score,
        "overridden_by": override.hr_email, "overridden_at": override.overridden_at,
    })


@hr_view(["POST"])
def retry_job(request, job_id):
    job = get_object_or_404(ScoringJob, pk=job_id)
    job.status = ScoringJob.Status.QUEUED
    job.error_message = None
    job.save()
    scorer.enqueue(job.answer_id)
    return Response({"job_id": job.id, "status": "queued",
                     "message": "Scoring job successfully re-queued for evaluation."}, status=202)


@hr_view(["GET"])
def benchmark(request):
    try:
        return Response(compare_with_reference())
    except (FileNotFoundError, csv.Error):
        raise NotFound("hr_reference_scores.csv not found.")
