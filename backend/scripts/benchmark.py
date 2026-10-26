import csv
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from sqlmodel import Session, select
from backend.app.database import engine
from backend.app.models import ScoringJob, Answer
REFERENCE_FILE = ROOT_DIR / "sample-data" / "hr_reference_scores.csv"

def run_benchmark():
    print("=" * 70)
    print("MOCKHR BENCHMARK EVALUATION (Lead Reference vs AI Suggested Scores)")
    print("=" * 70)

    if not REFERENCE_FILE.exists():
        print(f"Error: {REFERENCE_FILE} does not exist.")
        return

    reference_items = []
    with open(REFERENCE_FILE, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            reference_items.append({
                "answer_id": r["answer_id"],
                "question_id": r["question_id"],
                "ref_score": int(r["score"]),
                "scored_by": r["scored_by"],
            })

    exact_matches = 0
    within_one = 0
    total_compared = 0
    total_delta = 0

    print(f"{'Answer ID':<10} {'Question':<10} {'Lead Score':<12} {'AI Score':<10} {'Delta':<8} {'Status':<15}")
    do_eval = "--eval" in sys.argv
    if do_eval:
        from backend.app.services.scorer import evaluate_answer
        print("\nEvaluating reference answers via Groq LLM...")
        for item in reference_items:
            ans_id = item["answer_id"]
            evaluate_answer(ans_id)
        print("Scoring complete. Calculating benchmark metrics...\n")

    with Session(engine) as session:
        for item in reference_items:
            ans_id = item["answer_id"]
            job = session.exec(select(ScoringJob).where(ScoringJob.answer_id == ans_id)).first()

            status_str = job.status if job else "missing"
            ai_score = job.suggested_score if (job and job.status == "scored") else None

            delta_str = "-"
            ai_score_str = "-" if ai_score is None else str(ai_score)

            if ai_score is not None:
                diff = abs(ai_score - item["ref_score"])
                delta_str = str(diff)
                total_compared += 1
                total_delta += diff
                if diff == 0:
                    exact_matches += 1
                if diff <= 1:
                    within_one += 1

            print(f"{ans_id:<10} {item['question_id']:<10} {item['ref_score']:<12} {ai_score_str:<10} {delta_str:<8} {status_str:<15}")

    print("-" * 70)
    print(f"Total Reference Samples: {len(reference_items)}")
    print(f"Total Scored by AI:      {total_compared}")
    if total_compared > 0:
        exact_pct = round((exact_matches / total_compared) * 100, 1)
        within_one_pct = round((within_one / total_compared) * 100, 1)
        mae = round(total_delta / total_compared, 2)
        print(f"Exact Agreement Rate:    {exact_pct}% ({exact_matches}/{total_compared})")
        print(f"Within 1 Point Rate:     {within_one_pct}% ({within_one}/{total_compared})")
        print(f"Mean Absolute Error:     {mae}")
    else:
        print("Note: Answers are currently queued. Configure GROQ_API_KEY to run live evaluations.")
    print("=" * 70)

if __name__ == "__main__":
    run_benchmark()
