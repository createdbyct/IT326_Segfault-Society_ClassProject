import pytest
from uuid import uuid4

from src.database import engine
from sqlmodel import *
from src.models.account import Account
from src.models.university import University
from src.models.review import Review
from src.models.review_details import ReviewDetails
from src.models.professor import Professor
from src.models.course import Course
from src.models.link_tables import FavoriteCourse
from src.models.link_tables import ReviewLike
from src.models.link_tables import ReviewDislike
from src.operations.account_ops import AccountOps
from src.testing.test_use_cases_21_28 import reviewed_courses

account_ops = AccountOps()

def test_create_account():
	try:
		success = account_ops.createAccount("test_account", "Password1!", "test@test.com") #method to test
	except Exception:
		assert False

	if success != True:
		assert False

	#make sure it has been added to the database with a hashed password
	with Session(engine) as session:
		statement = select(Account).where(Account.username=="test_account")
		results = session.exec(statement)
		a = results.one()
		if a.email != "test@test.com":
			assert False #account was not saved correctly
		if a.password_hash == "Password1!":
			assert False #password was not hashed
		if not a.validatePassword("Password1!"):
			assert False #password hash does not match the password
		#cleanup
		session.delete(a)
		session.commit()

def test_create_account_for_existing_username():
	#setup
	#create needed rows in db
	a = Account("test_account", "Password1!", "test@test.com")
	with Session(engine) as session:
		session.add(a)
		session.commit()
		session.refresh(a)

	try:
		success = account_ops.createAccount("test_account", "Password1!", "other@test.com") #method to test
	except Exception:
		assert False

	if success != False:
		assert False

	#make sure a second account was not created
	with Session(engine) as session:
		statement = select(Account).where(Account.username=="test_account")
		results = session.exec(statement)
		if len(results.all()) != 1:
			assert False
		statement = select(Account).where(Account.email=="other@test.com")
		results = session.exec(statement)
		if results.first() is not None:
			assert False
	#cleanup
	with Session(engine) as session:
		session.delete(a)
		session.commit()

def test_create_account_for_existing_email():
	#setup
	#create needed rows in db
	a = Account("test_account", "Password1!", "test@test.com")
	with Session(engine) as session:
		session.add(a)
		session.commit()
		session.refresh(a)

	try:
		success = account_ops.createAccount("other_account", "Password1!", "test@test.com") #method to test
	except Exception:
		assert False

	if success != False:
		assert False

	#make sure a second account was not created
	with Session(engine) as session:
		statement = select(Account).where(Account.email=="test@test.com")
		results = session.exec(statement)
		if len(results.all()) != 1:
			assert False
		statement = select(Account).where(Account.username=="other_account")
		results = session.exec(statement)
		if results.first() is not None:
			assert False

	#cleanup
	with Session(engine) as session:
		session.delete(a)
		session.commit()

def test_delete_account():
	#setup
	#create needed rows in db
	a = Account("test_account", "Password1!", "test@test.com")
	with Session(engine) as session:
		session.add(a)
		session.commit()
		session.refresh(a)
	account_id = a.id

	try:
		success = account_ops.deleteAccount("test_account", "Password1!") #method to test
	except Exception:
		assert False

	if success != True:
		assert False

	#make sure the account has been deleted from the database
	with Session(engine) as session:
		statement = select(Account).where(Account.id==account_id)
		results = session.exec(statement)
		if results.first() is not None:
			assert False

def test_delete_account_for_wrong_password():
	#setup
	#create needed rows in db
	a = Account("test_account", "Password1!", "test@test.com")
	with Session(engine) as session:
		session.add(a)
		session.commit()
		session.refresh(a)
	account_id = a.id

	try:
		success = account_ops.deleteAccount("test_account", "WrongPassword1!") #method to test
	except Exception:
		assert False

	if success != False:
		assert False

	#make sure the account was not deleted
	with Session(engine) as session:
		statement = select(Account).where(Account.id==account_id)
		results = session.exec(statement)
		if results.first() is None:
			assert False

	#cleanup
	with Session(engine) as session:
		session.delete(a)
		session.commit()

def test_delete_account_for_invalid_username():
	try:
		success = account_ops.deleteAccount("test_account", "Password1!") #method to test
	except Exception:
		assert False

	if success != False:
		assert False

def test_get_account_by_id():
	#setup
	#create needed rows in db
	a = Account("test_account", "Password1!", "test@test.com")
	with Session(engine) as session:
		session.add(a)
		session.commit()
		session.refresh(a)
	account_id = a.id

	try:
		account = account_ops.getAccountByID(account_id) #method to test
	except Exception:
		assert False

	#make sure we can access attributes in the account
	if account is None:
		assert False
	if account.getID() != account_id:
		assert False
	if account.getUsername() != "test_account":
		assert False
	if account.getEmail() != "test@test.com":
		assert False

	#cleanup
	with Session(engine) as session:
		session.delete(a)
		session.commit()

def test_get_account_by_id_for_invalid_id():
	try:
		account = account_ops.getAccountByID(-1) #method to test
	except Exception:
		assert False

	if account is not None:
		assert False

def test_update_account():
	#setup
	#create needed rows in db
	a = Account("test_account", "Password1!", "test@test.com")
	with Session(engine) as session:
		session.add(a)
		session.commit()
		session.refresh(a)
	account_id = a.id

	try:
		success = account_ops.updateAccount("test_account", "Password1!", "NewPassword1!", "new@test.com") #method to test
	except Exception:
		assert False

	if success != True:
		assert False

	#make sure the password and email have been updated
	with Session(engine) as session:
		statement = select(Account).where(Account.id==account_id)
		results = session.exec(statement)
		res = results.one()
		if res.email != "new@test.com":
			assert False
		if not res.validatePassword("NewPassword1!"):
			assert False
		if res.validatePassword("Password1!"):
			assert False #old password should no longer work
		if res.username != "test_account":
			assert False #make sure old attributes that were not updated are still intact

	#cleanup
	with Session(engine) as session:
		session.delete(a)
		session.commit()

def test_update_account_for_wrong_password():
	#setup
	#create needed rows in db
	a = Account("test_account", "Password1!", "test@test.com")
	with Session(engine) as session:
		session.add(a)
		session.commit()
		session.refresh(a)
	account_id = a.id

	try:
		success = account_ops.updateAccount("test_account", "WrongPassword1!", "NewPassword1!", "new@test.com") #method to test
	except Exception:
		assert False

	if success != False:
		assert False

	#make sure the account was not updated
	with Session(engine) as session:
		statement = select(Account).where(Account.id==account_id)
		results = session.exec(statement)
		res = results.one()
		if res.email != "test@test.com":
			assert False
		if not res.validatePassword("Password1!"):
			assert False

	#cleanup
	with Session(engine) as session:
		session.delete(a)
		session.commit()

def test_update_account_for_existing_email():
	#setup
	#create needed rows in db
	a = Account("test_account", "Password1!", "test@test.com")
	other_account = Account("other_account", "Password1!", "other@test.com")
	with Session(engine) as session:
		session.add(a)
		session.add(other_account)
		session.commit()
		session.refresh(a)
	account_id = a.id

	try:
		success = account_ops.updateAccount("test_account", "Password1!", None, "other@test.com") #method to test
	except Exception:
		assert False

	if success != False:
		assert False

	#make sure the account was not updated
	with Session(engine) as session:
		statement = select(Account).where(Account.id==account_id)
		results = session.exec(statement)
		res = results.one()
		if res.email != "test@test.com":
			assert False

	#cleanup
	with Session(engine) as session:
		session.delete(a)
		session.delete(other_account)
		session.commit()

def test_update_account_for_invalid_username():
	try:
		success = account_ops.updateAccount("test_account", "Password1!", "NewPassword1!", "new@test.com") #method to test
	except Exception:
		assert False

	if success != False:
		assert False

def test_login():
	#setup
	#create needed rows in db
	a = Account("test_account", "Password1!", "test@test.com")
	with Session(engine) as session:
		session.add(a)
		session.commit()
		session.refresh(a)

	try:
		success = account_ops.login("test_account", "Password1!") #method to test
	except Exception:
		assert False

	if success != True:
		assert False

	#cleanup
	with Session(engine) as session:
		session.delete(a)
		session.commit()

def test_login_for_wrong_password():
	#setup
	#create needed rows in db
	a = Account("test_account", "Password1!", "test@test.com")
	with Session(engine) as session:
		session.add(a)
		session.commit()
		session.refresh(a)

	try:
		success = account_ops.login("test_account", "WrongPassword1!") #method to test
	except Exception:
		assert False

	if success != False:
		assert False

	#cleanup
	with Session(engine) as session:
		session.delete(a)
		session.commit()

def test_login_for_invalid_username():
	try:
		success = account_ops.login("test_account", "Password1!") #method to test
	except Exception:
		assert False

	if success != False:
		assert False

def test_add_favorite_course_to_account():
	#setup
	#create needed rows in db
	uni = University(name="test university")
	a = Account(username="test", email="test email", password_hash="test")
	c = Course(code="IT326", university=uni, rating=1.0)
	with Session(engine) as session:
		session.add(uni)
		session.add(a)
		session.add(c)
		session.commit()
		session.refresh(a)
		session.refresh(c)
	account_id = a.id
	course_id = c.id

	try:
		account_ops.addFavoriteCourseToAccount(a, c) #method to test
	except Exception:
		assert False

	#make sure the favorite has been added
	with Session(engine) as session:
		statement = select(Account).where(Account.id==account_id)
		results = session.exec(statement)
		res = results.one()
		fav_list = res.getFavoriteCourses()
		if len(fav_list) != 1:
			assert False
		if fav_list[0].id != course_id:
			assert False
		statement = select(Course).where(Course.id==course_id)
		results = session.exec(statement)
		res = results.one()
		fav_list = res.favorited_by
		if len(fav_list) != 1:
			assert False
		if fav_list[0].id != account_id:
			assert False

	#cleanup
	with Session(engine) as session:
		session.delete(uni)
		session.delete(a)
		session.delete(c)
		session.commit()
def create_test_account(ops):
    tag = uuid4().hex
    username = f"user-{tag}"
    email = f"{tag}@example.com"
    assert ops.createAccount(username, "TestPassword1!", email)
    return ops.getAccounts(username, email)[0]

def test_replace_favorite_courses_for_account():
    tag = uuid4().hex
    with Session(engine, expire_on_commit=False) as session:
        university = University(name=f"Test {tag}")
        account = Account(
            username=tag,
            email=f"{tag}@example.com",
            password_hash="test-only",
        )
        old_course = Course(code="IT326", university=university)
        new_course = Course(code="IT327", university=university)
        account.favorite_courses = [old_course]
        session.add_all([account, old_course, new_course])
        session.commit()
        account_id = account.id
        new_course_id = new_course.id

    ops = AccountOps()
    assert ops.replaceFavoriteCoursesForAccount(account, [new_course]) is True

    with Session(engine) as session:
        saved = session.get(Account, account_id)
        assert {course.id for course in saved.favorite_courses} == {new_course_id}

def test_get_accounts_requires_matching_username_and_email():
    ops = AccountOps()
    account = create_test_account(ops)

    matches = ops.getAccounts(account.username, account.email)
    assert [match.id for match in matches] == [account.id]
    assert ops.getAccounts(account.username, "missing@example.com") == []


def test_update_account_saves_password_and_email():
    ops = AccountOps()
    account = create_test_account(ops)
    new_email = f"{uuid4().hex}@example.com"

    ops.updateAccount(account.username, "TestPassword1!", "NewPassword1!", new_email)

    with Session(engine) as session:
        saved = session.get(Account, account.id)
        assert saved is not None
        assert saved.email == new_email
        assert saved.validatePassword("NewPassword1!")

def test_get_account_by_id_and_delete_account():
    ops = AccountOps()
    account = create_test_account(ops)
    account_id = account.id

    saved = ops.getAccountByID(account_id)
    assert saved is not None
    assert saved.email == account.email
    assert ops.getAccountByID(-1) is None

    assert ops.deleteAccount(saved.username, "TestPassword1!")
    assert ops.getAccountByID(account_id) is None


def test_add_get_and_remove_favorite_course():
    ops = AccountOps()
    account = create_test_account(ops)

    with Session(engine, expire_on_commit=False) as session:
        university = University(name=f"Test University {uuid4().hex}")
        course = Course(code="IT326", university=university)
        session.add(course)
        session.commit()
        course_id = course.id

    ops.addFavoriteCourseToAccount(account, course)
    assert {item.id for item in ops.getFavoriteCoursesForAccount(account)} == {
        course_id
    }

    with Session(engine) as session:
        saved_course = session.get(Course, course_id)
        assert saved_course is not None

    ops.removeFavoriteCourseFromAccount(account, saved_course)
    assert ops.getFavoriteCoursesForAccount(account) == []

@pytest.mark.parametrize(
    ("add_method", "remove_method", "relationship"),
    [
        ("likeReviewForAccount", "removeLikedReviewForAccount", "liked_reviews"),
        (
            "dislikeReviewForAccount",
            "removeDislikedReviewForAccount",
            "disliked_reviews",
        ),
    ],
)
def test_add_and_remove_review_reaction(
    reviewed_courses, add_method, remove_method, relationship
):
    account_id, review_id, *_ = reviewed_courses
    ops = AccountOps()

    with Session(engine) as session:
        account = session.get(Account, account_id)
        review = session.get(Review, review_id)
        assert account is not None
        assert review is not None

    getattr(ops, add_method)(account, review)

    with Session(engine) as session:
        saved = session.get(Account, account_id)
        assert saved is not None
        assert {item.id for item in getattr(saved, relationship)} == {review_id}

    getattr(ops, remove_method)(account, review)

    with Session(engine) as session:
        saved = session.get(Account, account_id)
        assert saved is not None
        assert list(getattr(saved, relationship)) == []
