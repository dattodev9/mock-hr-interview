from django.core.management.base import BaseCommand

from interview.benchmark import compare_with_reference
from interview.services.scorer import evaluate_answer


class Command(BaseCommand):
    help = "Compare AI scores with the reference scores. Use --eval to score them first."

    def add_arguments(self, parser):
        parser.add_argument("--eval", action="store_true", help="Call the LLM for each reference answer.")

    def handle(self, *args, **options):
        report = compare_with_reference()
        if options["eval"]:
            for row in report["comparisons"]:
                evaluate_answer(row["answer_id"])
            report = compare_with_reference()
        for row in report["comparisons"]:
            self.stdout.write(f"{row['answer_id']}  {row['question_id']}  "
                              f"ref={row['cto_score']}  ai={row['ai_score'] or '-'}  {row['status']}")
        self.stdout.write(f"Scored: {report['total_scored_by_ai']}/{report['total_reference_answers']}  "
                          f"exact: {report['exact_match_rate_pct']}%  "
                          f"within 1: {report['within_one_point_rate_pct']}%")
