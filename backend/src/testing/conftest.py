# Shared test fixtures. Pytest makes every fixture in this file available to all the
# test files in this folder automatically, so nothing needs to import them.
from uuid import uuid4

import pytest
from sqlmodel import Session

from src.database import engine
from src.models.account import Account
from src.models.course import Course
from src.models.professor import Professor
from src.models.review import Review
from src.models.review_details import ReviewDetails
from src.models.university import University


# A university with 12 reviewed classes, 1 unreviewed class, an account and a professor.
# Used by test_use_cases_21-28.py and test_account_ops.py.
@pytest.fixture
def reviewed_courses():
    tag = uuid4().hex
    with Session(engine, expire_on_commit=False) as session:
        university = University(name=f"Test University {tag}")
        account = Account(
            username=f"user-{tag}",
            email=f"{tag}@example.com",
            password_hash="test-only",
        )
        session.add_all([university, account])
        session.flush()

        professor = Professor(name="Test Professor", university=university)
        courses = [
            Course(code=f"IT{300 + i}", university=university, rating=i / 3)
            for i in range(1, 13)
        ]
        unreviewed = Course(code="IT399", university=university, created_by_account_id=account.id)
        session.add_all([professor, *courses, unreviewed])
        session.flush()

        reviews = []
        for course in courses:
            details = ReviewDetails(
                class_id=course.id,
                created_by_account_id=account.id,
                grade_received="A",
                semester_taken="Fall",
                year_taken="2026",
                textbook_required=False,
                attendance_required=False,
                professor_id=professor.id,
            )
            session.add(details)
            session.flush()

            review = Review(
                rating=course.rating,
                comment="Test review",
                review_details_id=details.id,
            )
            session.add(review)
            reviews.append(review)

        session.commit()

        return (
            account.id,
            reviews[0].id,
            [course.id for course in courses],
            unreviewed.id,
            university.id,
            university.name,
        )
