from typing import List, Optional

from sqlalchemy import func
from sqlmodel import Session, select

from src.database import engine
from src.models.professor import Professor
from src.models.review_details import ReviewDetails
from src.models.university import University


# Operations for a Professor at a university
class ProfessorOps:

    # Creates a professor
    def createProfessor(self, professor: Professor) -> None:
        with Session(engine, expire_on_commit=False) as session:
            session.add(professor)
            session.commit()
            session.refresh(professor)

    # Deletes a professor
    def deleteProfessor(self, professor: Professor) -> None:
        with Session(engine) as session:
            saved = session.get(Professor, professor.id)
            if saved is not None:
                session.delete(saved)
                session.commit()

    # Gets a professor by their ID
    def getProfessorByID(self, id: int) -> Optional[Professor]:
        with Session(engine) as session:
            return session.get(Professor, id)

    # Gets professors with this exact name, optionally only at one university
    def getProfessors(self, name: str, university: Optional[University] = None) -> List[Professor]:
        with Session(engine) as session:
            # Ignores upper / lower case: "jane smith" finds "Jane Smith"
            statement = select(Professor).where(func.lower(Professor.name) == (name or "").strip().lower())
            if university is not None:
                statement = statement.where(Professor.university_id == university.id)
            return list(session.exec(statement).all())

    # Updates a professor's name and/or university
    def updateProfessor(self, professor: Professor, name: str, university: University) -> Professor:
        with Session(engine, expire_on_commit=False) as session:
            saved = session.get(Professor, professor.id)
            if saved is None:
                raise ValueError("Professor must already be saved.")
            if university is not None:
                university = session.merge(university)
            saved.updateDetails(name, university)
            session.add(saved)
            session.commit()
            session.refresh(saved)
            return saved

    # Links a review's details to a professor
    def addReviewDetailsToProfessor(self, professor: Professor, review_details: ReviewDetails) -> None:
        with Session(engine) as session:
            saved_professor = session.get(Professor, professor.id)
            saved_details = session.get(ReviewDetails, review_details.id)
            if saved_professor is None or saved_details is None:
                raise ValueError("Professor and review details must already be saved.")
            saved_professor.addReviewDetails(saved_details)
            session.commit()
