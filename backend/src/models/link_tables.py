from sqlmodel import Field, Relationship, Session, SQLModel, create_engine

class FavoriteCourse(SQLModel, table=True):
    __tablename__ = "FavoriteCourses"
    account_id: int | None = Field(default=None, foreign_key="Accounts.id", primary_key=True)
    course_id: int | None = Field(default=None, foreign_key="Courses.id", primary_key=True)

class ReviewLike(SQLModel, table=True):
    __tablename__ = "ReviewLikes"
    account_id: int | None = Field(default=None, foreign_key="Accounts.id", primary_key=True)
    review_id: int | None = Field(default=None, foreign_key="Reviews.id", primary_key=True)

class ReviewDislike(SQLModel, table=True):
    __tablename__ = "ReviewDislikes"
    account_id: int | None = Field(default=None, foreign_key="Accounts.id", primary_key=True)
    review_id: int | None = Field(default=None, foreign_key="Reviews.id", primary_key=True)
