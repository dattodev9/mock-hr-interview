import pytest
from django.db import IntegrityError
from django.utils import timezone

from interview.models import Answer, HROverride


def test_one_answer_per_candidate_and_question(make_answer, seeded):
    make_answer()
    with pytest.raises(IntegrityError):
        Answer.objects.create(id="A_DUP", candidate=seeded, question_id="Q1", submitted_at=timezone.now())


@pytest.mark.parametrize("score,reason", [(3, "too short"), (5, "Long enough reason here")])
def test_override_constraints(make_answer, score, reason):
    answer = make_answer()
    with pytest.raises(IntegrityError):
        HROverride.objects.create(answer=answer, hr_email="hr@example.com", override_score=score,
                                  reason=reason, overridden_at=timezone.now())
