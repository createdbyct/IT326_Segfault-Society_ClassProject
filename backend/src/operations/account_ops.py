from sqlmodel import Session, select, or_, col
from sqlalchemy.orm import selectinload

from src.database import engine
from src.models.account import Account
from src.models.course import Course
from src.models.review import Review
from src.models.review_details import ReviewDetails


class AccountOps:
    def createAccount(self, username: str, password: str, email: str) -> bool:
        # Prepare statement for searching for the username and email in the existing accounts
        statement = select(Account).where(
            or_(
                col(Account.username) == username,
                col(Account.email) == email,
            )
        )

        with Session(engine, expire_on_commit=False) as session:
            # Return false if any matches were found for provided username and email
            existing_account = session.exec(statement).first()
            if existing_account:
                return False

            # Create new account object, the constructor generates the password hash
            account = Account(username, password, email)

            # Add the newly created account to the database
            # Again, the password is already hashed before this point in the constructor
            session.add(account)
            session.commit()

        return True

    def deleteAccount(self, account: Account) -> bool:
        with Session(engine) as session:
            # Return false if the account isn't saved in the database
            saved_account = session.get(Account, account.id) if account.id is not None else None
            if saved_account is None:
                return False

            # Remove the reviews created by the account (cascading delete)
            # Favorite courses, likes, and dislikes are removed from the link tables automatically
            for details in list(saved_account.review_details_created):
                # The review has to be deleted along with its review details
                if details.review is not None:
                    session.delete(details.review)
                session.delete(details)

            # Classes this account added stay, but no longer belong to anyone
            for course in session.exec(select(Course).where(Course.created_by_account_id == saved_account.id)).all():
                course.created_by_account_id = None

            # Remove the account from the database
            session.delete(saved_account)
            session.commit()

        return True

    def getAccountByID(self, id: int) -> Account | None:
        with Session(engine) as session:
            return session.get(Account, id)

    def getAccounts(
        self,
        username: str,
        email: str,
    ) -> list[Account]:
        with Session(engine) as session:
            statement = select(Account).where(Account.username == username)
            # Email is optional: leave it out to search by username only
            if email is not None:
                statement = statement.where(Account.email == email)
            return list(session.exec(statement).all())

    def updateAccount(
        self,
        username: str,
        old_password: str,
        new_password: str,
        email: str,
    ) -> bool:
        with Session(engine) as session:
            # Return false if the username doesn't exist
            statement = select(Account).where(col(Account.username) == username)
            saved_account = session.exec(statement).first()
            if saved_account is None:
                return False

            # Return false if the old password doesn't match the existing account's password hash
            if not saved_account.validatePassword(old_password):
                return False

            # Return false if the new email is already used by a different account
            if email and email != saved_account.email:
                statement = select(Account).where(col(Account.email) == email)
                if session.exec(statement).first():
                    return False

            # Generate the new password hash if a new password is provided
            if new_password:
                saved_account.updateInformation(saved_account.username, new_password)

            # Update the email if a new email is provided
            if email:
                saved_account.email = email

            # Save the updated account
            session.add(saved_account)
            session.commit()

        return True

    def login(self, username: str, password: str) -> bool:
        with Session(engine) as session:
            # Return false if the username doesn't exist
            statement = select(Account).where(col(Account.username) == username)
            saved_account = session.exec(statement).first()
            if saved_account is None:
                return False

            # Compare the password to the existing account's password hash
            return saved_account.validatePassword(password)

    def addFavoriteCourseToAccount(
        self,
        account: Account,
        course: Course,
    ) -> None:
        account.addFavoriteCourse(course)

    # Removes a class from the account's favorites
    def removeFavoriteCourseFromAccount(
        self,
        account: Account,
        course: Course,
    ) -> None:
        with Session(engine) as session:
            # Load (and lock) the saved account so two requests can't change it at once
            statement = select(Account).where(Account.id == account.id).with_for_update()
            saved_account = session.exec(statement).first()
            if saved_account is None:
                raise ValueError("Account must already be saved.")

            saved_course = session.get(Course, course.id) if course.id is not None else None
            if saved_course is None:
                raise ValueError("Course must already be saved.")

            saved_account.removeFavoriteCourse(saved_course)
            session.commit()

    # Likes a review (removes a dislike first)
    def likeReviewForAccount(
        self,
        account: Account,
        review: Review,
    ) -> None:
        with Session(engine) as session:
            # Load (and lock) the saved account so two requests can't change it at once
            statement = select(Account).where(Account.id == account.id).with_for_update()
            saved_account = session.exec(statement).first()
            if saved_account is None:
                raise ValueError("Account must already be saved.")

            saved_review = session.get(Review, review.id) if review.id is not None else None
            if saved_review is None:
                raise ValueError("Review must already be saved.")

            saved_account.likeReview(saved_review)
            session.commit()

    # Removes the account's like from a review
    def removeLikedReviewForAccount(
        self,
        account: Account,
        review: Review,
    ) -> None:
        with Session(engine) as session:
            # Load (and lock) the saved account so two requests can't change it at once
            statement = select(Account).where(Account.id == account.id).with_for_update()
            saved_account = session.exec(statement).first()
            if saved_account is None:
                raise ValueError("Account must already be saved.")

            saved_review = session.get(Review, review.id) if review.id is not None else None
            if saved_review is None:
                raise ValueError("Review must already be saved.")

            saved_account.removeLikedReview(saved_review)
            session.commit()

    # Dislikes a review (removes a like first)
    def dislikeReviewForAccount(
        self,
        account: Account,
        review: Review,
    ) -> None:
        with Session(engine) as session:
            # Load (and lock) the saved account so two requests can't change it at once
            statement = select(Account).where(Account.id == account.id).with_for_update()
            saved_account = session.exec(statement).first()
            if saved_account is None:
                raise ValueError("Account must already be saved.")

            saved_review = session.get(Review, review.id) if review.id is not None else None
            if saved_review is None:
                raise ValueError("Review must already be saved.")

            saved_account.dislikeReview(saved_review)
            session.commit()

    # Removes the account's dislike from a review
    def removeDislikedReviewForAccount(
        self,
        account: Account,
        review: Review,
    ) -> None:
        with Session(engine) as session:
            # Load (and lock) the saved account so two requests can't change it at once
            statement = select(Account).where(Account.id == account.id).with_for_update()
            saved_account = session.exec(statement).first()
            if saved_account is None:
                raise ValueError("Account must already be saved.")

            saved_review = session.get(Review, review.id) if review.id is not None else None
            if saved_review is None:
                raise ValueError("Review must already be saved.")

            saved_account.removeDislikedReview(saved_review)
            session.commit()

    # Records the account as the review's author
    def addReviewCreatedByAccount(
        self,
        account: Account,
        review: Review,
    ) -> None:
        with Session(engine) as session:
            # Load (and lock) the saved account so two requests can't change it at once
            statement = select(Account).where(Account.id == account.id).with_for_update()
            saved_account = session.exec(statement).first()
            if saved_account is None:
                raise ValueError("Account must already be saved.")

            saved_review = session.get(Review, review.id) if review.id is not None else None
            if saved_review is None:
                raise ValueError("Review must already be saved.")

            saved_account.addReviewCreated(saved_review)
            session.commit()

    # Removes the account as the review's author
    def removeReviewCreatedByAccount(
        self,
        account: Account,
        review: Review,
    ) -> None:
        with Session(engine) as session:
            # Load (and lock) the saved account so two requests can't change it at once
            statement = select(Account).where(Account.id == account.id).with_for_update()
            saved_account = session.exec(statement).first()
            if saved_account is None:
                raise ValueError("Account must already be saved.")

            saved_review = session.get(Review, review.id) if review.id is not None else None
            if saved_review is None:
                raise ValueError("Review must already be saved.")

            saved_account.removeReviewCreated(saved_review)
            session.commit()

    # The reviews this account wrote (Account.reviews_created), newest first, with each
    # review's class (and its university) and likes / dislikes loaded for the API
    def getReviewsCreatedForAccount(self, account: Account) -> list[Review]:
        with Session(engine) as session:
            saved_account = session.get(Account, account.id)
            if saved_account is None:
                return []
            ids = [review.id for review in saved_account.reviews_created]
            if not ids:
                return []
            statement = select(Review).where(col(Review.id).in_(ids)).options(
                selectinload(Review.review_details).selectinload(ReviewDetails.class_reviewed).selectinload(Course.university),
                selectinload(Review.liked_by),
                selectinload(Review.disliked_by),
            )
            reviews = {review.id: review for review in session.exec(statement).all()}
            return [reviews[i] for i in sorted(ids, reverse=True) if i in reviews]

    def getFavoriteCoursesForAccount(
        self,
        account: Account
    ) -> list[Course]:
        # Load each class's university and reviews too, so the API can show the university name and review count
        with Session(engine) as session:
            saved_account = session.get(Account, account.id)
            if saved_account is None:
                return []
            ids = [course.id for course in saved_account.getFavoriteCourses()]
            if not ids:
                return []
            statement = select(Course).where(col(Course.id).in_(ids)).options(
                selectinload(Course.university), selectinload(Course.reviews)
            )
            courses = {course.id: course for course in session.exec(statement).all()}
            return [courses[i] for i in ids if i in courses]

    # Replaces the account's whole favorites list
    def replaceFavoriteCoursesForAccount(
        self, account: Account, courses: list[Course]
    ) -> bool:
        with Session(engine) as session:
            # Load (and lock) the saved account so two requests can't change it at once
            statement = select(Account).where(Account.id == account.id).with_for_update()
            saved_account = session.exec(statement).first()
            if saved_account is None:
                raise ValueError("Account must already be saved.")

            saved_courses = []
            for course in courses:
                saved_course = session.get(Course, course.id) if course.id is not None else None
                if saved_course is None:
                    raise ValueError("Course must already be saved.")
                saved_courses.append(saved_course)

            saved_account.favorite_courses = saved_courses
            session.commit()
            return True
