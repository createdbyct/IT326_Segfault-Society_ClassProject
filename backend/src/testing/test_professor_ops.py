from sqlmodel import Session, select

from src.database import engine
from src.models.account import Account
from src.models.course import Course
from src.models.professor import Professor
from src.models.review import Review  # noqa: F401 (every model must be imported)
from src.models.review_details import ReviewDetails
from src.models.university import University
from src.operations.professor_ops import ProfessorOps
from src.operations.university_ops import UniversityOps

professor_ops = ProfessorOps()


def make_university(name):
    university = University(name=name)
    UniversityOps().createUniversity(university)
    return university


def test_create_and_get_professor():
    uni = make_university("prof test university a")
    p = Professor("test professor", university_id=uni.id)
    professor_ops.createProfessor(p)
    assert p.id is not None
    assert professor_ops.getProfessorByID(p.id).name == "test professor"


def test_get_professors_filters_by_university():
    uni_a = make_university("prof test university b")
    uni_c = make_university("prof test university c")
    professor_ops.createProfessor(Professor("same name", university_id=uni_a.id))
    professor_ops.createProfessor(Professor("same name", university_id=uni_c.id))
    assert len(professor_ops.getProfessors("same name")) == 2
    only_a = professor_ops.getProfessors("same name", uni_a)
    assert [p.university_id for p in only_a] == [uni_a.id]
    assert professor_ops.getProfessors("nobody", uni_a) == []


def test_update_professor():
    uni_a = make_university("prof test university d")
    uni_e = make_university("prof test university e")
    p = Professor("old name", university_id=uni_a.id)
    professor_ops.createProfessor(p)
    updated = professor_ops.updateProfessor(p, "new name", uni_e)
    assert updated.name == "new name" and updated.university_id == uni_e.id


def test_delete_professor():
    uni = make_university("prof test university f")
    p = Professor("to delete", university_id=uni.id)
    professor_ops.createProfessor(p)
    professor_ops.deleteProfessor(p)
    assert professor_ops.getProfessorByID(p.id) is None


def test_add_review_details_to_professor():
    uni = make_university("prof test university g")
    p1 = Professor("first", university_id=uni.id)
    p2 = Professor("second", university_id=uni.id)
    professor_ops.createProfessor(p1)
    professor_ops.createProfessor(p2)
    with Session(engine, expire_on_commit=False) as session:
        account = Account(username="profopsuser", email="profops@test.edu", password_hash="x")
        course = Course(code="PRF 101", university=session.get(University, uni.id))
        session.add_all([account, course])
        session.commit()
        rd = ReviewDetails(class_id=course.id, created_by_account_id=account.id, professor_id=p1.id,
                           grade_received="A", semester_taken="Fall", year_taken="2026",
                           textbook_required=False, attendance_required=False)
        session.add(rd)
        session.commit()
    professor_ops.addReviewDetailsToProfessor(p2, rd)
    with Session(engine) as session:
        assert session.get(ReviewDetails, rd.id).professor_id == p2.id


def test_get_university_by_name():
    university = make_university("Illinois State University test")
    found = UniversityOps().getUniversityByName("Illinois State University test")
    assert found is not None and found.id == university.id
    assert UniversityOps().getUniversityByName("no such school") is None
