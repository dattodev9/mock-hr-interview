# Mock HR Interview

AI-assisted interview scoring. An LLM suggests a 1 to 4 score against a written rubric, and HR makes the decision.

Demo project built with spec-driven development: see [requirements](specs/requirements.md), [design](specs/design.md) and [tasks](specs/tasks.md). How it is built: [architecture](docs/architecture.md).

**Stack:** Python, Django, Django REST Framework, SQLite, Next.js, TypeScript, Groq LLM API.

## Features
- Candidates answer one question at a time through a personal link, by text or audio upload.
- Scoring runs as a background job with `queued`, `scored`, `failed` and `needs_a_person` states.
- Model output is validated with Pydantic; candidate text is delimited to resist prompt injection.
- Resubmitting an answer updates it instead of creating a duplicate.
- HR routes require a signed, expiring token. Overrides need a written reason.
- The sample answers ship with hand-written sample scores (`sample-data/sample_scores.json`), labelled as demo data.
- "View demo (read-only)" on `/hr` opens the dashboard without a password; set `HR_DEMO_ENABLED=false` to turn it off.

## Run locally
```bash
cp .env.example .env        # set GROQ_API_KEY, HR_PASSWORD, HR_TOKEN_SECRET
python -m venv .venv && source .venv/bin/activate
pip install -r backend/requirements.txt
python backend/manage.py migrate
python backend/manage.py seed       # prints the candidate links
DEBUG=1 python backend/manage.py runserver 8000
```
In a second terminal:
```bash
cd frontend && npm install && npm run dev
```
Web app: http://localhost:3000. API: http://localhost:8000/api/v1/.

## Test
```bash
pytest
```

## How an answer becomes a score
1. `POST /api/v1/interview/{token}/answers` stores the answer and queues a job.
2. The job sends the question, rubric and answer to the model.
3. A valid result is stored as a suggestion. Provider errors become `failed` (retryable); audio without a transcript or unusable output becomes `needs_a_person`.
4. HR signs in, reviews, and can override with a reason.

## Data model
Role → Candidate → Answer → ScoringJob, plus HROverride records for each human change.

## Limitations
- One shared HR password; the email entered at sign-in is not verified. There are no per-user accounts or login rate limits.
- Background jobs run on a thread pool inside the web process, so a restart can leave jobs `queued`.
- Audio is not transcribed.
- All sample data is made up.
