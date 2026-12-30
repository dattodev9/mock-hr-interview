# Architecture

```mermaid
flowchart LR
  C[Candidate pages] -->|answer link| API
  H[HR pages] -->|signed token| API
  API[Django REST Framework] --> DB[(SQLite)]
  API -->|after commit| W[Thread pool scorer]
  W --> LLM[Groq LLM]
  W --> DB
```

## Layout

| Path (under `backend/`) | Responsibility |
| --- | --- |
| `interview/models.py` | Data model and database constraints |
| `interview/serializers.py` | Input validation |
| `interview/views_candidate.py` | Candidate API, never returns scores or rubrics |
| `interview/views_hr.py` | HR API |
| `interview/auth.py` | Signed, expiring HR token |
| `interview/services/` | LLM client and background scoring |
| `interview/management/commands/` | `seed` and `benchmark` |

## Decisions

| Decision | Reason | Trade-off |
| --- | --- | --- |
| LLM only suggests a score | A person stays accountable | HR still has to review |
| Score in a thread after commit | The candidate does not wait | Queued jobs are lost on restart |
| Token from `django.core.signing` | No session store needed | A single token cannot be revoked |
| Overrides are added, never edited | Keeps a history | The newest one wins |
| SQLite | No setup for a demo | Not suited to many writers |

## Known gaps

- Two simultaneous submissions of the same answer can return a 500. The unique constraint still prevents a duplicate.
- Audio uploads are checked by extension only and have no size limit.
