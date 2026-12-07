from sqlmodel import SQLModel, Field, Relationship
from typing import Optional

# Model for a Professor at a university
class Professor(SQLModel, table=True):
    __tablename__ = "Professors"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True, nullable=False)
    university_id: int = Field(default=None, foreign_key="Universities.id")
    university: University = Relationship(back_populates="professors")
    review_details: list["ReviewDetails"] = Relationship(back_populates="professor")

    # Constructor
    def __init__(self, name: str, **data):
        super().__init__(name=name, **data)

    # Links a review's details to this professor
    def addReviewDetails(self, rd: "ReviewDetails") -> None:
        if rd not in self.review_details:
            self.review_details.append(rd)

    # Updates the professor's name and/or university
    def updateDetails(self, name: str, university: "University") -> "Professor":
        if name is not None and name.strip():
            self.name = name.strip()
        if university is not None:
            self.university = university
        return self
