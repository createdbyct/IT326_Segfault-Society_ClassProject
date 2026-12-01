from collections.abc import Callable
from typing import TypeVar
import bcrypt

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
            # Return false if any matches were found for provided username and password
            existing_account = session.exec(statement).first()
            if existing_account:
                return False

            # Create new account object while generating password hash
            salt = bcrypt.gensalt()
            account = Account(username = username,
                              email = email,
                              password_hash = bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")
                              )
            
            # Add the newly created account to the database
            session.add(account)
            session.commit()
            
        return True

    def deleteAccount(self, username: str, password: str) -> None:
        with Session(engine) as session:
            saved_account = self._get_saved(
                session,
                Account,
                account.id,
            )
            session.delete(saved_account)
            session.commit()

    def getAccountByID(self, id: int) -> Account | None:
        with Session(engine) as session:
            return session.get(Account, id)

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
        account: Account,
        username: str,
        password: str,
    ) -> Account:
        with Session(engine, expire_on_commit=False) as session:
            saved_account = self._get_saved(
                session,
                Account,
                account.id,
            )

            saved_account.updateInformation(username, password)
            session.commit()
            session.refresh(saved_account)

            return saved_account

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
            saved_account = self._get_saved(
                session,
                Account,
                account.id,
            )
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