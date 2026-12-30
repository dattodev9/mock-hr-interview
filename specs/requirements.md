# Requirements

Goal: the system suggests interview scores, HR decides.

## Candidate
- R1. Opens the interview from a personal, unguessable link with no account.
- R2. Sees one question at a time and resumes at the same place after a reload.
- R3. Answers with text or an audio file and gets an immediate receipt.
- R4. Never sees scores, rubrics or other candidates, including through the API.

## HR
- R5. Signs in before reading or changing any HR data. Exception: the public demo view can read, never change (`HR_DEMO_ENABLED`).
- R6. Sees candidates per role, each answer, the suggested score and its reason.
- R7. Overrides a score only with a written reason.
- R8. Sees job states and can retry a failed job.

## Scoring
- R9. A background job scores each text answer from 1 to 4 against its rubric.
- R10. Model output is validated before it is stored.
- R11. A failure is never shown as a low score.
- R12. Instructions inside an answer must not change its score.
- R13. Resubmitting does not create a second score.
