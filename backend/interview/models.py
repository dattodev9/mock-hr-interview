import uuid

from django.db import models
from django.db.models import Q
from django.db.models.functions import Length, Trim
from django.db.models.lookups import GreaterThanOrEqual


def new_id() -> str:
    return str(uuid.uuid4())


class Role(models.Model):
    id = models.CharField(primary_key=True, max_length=40, default=new_id)
    slug = models.SlugField(max_length=80, unique=True)
    title = models.CharField(max_length=120)
    department = models.CharField(max_length=120)
    created_at = models.DateTimeField(auto_now_add=True)


class Question(models.Model):
    id = models.CharField(primary_key=True, max_length=20)
    prompt = models.TextField()
    rubric_1 = models.TextField()
    rubric_2 = models.TextField()
    rubric_3 = models.TextField()
    rubric_4 = models.TextField()
    order_index = models.PositiveIntegerField(unique=True)

    class Meta:
        ordering = ["order_index"]


class Candidate(models.Model):
    class Status(models.TextChoices):
        IN_PROGRESS = "in_progress"
        COMPLETED = "completed"
        AWAITING_DECISION = "awaiting_decision"
        ADVANCED = "advanced"
        REJECTED = "rejected"
        WITHDREW = "withdrew"

    id = models.CharField(primary_key=True, max_length=40)
    full_name = models.CharField(max_length=200)
    email = models.EmailField(unique=True)
    role = models.ForeignKey(Role, on_delete=models.PROTECT, related_name="candidates")
    access_token = models.CharField(max_length=80, unique=True)
    status = models.CharField(max_length=30, choices=Status, default=Status.IN_PROGRESS)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(status__in=["in_progress", "completed", "awaiting_decision",
                                       "advanced", "rejected", "withdrew"]),
                name="chk_candidate_status",
            )
        ]


class Answer(models.Model):
    id = models.CharField(primary_key=True, max_length=40)
    candidate = models.ForeignKey(Candidate, on_delete=models.CASCADE, related_name="answers")
    question = models.ForeignKey(Question, on_delete=models.PROTECT, related_name="answers")
    input_type = models.CharField(max_length=10, default="text")
    text_content = models.TextField(null=True, blank=True)
    audio_path = models.CharField(max_length=500, null=True, blank=True)
    duration_seconds = models.PositiveIntegerField(default=0)
    version = models.PositiveIntegerField(default=1)
    submitted_at = models.DateTimeField()

    class Meta:
        ordering = ["question__order_index"]
        constraints = [
            models.UniqueConstraint(fields=["candidate", "question"], name="uq_candidate_question"),
            models.CheckConstraint(condition=Q(input_type__in=["text", "audio"]), name="chk_input_type"),
        ]


class ScoringJob(models.Model):
    class Status(models.TextChoices):
        QUEUED = "queued"
        SCORED = "scored"
        FAILED = "failed"
        NEEDS_A_PERSON = "needs_a_person"

    id = models.CharField(primary_key=True, max_length=40, default=new_id)
    answer = models.OneToOneField(Answer, on_delete=models.CASCADE, related_name="scoring_job")
    status = models.CharField(max_length=20, choices=Status, default=Status.QUEUED, db_index=True)
    suggested_score = models.PositiveSmallIntegerField(null=True, blank=True)
    suggested_reason = models.TextField(null=True, blank=True)
    error_message = models.TextField(null=True, blank=True)
    retry_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(status__in=["queued", "scored", "failed", "needs_a_person"]),
                name="chk_job_status",
            ),
            models.CheckConstraint(
                condition=Q(suggested_score__isnull=True) | Q(suggested_score__range=(1, 4)),
                name="chk_score_range",
            ),
        ]


class HROverride(models.Model):
    id = models.CharField(primary_key=True, max_length=40, default=new_id)
    answer = models.ForeignKey(Answer, on_delete=models.CASCADE, related_name="overrides")
    hr_email = models.CharField(max_length=120)
    original_score = models.PositiveSmallIntegerField(null=True, blank=True)
    override_score = models.PositiveSmallIntegerField()
    reason = models.TextField()
    overridden_at = models.DateTimeField()

    class Meta:
        ordering = ["-overridden_at"]
        constraints = [
            models.CheckConstraint(condition=Q(override_score__range=(1, 4)), name="chk_override_score"),
            models.CheckConstraint(
                condition=GreaterThanOrEqual(Length(Trim("reason")), 10),
                name="chk_override_reason_length",
            ),
        ]
