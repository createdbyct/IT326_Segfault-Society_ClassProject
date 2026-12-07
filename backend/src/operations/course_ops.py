from sqlmodel import Session, select, or_
from typing import List, Optional
from src.database import engine
from src.models.course import Course
from src.models.university import University
from src.models.review_details import ReviewDetails
from src.models.review import Review
from src.models.account import Account
from src.models.review import Review
from sqlalchemy.orm import selectinload

# Operations for a Course at a university
class CourseOps:
    def createCourse(self, course: Course) -> None:
        with Session(engine) as session:
            session.add(course)
            session.commit()
            session.refresh(course)
            return course.id

    def deleteCourse(self, course: Course) -> None:
        with Session(engine) as session:
            db_course = session.get(Course, course.id)
            if db_course is not None:
                session.delete(db_course)
                session.commit()

    def getCourseByID(self, id: int) -> Optional[Course]:
        with Session(engine) as session:
            # Load its university and reviews too, so the API can show the university name and review count
            return session.get(Course, id, options=[selectinload(Course.university), selectinload(Course.reviews)])

    def getCourses(self, s: str, university: University) -> List[Course]:
        with Session(engine) as session:
            statement = select(Course).options(selectinload(Course.reviews), selectinload(Course.university))
            if s:
                # Matches any part of the course code or the class name
                statement = statement.where(or_(Course.code.ilike(f"%{s}%"), Course.name.ilike(f"%{s}%")))
            if university is not None:
                statement = statement.where(Course.university == university)
            return list(session.exec(statement).all())

    def updateCourseDetails(self, course: Course, s: str, university: University, name: str = None) -> Course:
        with Session(engine, expire_on_commit=False) as session:
            # Change the saved copy in this session (the course passed in may carry its own loaded university)
            saved = session.get(Course, course.id)
            if saved is None:
                raise ValueError("Course must already be saved.")
            if university is not None:
                university = session.merge(university)
            saved.update_details(s, university, name)
            session.commit()
            session.refresh(saved)
            return saved

    def updateCourseRating(self, course: Course, rating: float) -> Course:
        with Session(engine) as session:
            session.add(course)
            course.update_rating(rating)
            session.commit()
            session.refresh(course)
            return course

    def addReviewToCourse(self, course: Course, rd: ReviewDetails) -> None:
        with Session(engine) as session:
            session.add(course)
            course.add_review(rd)
            session.commit()

    def removeReviewFromCourse(self, courses: Course, rd: ReviewDetails) -> None:
        with Session(engine) as session:
            session.add(courses)
            courses.remove_review(rd)
            session.commit()

    def addFavoritedByToCourse(self, course: Course, account: Account) -> None:
        with Session(engine) as session:
            session.add(course)
            course.add_favorited_by(account)
            session.commit()

    def removeFavoritedByFromCourse(self, course: Course, account: Account) -> None:
        with Session(engine) as session:
            session.add(course)
            course.remove_favorited_by(account)
            session.commit()

    def updateCourseRatingBasedOnReviews(self, course: Course):
        course_id = course.id
        rating = 0.0
        with Session(engine) as session:
            #get all reviews for this course
            statement = select(Review).join(ReviewDetails).join(Course).where(Course.id==course_id)
            results = session.exec(statement)
            reviews = results.all()
            for r in reviews:
                rating += r.rating
            # A class with no reviews left goes back to 0.0 (and avoids dividing by zero)
            rating = rating / len(reviews) if reviews else 0.0
        course.update_rating(rating)
            
