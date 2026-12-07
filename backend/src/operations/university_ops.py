from typing import List, Optional

from sqlalchemy import func, inspect
from sqlmodel import Session, select

from src.database import engine
from src.models.course import Course
from src.models.university import University

class UniversityOps:
    # Creates a university.
    def createUniversity(self, university: University) -> None:
        with Session(engine) as session:
            session.add(university)
            session.commit()
            session.refresh(university)

    # Deletes a university.
    def deleteUniversity(self, university: University) -> None:
        with Session(engine) as session:
            university = session.merge(university)
            session.delete(university)
            session.commit()

    # Gets a university by its ID.
    def getUniversityById(self, university_id: int) -> Optional[University]:
        with Session(engine) as session:
            return session.get(University, university_id)

    # Gets a university by its exact name. Returns None if there isn't one.
    def getUniversityByName(self, name: str) -> Optional[University]:
        with Session(engine) as session:
            # Ignores upper / lower case: "illinois state university" finds "Illinois State University"
            statement = select(University).where(func.lower(University.name) == (name or "").strip().lower())
            return session.exec(statement).first()

    # Updates a university's name.
    def updateUniversity(self, university: University, name: str) -> University:
        with Session(engine) as session:
            university = session.merge(university)
            university.update_name(name)
            session.add(university)
            session.commit()
            session.refresh(university)
            return university

    # Adds a course to a university.
    def addCourseToUniversity(self, university: University, course: Course) -> None:
        with Session(engine) as session:
            university = session.merge(university)
            course = session.merge(course)
            university.add_course(course)
            session.commit()

    # Removes a course from a university.
    # Courses require a university_id, so removing one means deleting its row.
    def removeCourseFromUniversity(self, university: University, course: Course) -> None:
        # The objects passed into this method may be detached from their original
        # sessions. Get their primary keys from SQLAlchemy's identity state so
        # accessing an expired attribute does not raise DetachedInstanceError.
        university_identity = inspect(university).identity
        course_identity = inspect(course).identity

        if university_identity is None or course_identity is None:
            return

        university_id = university_identity[0]
        course_id = course_identity[0]

        with Session(engine) as session:
            saved_university = session.get(University, university_id)
            saved_course = session.get(Course, course_id)

            # Do nothing if either record is missing or the course belongs
            # to a different university.
            if (
                saved_university is None
                or saved_course is None
                or saved_course.university_id != university_id
            ):
                return

            # Course.university_id is NOT NULL, so it cannot be detached by
            # setting the relationship to None. Remove the course row instead.
            session.delete(saved_course)
            session.commit()