from collections.abc import Callable
from typing import TypeVar

from sqlmodel import Session, SQLModel, select, or_, col

from src.database import engine
from src.models.account import Account
from src.models.course import Course
from src.models.review import Review


Related = TypeVar("Related", bound=SQLModel)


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
                self._delete_review(session, details)

            # Remove the account from the database
            session.delete(saved_account)
            session.commit()

        return True

    def getAccountByID(self, id: int) -> Account | None:
        with Session(engine) as session:
            return session.get(Account, id)

    def getAccountByUsername(self, username: str) -> Account | None:
        with Session(engine) as session:
            return self._get_by_username(session, username)

    def getAccounts(
        self,
        username: str,
        email: str,
    ) -> list[Account]:
        with Session(engine) as session:
            statement = select(Account).where(
                Account.username == username,
                Account.email == email,
            )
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
            saved_account = self._get_by_username(session, username)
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
            saved_account = self._get_by_username(session, username)
            if saved_account is None:
                return False

            # Compare the password to the existing account's password hash
            return saved_account.validatePassword(password)

    @staticmethod
    def _get_by_username(
        session: Session,
        username: str,
    ) -> Account | None:
        statement = select(Account).where(col(Account.username) == username)
        return session.exec(statement).first()

    @staticmethod
    def _delete_review(
        session: Session,
        details,
    ) -> None:
        # The review has to be deleted along with its review details
        if details.review is not None:
            session.delete(details.review)
        session.delete(details)

    def addFavoriteCourseToAccount(
        self,
        account: Account,
        course: Course,
    ) -> None:
        account.addFavoriteCourse(course)
        #self._change_relationship(
        #    account,
        #    Course,
        #    course.id,
        #    Account.addFavoriteCourse,
        #)

    def removeFavoriteCourseFromAccount(
        self,
        account: Account,
        course: Course,
    ) -> None:
        self._change_relationship(
            account,
            Course,
            course.id,
            Account.removeFavoriteCourse,
        )

    def likeReviewForAccount(
        self,
        account: Account,
        review: Review,
    ) -> None:
        self._change_relationship(
            account,
            Review,
            review.id,
            Account.likeReview,
        )

    def removeLikedReviewForAccount(
        self,
        account: Account,
        review: Review,
    ) -> None:
        self._change_relationship(
            account,
            Review,
            review.id,
            Account.removeLikedReview,
        )

    def dislikeReviewForAccount(
        self,
        account: Account,
        review: Review,
    ) -> None:
        self._change_relationship(
            account,
            Review,
            review.id,
            Account.dislikeReview,
        )

    def removeDislikedReviewForAccount(
        self,
        account: Account,
        review: Review,
    ) -> None:
        self._change_relationship(
            account,
            Review,
            review.id,
            Account.removeDislikedReview,
        )

    def addReviewCreatedByAccount(
        self,
        account: Account,
        review: Review,
    ) -> None:
        self._change_relationship(
            account,
            Review,
            review.id,
            Account.addReviewCreated,
        )

    def removeReviewCreatedByAccount(
        self,
        account: Account,
        review: Review,
    ) -> None:
        self._change_relationship(
            account,
            Review,
            review.id,
            Account.removeReviewCreated,
        )

    def getFavoriteCoursesForAccount(
        self,
        account: Account
    ) -> list[Course]:
        return account.getFavoriteCourses()

    def _change_relationship(
        self,
        account: Account,
        model: type[Related],
        related_id: int | None,
        change: Callable[[Account, Related], None],
    ) -> None:
        with Session(engine) as session:
            saved_account = self._lock_account(session, account.id)

            related = self._get_saved(
                session,
                model,
                related_id,
            )

            change(saved_account, related)
            session.commit()

    @staticmethod
    def _get_saved(
        session: Session,
        model: type[Related],
        id: int | None,
    ) -> Related:
        record = session.get(model, id) if id is not None else None

        if record is None:
            raise ValueError(
                f"{model.__name__} must already be saved."
            )
        return record
    def replaceFavoriteCoursesForAccount(
        self, account: Account, courses: list[Course]
    ) -> bool:
        with Session(engine) as session:
            saved_account = self._lock_account(session, account.id)
            saved_courses = [
                self._get_saved(session, Course, course.id)
                for course in courses
            ]
            saved_account.favorite_courses = saved_courses
            session.commit()
            return True

    @staticmethod
    def _lock_account(session: Session, account_id: int | None) -> Account:
        statement = select(Account).where(Account.id == account_id).with_for_update()
        account = session.exec(statement).first()
        if account is None:
            raise ValueError("Account must already be saved.")
        return account