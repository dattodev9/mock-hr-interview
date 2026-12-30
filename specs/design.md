# Design

Next.js web app, Django REST Framework service, SQLite, Groq LLM API.

| Requirement | Design |
| --- | --- |
| R1 | Random access token per candidate |
| R4, R5 | Separate candidate and HR views; HR views require a token signed with `django.core.signing` |
| R8, R11 | Job states `queued`, `scored`, `failed`, `needs_a_person` |
| R10 | Pydantic schema on model output: integer score 1 to 4 plus a reason |
| R12 | Answer wrapped in delimiters and treated as data by the prompt |
| R13 | One answer per candidate and question; resubmission updates it |

Scoring runs on a thread pool, started after the database transaction commits.

Data: Role, Candidate, Question, Answer, ScoringJob, HROverride.

Not built: per-user HR accounts, a job queue outside the API process, audio transcription.
