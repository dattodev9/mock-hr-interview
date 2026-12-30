import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.app.config import settings
from backend.app.services.groq_client import generate_score, get_client

def test_groq_connection():
    print(f"Configured GROQ_MODEL: {settings.GROQ_MODEL}")
    has_key = bool(settings.GROQ_API_KEY)
    print(f"GROQ_API_KEY set: {'Yes (Length ' + str(len(settings.GROQ_API_KEY)) + ')' if has_key else 'No'}")

    if not has_key:
        print("\n[!] Please set GROQ_API_KEY in your .env file or environment.")
        print("Example: GROQ_API_KEY=gsk_your_key_here")
        return

    test_prompt = """
You are an expert interview evaluator for a hiring team.
Grading Rubric for Question:
- 1: No clear technical method.
- 2: Generic description without outcomes.
- 3: Clear structured implementation with measurable results.
- 4: Exceptional design, idempotency key middleware, failure handling, and measurable metrics.

<candidate_transcript>
I implemented an idempotency key middleware with distributed locks in Redis. We tested edge cases with duplicate network retries and reduced duplicate charge incidents to zero across 500,000 monthly transactions.
</candidate_transcript>

Score this candidate response between 1 and 4 according to the rubric. Provide JSON output.
"""
    print("\nSending test prompt to Groq API...")
    try:
        result = generate_score(test_prompt)
        print(f"\n[SUCCESS] Groq API Response:")
        print(f"  Score:  {result.score}")
        print(f"  Reason: {result.reason}")
    except Exception as e:
        print(f"\n[ERROR] Groq API call failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    test_groq_connection()
