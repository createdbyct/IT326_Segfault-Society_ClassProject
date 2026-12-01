from uuid import uuid4

from sqlmodel import Session
import pytest

from src.models.review import Review
from src.testing.test_use_cases_21_28 import reviewed_courses
from src.database import engine
from src.models import professor, review, review_details
from src.models.account import Account
from src.models.course import Course
from src.models.university import University
from src.operations.account_ops import AccountOps

def create_test_account(ops):
    tag = uuid4().hex
    account = Account(
        username=f"user-{tag}",
        email=f"{tag}@example.com",
        password_hash="test-only",
    )
    ops.createAccount(account)
    assert account.id is not None
    return account

def test_replace_favorite_courses_for_account():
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
        account_id = account.id
        new_course_id = new_course.id

    ops = AccountOps()
    assert ops.replaceFavoriteCoursesForAccount(account, [new_course]) is True

    with Session(engine) as session:
        saved = session.get(Account, account_id)
        assert {course.id for course in saved.favorite_courses} == {new_course_id}

def test_get_accounts_requires_matching_username_and_email():
    ops = AccountOps()
    account = create_test_account(ops)

    matches = ops.getAccounts(account.username, account.email)
    assert [match.id for match in matches] == [account.id]
    assert ops.getAccounts(account.username, "missing@example.com") == []


def test_update_account_saves_username_and_password():
    ops = AccountOps()
    account = create_test_account(ops)
    new_username = f"updated-{uuid4().hex}"

    ops.updateAccount(account, new_username, "new-password")

    with Session(engine) as session:
        saved = session.get(Account, account.id)
        assert saved is not None
        assert saved.username == new_username
        assert saved.validatePassword("new-password")

def test_get_account_by_id_and_delete_account():
    ops = AccountOps()
    account = create_test_account(ops)
    account_id = account.id

    saved = ops.getAccountByID(account_id)
    assert saved is not None
    assert saved.email == account.email
    assert ops.getAccountByID(-1) is None

    ops.deleteAccount(saved)
    assert ops.getAccountByID(account_id) is None


def test_add_get_and_remove_favorite_course():
    ops = AccountOps()
    account = create_test_account(ops)

    with Session(engine, expire_on_commit=False) as session:
        university = University(name=f"Test University {uuid4().hex}")
        course = Course(code="IT326", university=university)
        session.add(course)
        session.commit()
        course_id = course.id

    ops.addFavoriteCourseToAccount(account, course)
    assert {item.id for item in ops.getFavoriteCoursesForAccount(account)} == {
        course_id
    }

    with Session(engine) as session:
        saved_course = session.get(Course, course_id)
        assert saved_course is not None

    ops.removeFavoriteCourseFromAccount(account, saved_course)
    assert ops.getFavoriteCoursesForAccount(account) == []

@pytest.mark.parametrize(
    ("add_method", "remove_method", "relationship"),
    [
        ("likeReviewForAccount", "removeLikedReviewForAccount", "liked_reviews"),
        (
            "dislikeReviewForAccount",
            "removeDislikedReviewForAccount",
            "disliked_reviews",
        ),
    ],
)
def test_add_and_remove_review_reaction(
    reviewed_courses, add_method, remove_method, relationship
):
    account_id, review_id, *_ = reviewed_courses
    ops = AccountOps()

    with Session(engine) as session:
        account = session.get(Account, account_id)
        review = session.get(Review, review_id)
        assert account is not None
        assert review is not None

    getattr(ops, add_method)(account, review)

    with Session(engine) as session:
        saved = session.get(Account, account_id)
        assert saved is not None
        assert {item.id for item in getattr(saved, relationship)} == {review_id}

    getattr(ops, remove_method)(account, review)

    with Session(engine) as session:
        saved = session.get(Account, account_id)
        assert saved is not None
        assert list(getattr(saved, relationship)) == []