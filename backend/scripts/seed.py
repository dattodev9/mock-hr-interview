import csv
import json
import os
import secrets
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from sqlmodel import Session, select
from backend.app.database import engine, create_db_and_tables
from backend.app.models import Role, Question, Candidate, Answer, ScoringJob, HROverride
from backend.app.config import settings

DATA_PACK_DIR = ROOT_DIR / "sample-data"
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

def seed_database():
    print("Initializing database tables...")
    create_db_and_tables()

    audio_upload_dir = settings.UPLOAD_DIR / "audio"
    audio_upload_dir.mkdir(parents=True, exist_ok=True)

    with Session(engine) as session:
        # 1. Seed Roles
        print("Seeding Roles...")
        role_map = {}
        for r in ROLES_DATA:
            existing = session.exec(select(Role).where(Role.slug == r["slug"])).first()
            if not existing:
                role = Role(
                    slug=r["slug"],
                    title=r["title"],
                    department=r["department"],
                )
                session.add(role)
                session.flush()
                role_map[r["title"]] = role
            else:
                role_map[r["title"]] = existing
        session.commit()

        # 2. Seed Questions
        print("Seeding Questions from questions.md...")
        questions_file = DATA_PACK_DIR / "questions.md"
        if questions_file.exists():
            parsed_questions = parse_questions_md(questions_file)
            for q_data in parsed_questions:
                existing_q = session.get(Question, q_data["id"])
                if not existing_q:
                    q = Question(**q_data)
                    session.add(q)
                else:
                    for k, v in q_data.items():
                        setattr(existing_q, k, v)
                    session.add(existing_q)
            session.commit()

        # 3. Seed Candidates from pipeline_log.csv
        print("Seeding Candidates from pipeline_log.csv...")
        pipeline_csv = DATA_PACK_DIR / "pipeline_log.csv"
        candidate_cache = {}
        if pipeline_csv.exists():
            with open(pipeline_csv, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    c_id = row["candidate_id"]
                    role_title = row["role"]
                    role = role_map.get(role_title)
                    if not role:
                        continue

                    existing_c = session.get(Candidate, c_id)
                    status_raw = row["outcome"]
                    # Map pipeline outcome to candidate status
                    status = status_raw if status_raw in [
                        "in_progress", "completed", "awaiting_decision", "advanced", "rejected", "withdrew"
                    ] else "awaiting_decision"

                    is_demo = c_id == DEMO_CANDIDATE_ID
                    token = settings.DEMO_CANDIDATE_TOKEN if is_demo else secrets.token_urlsafe(24)

                    if not existing_c:
                        candidate = Candidate(
                            id=c_id,
                            full_name=row["candidate_name"],
                            email=row["candidate_email"],
                            role_id=role.id,
                            access_token=token,
                            status=status,
                        )
                        session.add(candidate)
                        candidate_cache[c_id] = candidate
                    else:
                        candidate_cache[c_id] = existing_c
            session.commit()

        # 4. Seed Answers from answers/ directory
        print("Seeding Answers from answers/ directory...")
        answers_dir = DATA_PACK_DIR / "answers"
        if answers_dir.exists():
            for json_file in sorted(answers_dir.glob("*.json")):
                with open(json_file, "r", encoding="utf-8") as f:
                    data = json.load(f)

                ans_id = data["answer_id"]
                cand_id = data["candidate_id"]
                q_id = data["question_id"]
                duration = data.get("duration_seconds", 0)
                transcript = data.get("transcript")
                audio_file = data.get("audio_file")

                # Ensure candidate exists (if not in pipeline_log, create fallback)
                candidate = session.get(Candidate, cand_id)
                if not candidate:
                    role_obj = role_map.get(data.get("role", "Backend Engineer"), list(role_map.values())[0])
                    candidate = Candidate(
                        id=cand_id,
                        full_name=f"Candidate {cand_id}",
                        email=f"{cand_id.lower()}@example.com",
                        role_id=role_obj.id,
                        access_token=secrets.token_urlsafe(24),
                        status="awaiting_decision",
                    )
                    session.add(candidate)
                    session.commit()

                # Handle audio file copy if present
                audio_dest_path = None
                input_type = "text"
                if audio_file:
                    input_type = "audio"
                    src_audio = answers_dir / audio_file
                    if src_audio.exists():
                        dest_audio = audio_upload_dir / audio_file
                        shutil.copy2(src_audio, dest_audio)
                        audio_dest_path = f"audio/{audio_file}"

                if "submitted_at" in data:
                    sub_at = datetime.fromisoformat(data["submitted_at"])
                    if sub_at.tzinfo is None:
                        sub_at = sub_at.replace(tzinfo=timezone.utc)
                else:
                    sub_at = datetime.now(timezone.utc)

                # Determine initial scoring job status
                if transcript is None and audio_dest_path:
                    job_status = "needs_a_person"
                    err = "Audio submitted without transcript; requires human review"
                elif not transcript or len(transcript.strip()) < 5:
                    job_status = "needs_a_person"
                    err = "Empty or unintelligible transcript"
                else:
                    job_status = "queued"
                    err = None

                # Check if answer for candidate + question already exists (e.g. A022 and A023)
                existing_ans = session.exec(
                    select(Answer).where(
                        Answer.candidate_id == cand_id,
                        Answer.question_id == q_id
                    )
                ).first()

                if existing_ans:
                    # Update existing record: latest submission is the authoritative one!
                    existing_ans.text_content = transcript
                    existing_ans.audio_path = audio_dest_path
                    existing_ans.duration_seconds = duration
                    existing_ans.submitted_at = sub_at
                    existing_ans.version += 1
                    session.add(existing_ans)
                    session.flush()

                    job = session.exec(
                        select(ScoringJob).where(ScoringJob.answer_id == existing_ans.id)
                    ).first()
                    if job:
                        job.status = job_status
                        job.error_message = err
                        job.updated_at = datetime.now(timezone.utc)
                        session.add(job)
                else:
                    answer = Answer(
                        id=ans_id,
                        candidate_id=cand_id,
                        question_id=q_id,
                        input_type=input_type,
                        text_content=transcript,
                        audio_path=audio_dest_path,
                        duration_seconds=duration,
                        submitted_at=sub_at,
                    )
                    session.add(answer)
                    session.flush()

                    job = ScoringJob(
                        answer_id=ans_id,
                        status=job_status,
                        error_message=err,
                    )
                    session.add(job)
            session.commit()

    with Session(engine) as session:
        print("Candidate interview links (path on the web app):")
        for c in session.exec(select(Candidate)).all():
            print(f"  {c.id}: /interview/{c.access_token}")

    print("Seeding completed successfully!")

if __name__ == "__main__":
    seed_database()
