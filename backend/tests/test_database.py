import pytest
from sqlmodel import Session, select
from sqlalchemy.exc import IntegrityError
from backend.app.models import Candidate, Question, Answer, ScoringJob, HROverride

def test_database_fixtures_loaded(session: Session):
    """Verify in-memory session successfully seeds baseline fixture records."""
    candidates = session.exec(select(Candidate)).all()
    questions = session.exec(select(Question)).all()
    assert len(candidates) == 1
    assert candidates[0].id == "C_TEST_01"
    assert len(questions) == 2

def test_unique_candidate_question_constraint(session: Session):
    """Assert database raises IntegrityError when submitting duplicate answer for same question."""
    ans1 = Answer(
        id="A_TEST_01",
        candidate_id="C_TEST_01",
        question_id="Q1",
        input_type="text",
        text_content="First submission attempt",
    )
    session.add(ans1)
    session.commit()

    ans2 = Answer(
        id="A_TEST_02",
        candidate_id="C_TEST_01",
        question_id="Q1",
        input_type="text",
        text_content="Duplicate submission attempt",
    )
    session.add(ans2)
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()

def test_override_reason_length_check_constraint(session: Session):
    """Assert check constraint rejects HR override reason shorter than 10 characters."""
    ans = Answer(
        id="A_TEST_REASON",
        candidate_id="C_TEST_01",
        question_id="Q2",
        input_type="text",
        text_content="Some answer",
    )
    session.add(ans)
    session.commit()

    # Reason under 10 chars should violate chk_override_reason_length
    bad_override = HROverride(
        answer_id=ans.id,
        hr_email="hr@example.com",
        original_score=2,
        override_score=3,
        reason="too short",  # 9 chars
    )
    session.add(bad_override)
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()

def test_override_score_range_check_constraint(session: Session):
    """Assert check constraint rejects score outside 1..4."""
    ans = Answer(
        id="A_TEST_SCORE",
        candidate_id="C_TEST_01",
        question_id="Q2",
        input_type="text",
        text_content="Some answer",
    )
    session.add(ans)
    session.commit()

    invalid_score_override = HROverride(
        answer_id=ans.id,
        hr_email="hr@example.com",
        original_score=2,
        override_score=5,  # Invalid: must be between 1 and 4
        reason="Candidate was exceptionally brilliant beyond the scale",
    )
    session.add(invalid_score_override)
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()
