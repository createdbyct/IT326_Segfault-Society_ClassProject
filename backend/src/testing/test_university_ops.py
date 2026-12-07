import uuid

import pytest
from sqlmodel import Session

from src.models.user import User
from src.models.account import Account
from src.models.university import University
from src.models.review import Review
from src.models.review_details import ReviewDetails
from src.models.professor import Professor
from src.models.course import Course
from src.database import engine
from src.operations.university_ops import UniversityOps


# Creates a UniversityOps object for testing.
@pytest.fixture
def university_ops():
    return UniversityOps()


# Tracks test records and deletes them after each test.
@pytest.fixture
def test_records():
    records = {"university_ids": [], "course_ids": []}
    yield records

    with Session(engine) as session:
        for course_id in records["course_ids"]:
            course = session.get(Course, course_id)
            if course is not None:
                session.delete(course)

        session.commit()

        for university_id in records["university_ids"]:
            university = session.get(University, university_id)
            if university is not None:
                session.delete(university)

        session.commit()


# Creates a university with a unique name.
def make_university(university_ops, test_records):
    university = University(name=f"university-{uuid.uuid4().hex}")
    university_ops.createUniversity(university)
    test_records["university_ids"].append(university.id)
    return university_ops.getUniversityById(university.id)


# Creates a course connected to a university.
def make_course(university, test_records):
    course = Course(
        code=f"IT{uuid.uuid4().hex[:6].upper()}",
        university=university,
        rating=3.5,
    )
    with Session(engine) as session:
        session.add(course)
        session.commit()
        session.refresh(course)
        course_id = course.id

    test_records["course_ids"].append(course_id)
    with Session(engine) as session:
        return session.get(Course, course_id)


# Tests creating a university.
def test_create_university(university_ops, test_records):
    university = University(name=f"university-{uuid.uuid4().hex}")

    university_ops.createUniversity(university)
    test_records["university_ids"].append(university.id)

    saved_university = university_ops.getUniversityByName(university.name)
    assert saved_university is not None
    assert saved_university.id == university.id
    assert saved_university.name == university.name


# Tests deleting a university.
def test_delete_university(university_ops, test_records):
    university = make_university(university_ops, test_records)
    university_id = university.id
    university_name = university.name

    university_ops.deleteUniversity(university)
    test_records["university_ids"].remove(university_id)

    assert university_ops.getUniversityByName(university_name) is None
    assert university_ops.getUniversityById(university_id) is None


# Tests retrieving a university by its ID.
def test_get_university_by_id(university_ops, test_records):
    university = make_university(university_ops, test_records)

    result = university_ops.getUniversityById(university.id)

    assert result is not None
    assert result.id == university.id
    assert result.name == university.name


# Tests retrieving a university by its name.
def test_get_university_by_name(university_ops, test_records):
    university = make_university(university_ops, test_records)

    result = university_ops.getUniversityByName(university.name)

    assert result is not None
    assert result.id == university.id
    assert result.name == university.name


# Tests updating a university's name.
def test_update_university(university_ops, test_records):
    university = make_university(university_ops, test_records)
    updated_name = f"updated-university-{uuid.uuid4().hex}"

    result = university_ops.updateUniversity(university, updated_name)

    assert result.name == updated_name
    saved_university = university_ops.getUniversityById(university.id)
    assert saved_university is not None
    assert saved_university.name == updated_name


# Tests adding a course to a university.
def test_add_course_to_university(university_ops, test_records):
    target_university = make_university(university_ops, test_records)
    original_university = make_university(university_ops, test_records)
    course = make_course(original_university, test_records)

    university_ops.addCourseToUniversity(target_university, course)

    with Session(engine) as session:
        saved_course = session.get(Course, course.id)
        assert saved_course is not None
        assert saved_course.university_id == target_university.id

        saved_university = session.get(University, target_university.id)
        assert saved_university is not None
        assert any(item.id == course.id for item in saved_university.courses)


# Tests removing a course from a university.
def test_remove_course_from_university(university_ops, test_records):
    university = make_university(university_ops, test_records)
    course = make_course(university, test_records)

    # Save IDs before using the detached database objects.
    university_id = test_records["university_ids"][-1]
    course_id = test_records["course_ids"][-1]

    university_ops.removeCourseFromUniversity(university, course)

    with Session(engine) as session:
        assert session.get(Course, course_id) is None

        saved_university = session.get(University, university_id)
        assert saved_university is not None