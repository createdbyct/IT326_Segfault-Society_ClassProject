"""Tests for the API routes in src/routes.py.

They send real HTTP requests through FastAPI's test client, so each test checks the
whole path: route -> Controller -> Service -> Ops -> database.
"""
from uuid import uuid4

from fastapi.testclient import TestClient

from src.main import app
from src.models.professor import Professor
from src.models.university import University
from src.operations.professor_ops import ProfessorOps
from src.operations.university_ops import UniversityOps

client = TestClient(app)
PASSWORD = "Password1!"


def sign_up_and_in(name=None):
    """Creates an account, signs in, and returns (username, auth headers)."""
    username = name or f"user{uuid4().hex[:10]}"
    r = client.post("/auth/signup", json={"username": username, "email": f"{username}@test.edu", "password": PASSWORD})
    assert r.status_code == 201, r.text
    r = client.post("/auth/signin", json={"username": username, "password": PASSWORD})
    assert r.status_code == 200, r.text
    return username, {"Authorization": f"Bearer {r.json()['token']}"}


def make_university():
    university = University(name=f"API Test University {uuid4().hex[:8]}")
    UniversityOps().createUniversity(university)
    return university


def make_professor(university):
    professor = Professor("API Test Professor", university_id=university.id)
    ProfessorOps().createProfessor(professor)
    return professor


def make_class(headers, university, code="IT326", name="Software Engineering"):
    r = client.post("/classes", json={"code": code, "name": name, "university": university.name}, headers=headers)
    assert r.status_code == 201, r.text
    return r.json()["id"]


def write_review(headers, course_id, professor, rating=4.0, comment="Great class"):
    body = {
        "grade_received": "A", "semester_taken": "Fall", "year_taken": "2026",
        "textbook_required": False, "attendance_required": True,
        "professor_id": professor.id, "rating": rating, "comment": comment,
    }
    r = client.post(f"/classes/{course_id}/reviews", json=body, headers=headers)
    assert r.status_code == 201, r.text
    return r.json()["id"]


# ---------- accounts ----------

def test_sign_up_rules():
    username, _ = sign_up_and_in()
    duplicate = client.post("/auth/signup", json={"username": username, "email": "other@test.edu", "password": PASSWORD})
    assert duplicate.status_code == 400
    weak = client.post("/auth/signup", json={"username": "weakpass", "email": "weak@test.edu", "password": "password"})
    assert weak.status_code == 400


def test_sign_in_and_me():
    username, headers = sign_up_and_in()
    assert client.post("/auth/signin", json={"username": username, "password": "Wrong1!pass"}).status_code == 401
    me = client.get("/me", headers=headers)
    assert me.status_code == 200 and me.json()["username"] == username
    assert "password_hash" not in me.json()
    assert client.get("/me").status_code == 401
    assert client.get("/me", headers={"Authorization": "Bearer forged.token"}).status_code == 401


def test_sign_out_really_logs_out():
    _, headers = sign_up_and_in()
    assert client.post("/auth/signout", headers=headers).status_code == 204
    # The token is still validly signed, but the Controller no longer has the user logged in
    assert client.get("/me", headers=headers).status_code == 401


def test_update_account_password():
    username, headers = sign_up_and_in()
    bad = client.patch("/me", json={"old_password": "Wrong1!pass", "new_password": "NewPass1!"}, headers=headers)
    assert bad.status_code == 400
    ok = client.patch("/me", json={"old_password": PASSWORD, "new_password": "NewPass1!"}, headers=headers)
    assert ok.status_code == 200
    assert client.post("/auth/signin", json={"username": username, "password": "NewPass1!"}).status_code == 200


def test_delete_account():
    username, headers = sign_up_and_in()
    wrong = client.request("DELETE", "/me", json={"password": "Wrong1!pass"}, headers=headers)
    assert wrong.status_code == 400
    right = client.request("DELETE", "/me", json={"password": PASSWORD}, headers=headers)
    assert right.status_code == 204
    assert client.post("/auth/signin", json={"username": username, "password": PASSWORD}).status_code == 401


# ---------- classes ----------

def test_class_create_search_get_update_delete():
    _, headers = sign_up_and_in()
    university = make_university()
    assert client.post("/classes", json={"code": "IT327", "name": "Some Class", "university": university.name}).status_code == 401

    course_id = make_class(headers, university, "IT326")
    found = client.get("/classes", params={"code": "IT326", "university": university.name}).json()
    assert [c["id"] for c in found] == [course_id]
    assert client.get(f"/classes/{course_id}").json()["code"] == "IT326"
    assert client.get("/classes/999999").status_code == 404

    r = client.put(f"/classes/{course_id}", json={"code": "IT328", "name": "Renamed Class", "university": university.name}, headers=headers)
    assert r.status_code == 200
    assert client.get(f"/classes/{course_id}").json()["code"] == "IT328"

    assert client.delete(f"/classes/{course_id}", headers=headers).status_code == 204
    assert client.get(f"/classes/{course_id}").status_code == 404


def test_rankings_return_lists():
    assert isinstance(client.get("/rankings/top").json(), list)
    assert isinstance(client.get("/rankings/bottom").json(), list)


# ---------- reviews ----------

def test_review_create_filter_update_delete():
    _, author = sign_up_and_in()
    _, other = sign_up_and_in()
    university = make_university()
    professor = make_professor(university)
    course_id = make_class(author, university, "IT330")

    review_id = write_review(author, course_id, professor, rating=4.0)
    listed = client.get(f"/classes/{course_id}/reviews").json()
    assert [r["id"] for r in listed] == [review_id]
    assert listed[0]["comment"] == "Great class"
    assert client.get(f"/classes/{course_id}/reviews", params={"rating": 4.5}).json() == []
    assert [r["id"] for r in client.get(f"/classes/{course_id}/reviews/by-likes").json()] == [review_id]

    # Only the author can edit or delete
    assert client.patch(f"/reviews/{review_id}", json={"rating": 1, "comment": "x"}, headers=other).status_code == 403
    assert client.delete(f"/reviews/{review_id}", headers=other).status_code == 403
    assert client.patch(f"/reviews/{review_id}", json={"rating": 2.5, "comment": "Changed"}, headers=author).status_code == 200
    assert client.get(f"/classes/{course_id}/reviews").json()[0]["comment"] == "Changed"
    assert client.delete(f"/reviews/{review_id}", headers=author).status_code == 204
    assert client.get(f"/classes/{course_id}/reviews").json() == []


def test_like_and_dislike():
    _, author = sign_up_and_in()
    _, reader = sign_up_and_in()
    university = make_university()
    course_id = make_class(author, university, "IT331")
    review_id = write_review(author, course_id, make_professor(university))
    assert client.post(f"/reviews/{review_id}/like", headers=reader).json() == {"liked": True}
    assert client.post(f"/reviews/{review_id}/dislike", headers=reader).json() == {"disliked": True}
    assert client.post(f"/reviews/{review_id}/like").status_code == 401


# ---------- favorites ----------

def test_favorites():
    _, headers = sign_up_and_in()
    university = make_university()
    first = make_class(headers, university, "IT340")
    second = make_class(headers, university, "IT341")

    assert client.put(f"/me/favorites/{first}", headers=headers).status_code == 200
    assert [c["id"] for c in client.get("/me/favorites", headers=headers).json()] == [first]

    assert client.put("/me/favorites", json={"course_ids": [second]}, headers=headers).status_code == 200
    assert [c["id"] for c in client.get("/me/favorites", headers=headers).json()] == [second]

    assert client.delete(f"/me/favorites/{second}", headers=headers).status_code == 204
    assert client.get("/me/favorites", headers=headers).json() == []
    assert client.get("/me/favorites").status_code == 401


# ---------- professors ----------

def test_search_professors():
    university = make_university()
    professor = make_professor(university)

    r = client.get("/professors", params={"name": "API Test Professor", "university": university.name})
    assert r.status_code == 200, r.text
    assert r.json() == [{"id": professor.id, "name": "API Test Professor", "university_id": university.id}]

    # Unknown university or empty name gives an empty list, not an error
    assert client.get("/professors", params={"name": "API Test Professor", "university": "No Such University"}).json() == []
    assert client.get("/professors").json() == []


def test_class_rating_follows_reviews():
    """Creating, editing and deleting reviews keeps the class rating up to date."""
    _, alice = sign_up_and_in()
    _, bob = sign_up_and_in()
    university = make_university()
    professor = make_professor(university)
    course_id = make_class(alice, university, code="RATE101")
    rating = lambda: client.get(f"/classes/{course_id}").json()["rating"]

    first = write_review(alice, course_id, professor, rating=4.0)
    assert rating() == 4.0
    second = write_review(bob, course_id, professor, rating=2.0)
    assert rating() == 3.0

    assert client.patch(f"/reviews/{second}", json={"rating": 5.0, "comment": "Changed my mind"}, headers=bob).status_code == 200
    assert rating() == 4.5

    assert client.delete(f"/reviews/{first}", headers=alice).status_code == 204
    assert rating() == 5.0
    assert client.delete(f"/reviews/{second}", headers=bob).status_code == 204
    assert rating() == 0.0


def test_like_dislike_counts_and_undo():
    _, author = sign_up_and_in()
    _, voter = sign_up_and_in()
    university = make_university()
    professor = make_professor(university)
    course_id = make_class(author, university, code="VOTE101")
    review_id = write_review(author, course_id, professor)

    def review(headers=None):
        return client.get(f"/classes/{course_id}/reviews", headers=headers or {}).json()[0]

    assert (review()["likes"], review()["dislikes"]) == (0, 0)
    assert client.post(f"/reviews/{review_id}/like", headers=voter).status_code == 200
    assert client.post(f"/reviews/{review_id}/like", headers=author).status_code == 200
    mine = review(voter)
    assert (mine["likes"], mine["dislikes"], mine["liked_by_me"], mine["disliked_by_me"]) == (2, 0, True, False)
    assert review()["liked_by_me"] is False   # visitors haven't voted

    # Disliking switches the vote; the by-likes list has the same counts
    assert client.post(f"/reviews/{review_id}/dislike", headers=voter).status_code == 200
    mine = review(voter)
    assert (mine["likes"], mine["dislikes"], mine["liked_by_me"], mine["disliked_by_me"]) == (1, 1, False, True)
    by_likes = client.get(f"/classes/{course_id}/reviews/by-likes", headers=voter).json()[0]
    assert (by_likes["likes"], by_likes["dislikes"], by_likes["disliked_by_me"]) == (1, 1, True)

    # Undo: removing a vote that isn't there is fine, removing the real one clears it
    assert client.delete(f"/reviews/{review_id}/like", headers=voter).status_code == 204
    assert client.delete(f"/reviews/{review_id}/dislike", headers=voter).status_code == 204
    assert client.delete(f"/reviews/{review_id}/like", headers=author).status_code == 204
    assert (review()["likes"], review()["dislikes"]) == (0, 0)
    assert client.delete(f"/reviews/{review_id}/like").status_code == 401
    assert client.delete(f"/reviews/999999/like", headers=voter).status_code == 400


def test_create_university_and_professor():
    _, headers = sign_up_and_in()
    name = f"New Test University {uuid4().hex[:8]}"

    r = client.post("/universities", json={"name": name}, headers=headers)
    assert r.status_code == 201, r.text
    assert client.post("/universities", json={"name": name}, headers=headers).status_code == 400    # already exists
    assert client.post("/universities", json={"name": "  "}, headers=headers).status_code == 400
    assert client.post("/universities", json={"name": "Another U"}).status_code == 401             # must sign in

    r = client.post("/professors", json={"name": "Pat Example", "university": name}, headers=headers)
    assert r.status_code == 201, r.text
    professor_id = r.json()["id"]
    assert client.get("/professors", params={"name": "Pat Example", "university": name}).json()[0]["id"] == professor_id
    assert client.post("/professors", json={"name": "Pat Example", "university": name}, headers=headers).status_code == 400  # duplicate
    assert client.post("/professors", json={"name": "Pat Example", "university": "No Such U"}, headers=headers).status_code == 400
    assert client.post("/professors", json={"name": "Pat Example", "university": name}).status_code == 401

    # The new university and professor can be used for a class and a review right away
    course_id = make_class(headers, University(name=name), code="NEW101")
    review_body = {"grade_received": "A", "semester_taken": "Fall", "year_taken": "2026", "textbook_required": False,
                   "attendance_required": True, "professor_id": professor_id, "rating": 4.0, "comment": "Good"}
    assert client.post(f"/classes/{course_id}/reviews", json=review_body, headers=headers).status_code == 201


def test_classes_include_university_name_and_review_count():
    _, headers = sign_up_and_in()
    university = make_university()
    professor = make_professor(university)
    course_id = make_class(headers, university, code="UNI101")
    expected = {"university": university.name, "university_id": university.id}

    def check(c, reviews):
        assert c["id"] == course_id and c["review_count"] == reviews
        assert {k: c[k] for k in expected} == expected

    check(client.get(f"/classes/{course_id}").json(), 0)
    write_review(headers, course_id, professor, rating=3.0)
    check(client.get(f"/classes/{course_id}").json(), 1)
    check(client.get("/classes", params={"code": "UNI101", "university": university.name}).json()[0], 1)
    check(next(c for c in client.get("/rankings/top").json() + client.get("/rankings/bottom").json() if c["id"] == course_id), 1)
    assert client.put(f"/me/favorites/{course_id}", headers=headers).status_code == 200
    check(client.get("/me/favorites", headers=headers).json()[0], 1)


def test_class_name_required_shown_and_searchable():
    _, headers = sign_up_and_in()
    university = make_university()
    course_id = make_class(headers, university, code="NAM101", name="Intro to Underwater Basketry")
    assert client.get(f"/classes/{course_id}").json()["name"] == "Intro to Underwater Basketry"

    # Search matches the name as well as the code (any part, any case)
    found = client.get("/classes", params={"code": "underwater bask", "university": university.name}).json()
    assert [c["id"] for c in found] == [course_id] and found[0]["name"] == "Intro to Underwater Basketry"

    # The name is required, on create and on edit
    for bad in ["", "  ", "ab"]:
        r = client.post("/classes", json={"code": "NAM102", "name": bad, "university": university.name}, headers=headers)
        assert r.status_code == 400, bad
    assert client.post("/classes", json={"code": "NAM102", "university": university.name}, headers=headers).status_code == 422
    r = client.put(f"/classes/{course_id}", json={"code": "NAM101", "name": " ", "university": university.name}, headers=headers)
    assert r.status_code == 400

    # Editing changes the name
    r = client.put(f"/classes/{course_id}", json={"code": "NAM101", "name": "Advanced Underwater Basketry", "university": university.name}, headers=headers)
    assert r.status_code == 200, r.text
    assert client.get(f"/classes/{course_id}").json()["name"] == "Advanced Underwater Basketry"


def test_delete_class_with_reviews_likes_and_favorites():
    """Use case 27 with everything attached: the class, its reviews and their likes all go."""
    _, author = sign_up_and_in()
    _, fan = sign_up_and_in()
    university = make_university()
    professor = make_professor(university)
    course_id = make_class(author, university, code="DEL101", name="Class To Delete")
    review_id = write_review(author, course_id, professor)
    assert client.post(f"/reviews/{review_id}/like", headers=fan).status_code == 200
    assert client.put(f"/me/favorites/{course_id}", headers=fan).status_code == 200

    assert client.delete(f"/classes/{course_id}", headers=author).status_code == 204
    assert client.get(f"/classes/{course_id}").status_code == 404
    assert client.get("/me/favorites", headers=fan).json() == []
    assert client.post(f"/reviews/{review_id}/like", headers=fan).status_code == 400   # the review is gone


def test_university_and_professor_names_ignore_case():
    _, headers = sign_up_and_in()
    university = make_university()
    professor = make_professor(university)              # "API Test Professor"
    course_id = make_class(headers, university, code="CASE101", name="Case Test")

    shouted, quiet = university.name.upper(), university.name.lower()
    assert [c["id"] for c in client.get("/classes", params={"code": "case101", "university": quiet}).json()] == [course_id]
    assert client.get("/professors", params={"name": "api test PROFESSOR", "university": shouted}).json()[0]["id"] == professor.id

    # Adding a class works with any case; adding the same university / professor again in another case is a duplicate
    r = client.post("/classes", json={"code": "CASE102", "name": "Case Test Two", "university": quiet}, headers=headers)
    assert r.status_code == 201, r.text
    assert client.post("/universities", json={"name": shouted}, headers=headers).status_code == 400
    assert client.post("/professors", json={"name": "API TEST PROFESSOR", "university": quiet}, headers=headers).status_code == 400


def test_my_reviews():
    _, alice = sign_up_and_in()
    _, bob = sign_up_and_in()
    university = make_university()
    professor = make_professor(university)
    first_class = make_class(alice, university, code="MINE101", name="First Class")
    second_class = make_class(alice, university, code="MINE102", name="Second Class")

    assert client.get("/me/reviews", headers=alice).json() == []
    first = write_review(alice, first_class, professor, rating=4.0, comment="Alice on the first class")
    second = write_review(alice, second_class, professor, rating=2.0, comment="Alice on the second class")
    write_review(bob, first_class, professor, rating=5.0, comment="Bob's review")   # not Alice's

    mine = client.get("/me/reviews", headers=alice).json()
    assert [r["id"] for r in mine] == [second, first]                                 # newest first, only hers
    assert mine[0]["course"] == {"code": "MINE102", "name": "Second Class", "university": university.name}
    assert mine[1]["comment"] == "Alice on the first class" and mine[1]["account_id"] == mine[0]["account_id"]

    # Edits and deletes show up
    assert client.patch(f"/reviews/{first}", json={"rating": 3.0, "comment": "Changed"}, headers=alice).status_code == 200
    assert client.get("/me/reviews", headers=alice).json()[1]["comment"] == "Changed"
    assert client.delete(f"/reviews/{second}", headers=alice).status_code == 204
    assert [r["id"] for r in client.get("/me/reviews", headers=alice).json()] == [first]
    assert client.get("/me/reviews").status_code == 401


def test_only_who_added_a_class_can_edit_or_delete_it():
    _, adder = sign_up_and_in()
    other_name, other = sign_up_and_in()
    university = make_university()
    course_id = make_class(adder, university, code="OWN101", name="Owned Class")
    adder_id = client.get("/me", headers=adder).json()["id"]
    assert client.get(f"/classes/{course_id}").json()["created_by_account_id"] == adder_id

    body = {"code": "OWN102", "name": "Taken Over", "university": university.name}
    assert client.put(f"/classes/{course_id}", json=body, headers=other).status_code == 403
    assert client.delete(f"/classes/{course_id}", headers=other).status_code == 403
    assert client.get(f"/classes/{course_id}").json()["code"] == "OWN101"            # unchanged

    assert client.put(f"/classes/{course_id}", json=body, headers=adder).status_code == 200
    assert client.get(f"/classes/{course_id}").json()["code"] == "OWN102"

    # If the account that added a class is deleted, the class stays but belongs to no one
    other_class = make_class(other, university, code="OWN201", name="Orphan Class")
    assert client.request("DELETE", "/me", json={"password": PASSWORD}, headers=other).status_code == 204
    orphan = client.get(f"/classes/{other_class}").json()
    assert orphan["created_by_account_id"] is None and orphan["code"] == "OWN201"

    assert client.delete(f"/classes/{course_id}", headers=adder).status_code == 204


def test_deleting_an_account_updates_ratings_of_classes_it_reviewed():
    _, stays = sign_up_and_in()
    _, leaves = sign_up_and_in()
    university = make_university()
    professor = make_professor(university)
    shared = make_class(stays, university, code="ACC101", name="Shared Class")
    only_leaver = make_class(stays, university, code="ACC102", name="Only Reviewed By The Leaver")
    write_review(stays, shared, professor, rating=5.0)
    write_review(leaves, shared, professor, rating=1.0)
    write_review(leaves, only_leaver, professor, rating=2.0)
    assert client.get(f"/classes/{shared}").json()["rating"] == 3.0

    assert client.request("DELETE", "/me", json={"password": PASSWORD}, headers=leaves).status_code == 204
    after = client.get(f"/classes/{shared}").json()
    assert (after["rating"], after["review_count"]) == (5.0, 1)
    after = client.get(f"/classes/{only_leaver}").json()
    assert (after["rating"], after["review_count"]) == (0.0, 0)
