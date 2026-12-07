"""The API routes.

Every route calls exactly one Controller method, on the one shared Controller below,
and turns the result into JSON. Routes never talk to the Service, the Ops classes or
the database directly.

Signed-in routes need the header `Authorization: Bearer <token>` (the token comes from
POST /auth/signin).
"""
from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel

from src.auth import create_token, read_token
from src.controller import Controller

# One Controller for the whole app, shared by every request and every user.
# It keeps the list of logged-in usernames (logged_in_accounts), so there must only be one.
controller = Controller()

router = APIRouter()

# Reads "Authorization: Bearer <token>" and adds the Authorize button to the /docs page.
# auto_error=False so a missing token gets our own 401 message below.
bearer = HTTPBearer(auto_error=False)


# ---------- who is calling ----------

def signed_in_username(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> str:
    """The username of the signed-in caller. 401 if there's no valid token, or they've logged out."""
    username = read_token(credentials.credentials) if credentials else None
    if username is None or username not in controller.logged_in_accounts:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sign in to continue")
    return username


def signed_in_account(username: str = Depends(signed_in_username)):
    """The signed-in caller's account."""
    account = controller.get_account(username)
    if account is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sign in to continue")
    return account


def viewer_id(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> int | None:
    """The signed-in caller's account id, or None for visitors. For routes anyone can use."""
    username = read_token(credentials.credentials) if credentials else None
    if username is None or username not in controller.logged_in_accounts:
        return None
    account = controller.get_account(username)
    return account.id if account else None


# ---------- turning results into JSON (passwords and hashes never leave the server) ----------

def account_json(account) -> dict:
    return {
        "id": account.id,
        "username": account.username,
        "email": account.email,
        "created_at": account.created_at.isoformat() if account.created_at else None,
    }


def course_json(course) -> dict:
    return {
        "id": course.id,
        "code": course.code,
        "name": course.name,
        "rating": course.rating,
        "review_count": len(course.reviews),
        "university_id": course.university_id,
        "university": course.university.name if course.university else None,
        "created_by_account_id": course.created_by_account_id,
    }


def professor_json(professor) -> dict:
    return {"id": professor.id, "name": professor.name, "university_id": professor.university_id}


def review_json(review, viewer: int | None = None) -> dict:
    """viewer = the signed-in caller's account id, to say whether they liked / disliked it."""
    details = review.get_review_details()
    liked = [a.id for a in review.get_liked_by()]
    disliked = [a.id for a in review.get_disliked_by()]
    return {
        "id": review.id,
        "rating": review.rating,
        "comment": review.comment,
        "course_id": details.class_id,
        "account_id": details.created_by_account_id,
        "professor_id": details.professor_id,
        "grade_received": details.grade_received,
        "semester_taken": details.semester_taken,
        "year_taken": details.year_taken,
        "textbook_required": details.textbook_required,
        "attendance_required": details.attendance_required,
        "likes": len(liked),
        "dislikes": len(disliked),
        "liked_by_me": viewer is not None and viewer in liked,
        "disliked_by_me": viewer is not None and viewer in disliked,
    }


# ---------- request bodies ----------

class SignUpBody(BaseModel):
    username: str
    email: str
    password: str


class SignInBody(BaseModel):
    username: str
    password: str


class UpdateAccountBody(BaseModel):
    old_password: str
    new_password: str | None = None
    email: str | None = None


class DeleteAccountBody(BaseModel):
    password: str


class UniversityBody(BaseModel):
    name: str


class ProfessorBody(BaseModel):
    name: str
    university: str


class CourseBody(BaseModel):
    code: str
    name: str
    university: str


class NewReviewBody(BaseModel):
    grade_received: str
    semester_taken: str
    year_taken: str
    textbook_required: bool
    attendance_required: bool
    professor_id: int
    rating: float
    comment: str


class UpdateReviewBody(BaseModel):
    rating: float
    comment: str


class FavoritesBody(BaseModel):
    course_ids: list[int]


# ---------- accounts (use cases 1-5) ----------

@router.post("/auth/signup", status_code=status.HTTP_201_CREATED, tags=["accounts"])
def sign_up(body: SignUpBody):
    if not controller.create_new_account(body.username, body.password, body.email):
        raise HTTPException(
            status_code=400,
            detail="Couldn't create the account. The username or email may be taken, or doesn't meet the requirements.",
        )
    return {"username": body.username, "email": body.email}


@router.post("/auth/signin", tags=["accounts"])
def sign_in(body: SignInBody):
    if not controller.login(body.username, body.password):
        raise HTTPException(status_code=401, detail="Username or password is incorrect")
    return {"token": create_token(body.username), "username": body.username}


@router.post("/auth/signout", status_code=status.HTTP_204_NO_CONTENT, tags=["accounts"])
def sign_out(username: str = Depends(signed_in_username)):
    controller.logout(username)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me", tags=["accounts"])
def get_me(account=Depends(signed_in_account)):
    return account_json(account)


@router.patch("/me", tags=["accounts"])
def update_me(body: UpdateAccountBody, username: str = Depends(signed_in_username)):
    if not controller.update_account(username, body.old_password, body.new_password, body.email):
        raise HTTPException(
            status_code=400,
            detail="Couldn't update the account. Check your current password and the new details.",
        )
    return {"updated": True}


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT, tags=["accounts"])
def delete_me(body: DeleteAccountBody, username: str = Depends(signed_in_username)):
    if not controller.delete_account(username, body.password):
        raise HTTPException(status_code=400, detail="Couldn't delete the account. Check your password.")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------- classes (use cases 6-8, 18, 25-28) ----------

@router.get("/classes", tags=["classes"])
def search_classes(code: str = "", university: str | None = None):
    return [course_json(c) for c in controller.get_courses(code, university)]


@router.get("/rankings/top", tags=["classes"])
def top_rated_classes():
    return [course_json(c) for c in controller.get_top_rated_classes()]


@router.get("/rankings/bottom", tags=["classes"])
def bottom_rated_classes():
    return [course_json(c) for c in controller.get_bottom_rated_classes()]


@router.get("/classes/{course_id}", tags=["classes"])
def get_class(course_id: int):
    course = controller.get_course(course_id)
    if course is None:
        raise HTTPException(status_code=404, detail="Class does not exist")
    return course_json(course)


@router.post("/classes", status_code=status.HTTP_201_CREATED, tags=["classes"])
def create_class(body: CourseBody, account=Depends(signed_in_account)):
    return {"id": controller.create_course(body.code, body.name, body.university, account.id)}


@router.put("/classes/{course_id}", tags=["classes"])
def update_class(course_id: int, body: CourseBody, account=Depends(signed_in_account)):
    return {"updated": controller.update_class(course_id, body.code, body.name, body.university, account.id)}


@router.delete("/classes/{course_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["classes"])
def delete_class(course_id: int, account=Depends(signed_in_account)):
    controller.delete_class(course_id, account.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------- professors ----------

@router.get("/professors", tags=["professors"])
def search_professors(name: str = "", university: str | None = None):
    return [professor_json(p) for p in controller.get_professors(name, university)]


@router.post("/professors", status_code=status.HTTP_201_CREATED, tags=["professors"])
def create_professor(body: ProfessorBody, account=Depends(signed_in_account)):
    return {"id": controller.create_professor(body.name, body.university)}


# ---------- universities ----------

@router.post("/universities", status_code=status.HTTP_201_CREATED, tags=["universities"])
def create_university(body: UniversityBody, account=Depends(signed_in_account)):
    return {"id": controller.create_university(body.name)}


# ---------- reviews (use cases 9-17, 23-24) ----------

@router.get("/classes/{course_id}/reviews", tags=["reviews"])
def class_reviews(
    course_id: int,
    grade: str | None = None,
    semester: str | None = None,
    year: str | None = None,
    textbook: bool | None = None,
    attendance: bool | None = None,
    professor: str | None = None,
    rating: float | None = None,
    viewer: int | None = Depends(viewer_id),
):
    reviews = controller.get_reviews(course_id, grade, semester, year, textbook, attendance, professor, rating)
    return [review_json(r, viewer) for r in reviews]


@router.get("/classes/{course_id}/reviews/by-likes", tags=["reviews"])
def class_reviews_by_likes(course_id: int, viewer: int | None = Depends(viewer_id)):
    return [review_json(r, viewer) for r in controller.get_reviews_ordered_by_likes(course_id)]


@router.post("/classes/{course_id}/reviews", status_code=status.HTTP_201_CREATED, tags=["reviews"])
def create_review(course_id: int, body: NewReviewBody, account=Depends(signed_in_account)):
    review_id = controller.create_reviews(
        course_id,
        account.id,
        body.grade_received,
        body.semester_taken,
        body.year_taken,
        body.textbook_required,
        body.attendance_required,
        body.professor_id,
        body.rating,
        body.comment,
    )
    return {"id": review_id}


@router.patch("/reviews/{review_id}", tags=["reviews"])
def update_review(review_id: int, body: UpdateReviewBody, account=Depends(signed_in_account)):
    controller.update_class_review(review_id, account.id, body.rating, body.comment)
    return {"updated": True}


@router.delete("/reviews/{review_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["reviews"])
def delete_review(review_id: int, account=Depends(signed_in_account)):
    controller.delete_review(review_id, account.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/reviews/{review_id}/like", tags=["reviews"])
def like_review(review_id: int, account=Depends(signed_in_account)):
    return {"liked": controller.like_review(account.id, review_id)}


@router.post("/reviews/{review_id}/dislike", tags=["reviews"])
def dislike_review(review_id: int, account=Depends(signed_in_account)):
    return {"disliked": controller.dislike_review(account.id, review_id)}


@router.delete("/reviews/{review_id}/like", status_code=status.HTTP_204_NO_CONTENT, tags=["reviews"])
def remove_like(review_id: int, account=Depends(signed_in_account)):
    controller.remove_like_review(account.id, review_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/reviews/{review_id}/dislike", status_code=status.HTTP_204_NO_CONTENT, tags=["reviews"])
def remove_dislike(review_id: int, account=Depends(signed_in_account)):
    controller.remove_dislike_review(account.id, review_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------- favorites (use cases 19-22) ----------

@router.get("/me/reviews", tags=["reviews"])
def my_reviews(account=Depends(signed_in_account)):
    """The reviews you wrote, newest first, each with the class it's for."""
    result = []
    for review in controller.get_created_reviews(account.id):
        course = review.review_details.class_reviewed
        result.append({
            **review_json(review, account.id),
            "course": {
                "code": course.code,
                "name": course.name,
                "university": course.university.name if course.university else None,
            },
        })
    return result


@router.get("/me/favorites", tags=["favorites"])
def my_favorites(account=Depends(signed_in_account)):
    return [course_json(c) for c in controller.get_favorite_courses(account.id)]


@router.put("/me/favorites", tags=["favorites"])
def replace_favorites(body: FavoritesBody, account=Depends(signed_in_account)):
    return {"updated": controller.update_favorite_class(account.id, body.course_ids)}


@router.put("/me/favorites/{course_id}", tags=["favorites"])
def add_favorite(course_id: int, account=Depends(signed_in_account)):
    controller.add_course_to_favorite_list(account.id, course_id)
    return {"added": True}


@router.delete("/me/favorites/{course_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["favorites"])
def remove_favorite(course_id: int, account=Depends(signed_in_account)):
    controller.remove_course_from_favorite_list(account.id, course_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
