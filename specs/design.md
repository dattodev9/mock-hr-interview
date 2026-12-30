# Design

Next.js web app, FastAPI service, SQLite, Groq LLM API.

| Requirement | Design |
| --- | --- |
| R1 | Random access token per candidate |
| R4, R5 | Separate candidate and HR routers; HR router requires a signed, expiring token |
| R8, R11 | Job states `queued`, `scored`, `failed`, `needs_a_person` |
| R10 | Pydantic schema: integer score 1 to 4 plus a reason |
| R12 | Answer wrapped in delimiters and treated as data by the prompt |
| R13 | One answer per candidate and question; resubmission updates it |

Data: Role, Candidate, Question, Answer, ScoringJob, HROverride.

Not built: per-user HR accounts, a job queue outside the API process, audio transcription.
