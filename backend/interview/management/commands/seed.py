"""Load the sample data. Safe to run again: existing rows and links are kept."""
import csv
import json
import secrets
import shutil
from datetime import datetime, timezone
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction

from interview.models import Answer, Candidate, Question, Role, ScoringJob

DATA_DIR = settings.BASE_DIR.parent / "sample-data"
DEMO_CANDIDATE_ID = "C001"

ROLES_DATA = [
    {"slug": "backend-engineer", "title": "Backend Engineer", "department": "Engineering"},
    {"slug": "sales-executive", "title": "Sales Executive", "department": "Sales"},
    {"slug": "customer-success-associate", "title": "Customer Success Associate", "department": "Customer Success"},
    {"slug": "marketing-coordinator", "title": "Marketing Coordinator", "department": "Marketing"},
    {"slug": "finance-analyst", "title": "Finance Analyst", "department": "Finance"},
]

def parse_questions_md(filepath: Path):
    """Parse questions.md from sample-data into structured records."""
    content = filepath.read_text(encoding="utf-8")
    sections = content.split("## Q")
    questions = []
    for s in sections[1:]:
        lines = [line.strip() for line in s.strip().split("\n") if line.strip()]
        header = lines[0]  # e.g., "1. Tell us about a piece of work you are proud of. What was your part in it?"
        q_num = header.split(".")[0]
        q_id = f"Q{q_num}"
        prompt = header[len(q_num) + 2:].strip()

        rubrics = {}
        for line in lines[1:]:
            if line.startswith("- **1:**"):
                rubrics["1"] = line.replace("- **1:**", "").strip()
            elif line.startswith("- **2:**"):
                rubrics["2"] = line.replace("- **2:**", "").strip()
            elif line.startswith("- **3:**"):
                rubrics["3"] = line.replace("- **3:**", "").strip()
            elif line.startswith("- **4:**"):
                rubrics["4"] = line.replace("- **4:**", "").strip()

        questions.append({
            "id": q_id,
            "prompt": prompt,
            "rubric_1": rubrics.get("1", ""),
            "rubric_2": rubrics.get("2", ""),
            "rubric_3": rubrics.get("3", ""),
            "rubric_4": rubrics.get("4", ""),
            "order_index": int(q_num),
        })
    return questions

class Command(BaseCommand):
    help = "Seed roles, questions, candidates and answers from sample-data."

    @transaction.atomic
    def handle(self, *args, **options):
        role_map = {
            r["title"]: Role.objects.get_or_create(slug=r["slug"], defaults=r)[0] for r in ROLES_DATA
        }
        for data in parse_questions_md(DATA_DIR / "questions.md"):
            Question.objects.update_or_create(id=data["id"], defaults=data)

        with open(DATA_DIR / "pipeline_log.csv", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                is_demo = row["candidate_id"] == DEMO_CANDIDATE_ID
                Candidate.objects.get_or_create(id=row["candidate_id"], defaults={
                    "full_name": row["candidate_name"],
                    "email": row["candidate_email"],
                    "role": role_map[row["role"]],
                    "access_token": settings.DEMO_CANDIDATE_TOKEN if is_demo else secrets.token_urlsafe(24),
                    "status": row["outcome"],
                })

        for path in sorted((DATA_DIR / "answers").glob("*.json")):
            self._seed_answer(json.loads(path.read_text(encoding="utf-8")), path.parent)

        self._apply_sample_scores()

        self.stdout.write("Candidate interview links (path on the web app):")
        for candidate in Candidate.objects.all():
            self.stdout.write(f"  {candidate.id}: /interview/{candidate.access_token}")

    def _apply_sample_scores(self):
        """Give the sample answers ready-made scores so the demo is not stuck on "queued"."""
        scores = json.loads((DATA_DIR / "sample_scores.json").read_text(encoding="utf-8"))
        for answer_id, sample in scores.items():
            ScoringJob.objects.filter(answer_id=answer_id, status=ScoringJob.Status.QUEUED,
                                      answer__version=1).update(
                status=ScoringJob.Status.SCORED, suggested_score=sample["score"],
                suggested_reason=sample["reason"])

    def _seed_answer(self, data, answers_dir):
        if Answer.objects.filter(candidate_id=data["candidate_id"], question_id=data["question_id"]).exists():
            return
        audio_path = None
        if audio_file := data.get("audio_file"):
            target = settings.UPLOAD_DIR / "audio"
            target.mkdir(parents=True, exist_ok=True)
            shutil.copy2(answers_dir / audio_file, target / audio_file)
            audio_path = f"audio/{audio_file}"
        submitted = data.get("submitted_at")
        transcript = data.get("transcript")
        answer = Answer.objects.create(
            id=data["answer_id"], candidate_id=data["candidate_id"], question_id=data["question_id"],
            input_type="audio" if audio_path else "text", text_content=transcript,
            audio_path=audio_path, duration_seconds=data.get("duration_seconds", 0),
            submitted_at=datetime.fromisoformat(submitted) if submitted else datetime.now(timezone.utc),
        )
        unclear = not transcript or len(transcript.strip()) < 5
        ScoringJob.objects.create(
            answer=answer,
            status="needs_a_person" if unclear else "queued",
            error_message="Empty or unintelligible transcript" if unclear else None,
        )
