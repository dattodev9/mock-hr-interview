"""Compares AI suggested scores with the reference scores in sample-data."""
import csv

from django.conf import settings

from interview.models import ScoringJob

REFERENCE_SCORES_CSV = settings.BASE_DIR.parent / "sample-data" / "hr_reference_scores.csv"


def compare_with_reference() -> dict:
    with open(REFERENCE_SCORES_CSV, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    jobs = {j.answer_id: j for j in ScoringJob.objects.filter(answer_id__in=[r["answer_id"] for r in rows])}

    comparisons, deltas = [], []
    for row in rows:
        job = jobs.get(row["answer_id"])
        reference = int(row["score"])
        ai = job.suggested_score if job and job.status == "scored" else None
        delta = None if ai is None else abs(ai - reference)
        if delta is not None:
            deltas.append(delta)
        comparisons.append({
            "answer_id": row["answer_id"], "question_id": row["question_id"],
            "cto_score": reference, "ai_score": ai,
            "status": job.status if job else "missing", "delta": delta,
            "rationale": job.suggested_reason if job else None,
        })

    def percent(limit):
        return round(sum(d <= limit for d in deltas) / len(deltas) * 100, 1) if deltas else 0.0

    return {
        "total_reference_answers": len(rows),
        "total_scored_by_ai": len(deltas),
        "exact_match_rate_pct": percent(0),
        "within_one_point_rate_pct": percent(1),
        "comparisons": comparisons,
    }
