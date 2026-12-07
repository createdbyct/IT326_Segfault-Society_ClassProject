import os
import tempfile
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlmodel import Session, SQLModel

from src.controller import Controller
from src.database import engine
from src.models.professor import Professor
from src.models.review import Review
from src.models.review_details import ReviewDetails
from src.models.account import Account
from src.models.course import Course
from src.models.university import University

TEST_DATABASE_PREFIX = (Path(os.environ.get("TEMP") or tempfile.gettempdir()) / "it326-").as_posix()

@pytest.fixture(autouse=True)
def reset_test_database():
    database = engine.url.database or ""
    # These tests wipe every table, so only run them on a throwaway database:
    # a temporary SQLite file, or the Neon test branch when ./rmc-start.sh test-neon sets IT326_TEST_DATABASE=1.
    on_temp_sqlite = engine.url.get_backend_name() == "sqlite" and database.startswith(TEST_DATABASE_PREFIX)
    if not on_temp_sqlite and os.environ.get("IT326_TEST_DATABASE") != "1":
        pytest.fail("These tests wipe the database. Run them with ./rmc-start.sh test (or .\\rmc-start.ps1 test on Windows).")

    SQLModel.metadata.drop_all(engine)
    SQLModel.metadata.create_all(engine)

@pytest.fixture
def favorites():
    tag = uuid4().hex
    with Session(engine, expire_on_commit=False) as session:
        university = University(name=f"Test {tag}")
        account = Account(
            username=tag,
            email=f"{tag}@example.com",
            password_hash="test-only",
        )
        old_course = Course(code="IT326", university=university)
        new_course = Course(code="IT327", university=university)
        account.favorite_courses = [old_course]
        session.add_all([account, old_course, new_course])
        session.commit()
        return account.id, old_course.id, new_course.id


def saved_favorite_ids(account_id):
    with Session(engine) as session:
        account = session.get(Account, account_id)
        return {course.id for course in account.favorite_courses}


def test_update_favorite_class_replaces_the_list(favorites):
    account_id, _, new_course_id = favorites

    assert Controller().update_favorite_class(account_id, [new_course_id]) is True
    assert saved_favorite_ids(account_id) == {new_course_id}


def test_update_favorite_class_clears_the_list(favorites):
    account_id, _, _ = favorites

    assert Controller().update_favorite_class(account_id, []) is True
    assert saved_favorite_ids(account_id) == set()


@pytest.mark.parametrize("invalid_input", ["duplicate", "unknown"])
def test_update_favorite_class_preserves_list_on_invalid_input(
    favorites, invalid_input
):
    account_id, old_course_id, new_course_id = favorites
    invalid_id = new_course_id if invalid_input == "duplicate" else -1

    with pytest.raises(HTTPException) as error:
        Controller().update_favorite_class(account_id, [new_course_id, invalid_id])

    assert error.value.status_code == 400
    assert saved_favorite_ids(account_id) == {old_course_id}


def test_remove_course_from_favorite_list(favorites):
    account_id, old_course_id, _ = favorites

    assert Controller().remove_course_from_favorite_list(account_id, old_course_id) is True
    assert saved_favorite_ids(account_id) == set()

def saved_reaction_ids(account_id):
    with Session(engine) as session:
        account = session.get(Account, account_id)
        assert account is not None
        return (
            {review.id for review in account.liked_reviews},
            {review.id for review in account.disliked_reviews},
        )


def test_like_review_switches_existing_dislike(reviewed_courses):
    account_id, review_id, *_ = reviewed_courses
    controller = Controller()

    assert controller.dislike_review(account_id, review_id) is True
    assert controller.like_review(account_id, review_id) is True
    assert saved_reaction_ids(account_id) == ({review_id}, set())


def test_dislike_review_switches_existing_like(reviewed_courses):
    account_id, review_id, *_ = reviewed_courses
    controller = Controller()

    assert controller.like_review(account_id, review_id) is True
    assert controller.dislike_review(account_id, review_id) is True
    assert saved_reaction_ids(account_id) == (set(), {review_id})


def test_get_top_rated_classes_returns_ten_highest(reviewed_courses):
    _, _, course_ids, _, _, _ = reviewed_courses
    result = Controller().get_top_rated_classes()
    assert [course.id for course in result] == course_ids[::-1][:10]


def test_get_bottom_rated_classes_returns_ten_lowest(reviewed_courses):
    _, _, course_ids, _, _, _ = reviewed_courses
    result = Controller().get_bottom_rated_classes()
    assert [course.id for course in result] == course_ids[:10]


def test_delete_class_removes_saved_course(reviewed_courses):
    account_id, _, _, course_id, _, _ = reviewed_courses

    assert Controller().delete_class(course_id, account_id) is True

    with Session(engine) as session:
        assert session.get(Course, course_id) is None


def test_update_class_saves_changed_code(reviewed_courses):
    account_id, _, _, course_id, university_id, university_name = reviewed_courses

    assert Controller().update_class(course_id, "IT398", "Renamed Class", university_name, account_id) is True

    with Session(engine) as session:
        course = session.get(Course, course_id)
        assert course is not None
        assert course.code == "IT398"
        assert course.university_id == university_id
