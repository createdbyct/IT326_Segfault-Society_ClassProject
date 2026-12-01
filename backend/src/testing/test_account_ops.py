import pytest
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

def test_delete_account_with_reviews_and_favorites():
	#setup
	#create needed rows in db
	uni = University(name="test university")
	a = Account("test_account", "Password1!", "test@test.com")
	other_account = Account(username="test", email="test email", password_hash="test")
	c = Course(code="IT326", university=uni, rating=1.0)
	p = Professor(name="test", university=uni)
	test_review_details = ReviewDetails(class_reviewed=c, created_by_account=a, grade_received="A", semester_taken="Fall", year_taken="2026", textbook_required=True, attendance_required=True, professor=p)
	test_review = Review(review_details=test_review_details, rating=1.0, comment="review created by the deleted account")
	other_review_details = ReviewDetails(class_reviewed=c, created_by_account=other_account, grade_received="B", semester_taken="Spring", year_taken="2025", textbook_required=False, attendance_required=False, professor=p)
	other_review = Review(review_details=other_review_details, rating=5.0, comment="review created by another account")
	a.favorite_courses.append(c)
	a.liked_reviews.append(other_review)
	other_account.liked_reviews.append(test_review)
	with Session(engine) as session:
		session.add(uni)
		session.add(a)
		session.add(other_account)
		session.add(c)
		session.add(p)
		session.add(test_review_details)
		session.add(test_review)
		session.add(other_review_details)
		session.add(other_review)
		session.commit()
		session.refresh(a)
		session.refresh(c)
		session.refresh(test_review)
		session.refresh(test_review_details)
		session.refresh(other_review)
	account_id = a.id
	course_id = c.id
	review_id = test_review.id
	review_details_id = test_review_details.id
	other_review_id = other_review.id

	try:
		success = account_ops.deleteAccount("test_account", "Password1!") #method to test
	except Exception:
		assert False

	if success != True:
		assert False

	#make sure the account and the review it created were deleted (cascading delete)
	with Session(engine) as session:
		statement = select(Account).where(Account.id==account_id)
		results = session.exec(statement)
		if results.first() is not None:
			assert False
		statement = select(Review).where(Review.id==review_id)
		results = session.exec(statement)
		if results.first() is not None:
			assert False
		statement = select(ReviewDetails).where(ReviewDetails.id==review_details_id)
		results = session.exec(statement)
		if results.first() is not None:
			assert False
		#make sure the favorites and likes were removed from the link tables
		statement = select(FavoriteCourse).where(FavoriteCourse.account_id==account_id)
		results = session.exec(statement)
		if results.first() is not None:
			assert False
		statement = select(ReviewLike).where(ReviewLike.account_id==account_id)
		results = session.exec(statement)
		if results.first() is not None:
			assert False
		statement = select(ReviewLike).where(ReviewLike.review_id==review_id)
		results = session.exec(statement)
		if results.first() is not None:
			assert False
		#make sure everything that doesn't belong to the account is still there
		statement = select(Course).where(Course.id==course_id)
		results = session.exec(statement)
		if results.first() is None:
			assert False
		statement = select(Review).where(Review.id==other_review_id)
		results = session.exec(statement)
		if results.first() is None:
			assert False

	#cleanup
	with Session(engine) as session:
		session.delete(uni)
		session.delete(other_account)
		session.delete(c)
		session.delete(p)
		session.delete(other_review_details)
		session.delete(other_review)
		session.commit()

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

def test_get_accounts():
	#setup
	#create needed rows in db
	a1 = Account("test_account1", "Password1!", "test1@test.com")
	a2 = Account("test_account2", "Password1!", "test2@test.com")
	with Session(engine) as session:
		session.add(a1)
		session.add(a2)
		session.commit()
		session.refresh(a1)
		session.refresh(a2)
	account1_id = a1.id
	account2_id = a2.id

	try:
		all_accounts = account_ops.getAccounts() #method to test
		username_accounts = account_ops.getAccounts(username="test_account1") #method to test
		email_accounts = account_ops.getAccounts(email="test2@test.com") #method to test
		both_accounts = account_ops.getAccounts("test_account1", "test2@test.com") #method to test
	except Exception:
		assert False

	#check that the filters returned the correct accounts
	if len(all_accounts) != 2:
		assert False
	if len(username_accounts) != 1:
		assert False
	if username_accounts[0].id != account1_id:
		assert False
	if len(email_accounts) != 1:
		assert False
	if email_accounts[0].id != account2_id:
		assert False
	if len(both_accounts) != 0:
		assert False #no account has both that username and that email

	#cleanup
	with Session(engine) as session:
		session.delete(a1)
		session.delete(a2)
		session.commit()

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

def test_update_account_for_email_only():
	#setup
	#create needed rows in db
	a = Account("test_account", "Password1!", "test@test.com")
	with Session(engine) as session:
		session.add(a)
		session.commit()
		session.refresh(a)
	account_id = a.id

	try:
		success = account_ops.updateAccount("test_account", "Password1!", None, "new@test.com") #method to test
	except Exception:
		assert False

	if success != True:
		assert False

	#make sure only the email has been updated
	with Session(engine) as session:
		statement = select(Account).where(Account.id==account_id)
		results = session.exec(statement)
		res = results.one()
		if res.email != "new@test.com":
			assert False
		if not res.validatePassword("Password1!"):
			assert False #password should not have changed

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

def test_remove_favorite_course_from_account():
	#setup
	#create needed rows in db
	uni = University(name="test university")
	a = Account(username="test", email="test email", password_hash="test")
	c = Course(code="IT326", university=uni, rating=1.0)
	a.favorite_courses.append(c)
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
		account_ops.removeFavoriteCourseFromAccount(a, c) #method to test
	except Exception:
		assert False

	#make sure the favorite has been removed
	with Session(engine) as session:
		statement = select(Account).where(Account.id==account_id)
		results = session.exec(statement)
		res = results.one()
		if len(res.getFavoriteCourses()) != 0:
			assert False
		statement = select(FavoriteCourse).where(FavoriteCourse.account_id==account_id, FavoriteCourse.course_id==course_id)
		results = session.exec(statement)
		if results.first() is not None:
			assert False

	#cleanup
	with Session(engine) as session:
		session.delete(uni)
		session.delete(a)
		session.delete(c)
		session.commit()

def test_get_favorite_courses_for_account():
	#setup
	#create needed rows in db
	uni = University(name="test university")
	a = Account(username="test", email="test email", password_hash="test")
	c1 = Course(code="IT326", university=uni, rating=1.0)
	c2 = Course(code="IT426", university=uni, rating=5.0)
	c3 = Course(code="IT168", university=uni, rating=3.0)
	a.favorite_courses.append(c1)
	a.favorite_courses.append(c2)
	with Session(engine) as session:
		session.add(uni)
		session.add(a)
		session.add(c1)
		session.add(c2)
		session.add(c3)
		session.commit()
		session.refresh(a)
		session.refresh(c1)
		session.refresh(c2)
	course1_id = c1.id
	course2_id = c2.id

	try:
		fav_list = account_ops.getFavoriteCoursesForAccount(a) #method to test
	except Exception:
		assert False

	#make sure we got only the favorited courses
	if len(fav_list) != 2:
		assert False
	fav_ids = [course.id for course in fav_list]
	if course1_id not in fav_ids or course2_id not in fav_ids:
		assert False
	if fav_list[0].get_code() not in ["IT326", "IT426"]:
		assert False #make sure we can access attributes in the courses

	#cleanup
	with Session(engine) as session:
		session.delete(uni)
		session.delete(a)
		session.delete(c1)
		session.delete(c2)
		session.delete(c3)
		session.commit()

def test_like_review_for_account():
	#setup
	#create needed rows in db
	uni = University(name="test university")
	a = Account(username="test", email="test email", password_hash="test")
	test_account = Account(username="test_like_account", email="test_like email", password_hash="test")
	c = Course(code="IT326", university=uni, rating=1.0)
	p = Professor(name="test", university=uni)
	test_review_details = ReviewDetails(class_reviewed=c, created_by_account=a, grade_received="A", semester_taken="Fall", year_taken="2026", textbook_required=True, attendance_required=True, professor=p)
	test_review = Review(review_details=test_review_details, rating=1.0, comment="testing likeReviewForAccount method")
	with Session(engine) as session:
		session.add(uni)
		session.add(a)
		session.add(c)
		session.add(p)
		session.add(test_review_details)
		session.add(test_review)
		session.add(test_account)
		session.commit()
		session.refresh(test_review)
		session.refresh(test_review_details)
		session.refresh(test_account)
	review_id = test_review.id
	account_id = test_account.id

	try:
		account_ops.likeReviewForAccount(test_account, test_review) #method to test
	except Exception:
		assert False

	#make sure the like has been added
	with Session(engine) as session:
		statement = select(Account).where(Account.id==account_id)
		results = session.exec(statement)
		res = results.one()
		like_list = res.liked_reviews
		if len(like_list) != 1:
			assert False
		if like_list[0].comment != "testing likeReviewForAccount method":
			assert False
		statement = select(Review).where(Review.id==review_id)
		results = session.exec(statement)
		res = results.one()
		like_list = res.get_liked_by()
		if len(like_list) != 1:
			assert False
		if like_list[0].username != "test_like_account":
			assert False

	#cleanup
	with Session(engine) as session:
		session.delete(uni)
		session.delete(a)
		session.delete(c)
		session.delete(p)
		session.delete(test_review_details)
		session.delete(test_review)
		session.delete(test_account)
		session.commit()

def test_like_review_for_account_for_disliked_review():
	#setup
	#create needed rows in db
	uni = University(name="test university")
	a = Account(username="test", email="test email", password_hash="test")
	test_account = Account(username="test_like_account", email="test_like email", password_hash="test")
	c = Course(code="IT326", university=uni, rating=1.0)
	p = Professor(name="test", university=uni)
	test_review_details = ReviewDetails(class_reviewed=c, created_by_account=a, grade_received="A", semester_taken="Fall", year_taken="2026", textbook_required=True, attendance_required=True, professor=p)
	test_review = Review(review_details=test_review_details, rating=1.0, comment="testing likeReviewForAccount method")
	test_account.disliked_reviews.append(test_review)
	with Session(engine) as session:
		session.add(uni)
		session.add(a)
		session.add(c)
		session.add(p)
		session.add(test_review_details)
		session.add(test_review)
		session.add(test_account)
		session.commit()
		session.refresh(test_review)
		session.refresh(test_review_details)
		session.refresh(test_account)
	review_id = test_review.id
	account_id = test_account.id

	try:
		account_ops.likeReviewForAccount(test_account, test_review) #method to test
	except Exception:
		assert False

	#make sure the like has been added and the dislike removed
	with Session(engine) as session:
		statement = select(Account).where(Account.id==account_id)
		results = session.exec(statement)
		res = results.one()
		if len(res.liked_reviews) != 1:
			assert False
		if len(res.disliked_reviews) != 0:
			assert False
		statement = select(ReviewDislike).where(ReviewDislike.review_id==review_id, ReviewDislike.account_id==account_id)
		results = session.exec(statement)
		if results.first() is not None:
			assert False

	#cleanup
	with Session(engine) as session:
		session.delete(uni)
		session.delete(a)
		session.delete(c)
		session.delete(p)
		session.delete(test_review_details)
		session.delete(test_review)
		session.delete(test_account)
		session.commit()

def test_remove_liked_review_for_account():
	#setup
	#create needed rows in db
	uni = University(name="test university")
	a = Account(username="test", email="test email", password_hash="test")
	test_account = Account(username="test_like_account", email="test_like email", password_hash="test")
	c = Course(code="IT326", university=uni, rating=1.0)
	p = Professor(name="test", university=uni)
	test_review_details = ReviewDetails(class_reviewed=c, created_by_account=a, grade_received="A", semester_taken="Fall", year_taken="2026", textbook_required=True, attendance_required=True, professor=p)
	test_review = Review(review_details=test_review_details, rating=1.0, comment="testing removeLikedReviewForAccount method")
	test_account.liked_reviews.append(test_review)
	with Session(engine) as session:
		session.add(uni)
		session.add(a)
		session.add(c)
		session.add(p)
		session.add(test_review_details)
		session.add(test_review)
		session.add(test_account)
		session.commit()
		session.refresh(test_review)
		session.refresh(test_review_details)
		session.refresh(test_account)
	review_id = test_review.id
	account_id = test_account.id

	try:
		account_ops.removeLikedReviewForAccount(test_account, test_review) #method to test
	except Exception:
		assert False

	#make sure the like has been removed
	with Session(engine) as session:
		statement = select(Account).where(Account.id==account_id)
		results = session.exec(statement)
		res = results.one()
		if len(res.liked_reviews) != 0:
			assert False
		statement = select(ReviewLike).where(ReviewLike.review_id==review_id, ReviewLike.account_id==account_id)
		results = session.exec(statement)
		if results.first() is not None:
			assert False

	#cleanup
	with Session(engine) as session:
		session.delete(uni)
		session.delete(a)
		session.delete(c)
		session.delete(p)
		session.delete(test_review_details)
		session.delete(test_review)
		session.delete(test_account)
		session.commit()

def test_dislike_review_for_account():
	#setup
	#create needed rows in db
	uni = University(name="test university")
	a = Account(username="test", email="test email", password_hash="test")
	test_account = Account(username="test_dislike_account", email="test_dislike email", password_hash="test")
	c = Course(code="IT326", university=uni, rating=1.0)
	p = Professor(name="test", university=uni)
	test_review_details = ReviewDetails(class_reviewed=c, created_by_account=a, grade_received="A", semester_taken="Fall", year_taken="2026", textbook_required=True, attendance_required=True, professor=p)
	test_review = Review(review_details=test_review_details, rating=1.0, comment="testing dislikeReviewForAccount method")
	with Session(engine) as session:
		session.add(uni)
		session.add(a)
		session.add(c)
		session.add(p)
		session.add(test_review_details)
		session.add(test_review)
		session.add(test_account)
		session.commit()
		session.refresh(test_review)
		session.refresh(test_review_details)
		session.refresh(test_account)
	review_id = test_review.id
	account_id = test_account.id

	try:
		account_ops.dislikeReviewForAccount(test_account, test_review) #method to test
	except Exception:
		assert False

	#make sure the dislike has been added
	with Session(engine) as session:
		statement = select(Account).where(Account.id==account_id)
		results = session.exec(statement)
		res = results.one()
		dislike_list = res.disliked_reviews
		if len(dislike_list) != 1:
			assert False
		if dislike_list[0].comment != "testing dislikeReviewForAccount method":
			assert False
		statement = select(Review).where(Review.id==review_id)
		results = session.exec(statement)
		res = results.one()
		dislike_list = res.get_disliked_by()
		if len(dislike_list) != 1:
			assert False
		if dislike_list[0].username != "test_dislike_account":
			assert False

	#cleanup
	with Session(engine) as session:
		session.delete(uni)
		session.delete(a)
		session.delete(c)
		session.delete(p)
		session.delete(test_review_details)
		session.delete(test_review)
		session.delete(test_account)
		session.commit()

def test_dislike_review_for_account_for_liked_review():
	#setup
	#create needed rows in db
	uni = University(name="test university")
	a = Account(username="test", email="test email", password_hash="test")
	test_account = Account(username="test_dislike_account", email="test_dislike email", password_hash="test")
	c = Course(code="IT326", university=uni, rating=1.0)
	p = Professor(name="test", university=uni)
	test_review_details = ReviewDetails(class_reviewed=c, created_by_account=a, grade_received="A", semester_taken="Fall", year_taken="2026", textbook_required=True, attendance_required=True, professor=p)
	test_review = Review(review_details=test_review_details, rating=1.0, comment="testing dislikeReviewForAccount method")
	test_account.liked_reviews.append(test_review)
	with Session(engine) as session:
		session.add(uni)
		session.add(a)
		session.add(c)
		session.add(p)
		session.add(test_review_details)
		session.add(test_review)
		session.add(test_account)
		session.commit()
		session.refresh(test_review)
		session.refresh(test_review_details)
		session.refresh(test_account)
	review_id = test_review.id
	account_id = test_account.id

	try:
		account_ops.dislikeReviewForAccount(test_account, test_review) #method to test
	except Exception:
		assert False

	#make sure the dislike has been added and the like removed
	with Session(engine) as session:
		statement = select(Account).where(Account.id==account_id)
		results = session.exec(statement)
		res = results.one()
		if len(res.disliked_reviews) != 1:
			assert False
		if len(res.liked_reviews) != 0:
			assert False
		statement = select(ReviewLike).where(ReviewLike.review_id==review_id, ReviewLike.account_id==account_id)
		results = session.exec(statement)
		if results.first() is not None:
			assert False

	#cleanup
	with Session(engine) as session:
		session.delete(uni)
		session.delete(a)
		session.delete(c)
		session.delete(p)
		session.delete(test_review_details)
		session.delete(test_review)
		session.delete(test_account)
		session.commit()

def test_remove_disliked_review_for_account():
	#setup
	#create needed rows in db
	uni = University(name="test university")
	a = Account(username="test", email="test email", password_hash="test")
	test_account = Account(username="test_dislike_account", email="test_dislike email", password_hash="test")
	c = Course(code="IT326", university=uni, rating=1.0)
	p = Professor(name="test", university=uni)
	test_review_details = ReviewDetails(class_reviewed=c, created_by_account=a, grade_received="A", semester_taken="Fall", year_taken="2026", textbook_required=True, attendance_required=True, professor=p)
	test_review = Review(review_details=test_review_details, rating=1.0, comment="testing removeDislikedReviewForAccount method")
	test_account.disliked_reviews.append(test_review)
	with Session(engine) as session:
		session.add(uni)
		session.add(a)
		session.add(c)
		session.add(p)
		session.add(test_review_details)
		session.add(test_review)
		session.add(test_account)
		session.commit()
		session.refresh(test_review)
		session.refresh(test_review_details)
		session.refresh(test_account)
	review_id = test_review.id
	account_id = test_account.id

	try:
		account_ops.removeDislikedReviewForAccount(test_account, test_review) #method to test
	except Exception:
		assert False

	#make sure the dislike has been removed
	with Session(engine) as session:
		statement = select(Account).where(Account.id==account_id)
		results = session.exec(statement)
		res = results.one()
		if len(res.disliked_reviews) != 0:
			assert False
		statement = select(ReviewDislike).where(ReviewDislike.review_id==review_id, ReviewDislike.account_id==account_id)
		results = session.exec(statement)
		if results.first() is not None:
			assert False

	#cleanup
	with Session(engine) as session:
		session.delete(uni)
		session.delete(a)
		session.delete(c)
		session.delete(p)
		session.delete(test_review_details)
		session.delete(test_review)
		session.delete(test_account)
		session.commit()

def test_add_review_created_by_account():
	#setup
	#create needed rows in db
	uni = University(name="test university")
	a = Account(username="test", email="test email", password_hash="test")
	c = Course(code="IT326", university=uni, rating=1.0)
	p = Professor(name="test", university=uni)
	test_review_details = ReviewDetails(class_reviewed=c, created_by_account=a, grade_received="A", semester_taken="Fall", year_taken="2026", textbook_required=True, attendance_required=True, professor=p)
	test_review = Review(review_details=test_review_details, rating=1.0, comment="testing addReviewCreatedByAccount method")
	with Session(engine) as session:
		session.add(uni)
		session.add(a)
		session.add(c)
		session.add(p)
		session.add(test_review_details)
		session.add(test_review)
		session.commit()
		session.refresh(a)
		session.refresh(test_review)
		session.refresh(test_review_details)
	account_id = a.id

	try:
		account_ops.addReviewCreatedByAccount(a, test_review) #method to test
	except Exception:
		assert False

	#make sure the review is in the account's created reviews
	with Session(engine) as session:
		statement = select(Account).where(Account.id==account_id)
		results = session.exec(statement)
		res = results.one()
		created_list = res.reviews_created
		if len(created_list) != 1:
			assert False
		if created_list[0].comment != "testing addReviewCreatedByAccount method":
			assert False

	#cleanup
	with Session(engine) as session:
		session.delete(uni)
		session.delete(a)
		session.delete(c)
		session.delete(p)
		session.delete(test_review_details)
		session.delete(test_review)
		session.commit()

def test_add_review_created_by_account_for_other_accounts_review():
	#setup
	#create needed rows in db
	uni = University(name="test university")
	a = Account(username="test", email="test email", password_hash="test")
	test_account = Account(username="test_other_account", email="test_other email", password_hash="test")
	c = Course(code="IT326", university=uni, rating=1.0)
	p = Professor(name="test", university=uni)
	test_review_details = ReviewDetails(class_reviewed=c, created_by_account=a, grade_received="A", semester_taken="Fall", year_taken="2026", textbook_required=True, attendance_required=True, professor=p)
	test_review = Review(review_details=test_review_details, rating=1.0, comment="testing addReviewCreatedByAccount method")
	with Session(engine) as session:
		session.add(uni)
		session.add(a)
		session.add(c)
		session.add(p)
		session.add(test_review_details)
		session.add(test_review)
		session.add(test_account)
		session.commit()
		session.refresh(a)
		session.refresh(test_account)
		session.refresh(test_review)
		session.refresh(test_review_details)
	account_id = a.id
	review_details_id = test_review_details.id

	#test method
	try:
		account_ops.addReviewCreatedByAccount(test_account, test_review)
	except ValueError as e:
		if str(e) != "This review already belongs to another account.":
			assert False
		#make sure the review still belongs to the original account
		with Session(engine) as session:
			statement = select(ReviewDetails).where(ReviewDetails.id==review_details_id)
			results = session.exec(statement)
			res = results.one()
			if res.created_by_account_id != account_id:
				assert False
		#cleanup
		with Session(engine) as session:
			session.delete(uni)
			session.delete(a)
			session.delete(c)
			session.delete(p)
			session.delete(test_review_details)
			session.delete(test_review)
			session.delete(test_account)
			session.commit()
		#end test
		return
	assert False

def test_remove_review_created_by_account():
	#setup
	#create needed rows in db
	uni = University(name="test university")
	a = Account(username="test", email="test email", password_hash="test")
	c = Course(code="IT326", university=uni, rating=1.0)
	p = Professor(name="test", university=uni)
	test_review_details = ReviewDetails(class_reviewed=c, created_by_account=a, grade_received="A", semester_taken="Fall", year_taken="2026", textbook_required=True, attendance_required=True, professor=p)
	test_review = Review(review_details=test_review_details, rating=1.0, comment="testing removeReviewCreatedByAccount method")
	with Session(engine) as session:
		session.add(uni)
		session.add(a)
		session.add(c)
		session.add(p)
		session.add(test_review_details)
		session.add(test_review)
		session.commit()
		session.refresh(a)
		session.refresh(test_review)
		session.refresh(test_review_details)
	account_id = a.id
	review_id = test_review.id
	review_details_id = test_review_details.id

	try:
		account_ops.removeReviewCreatedByAccount(a, test_review) #method to test
	except Exception:
		assert False

	#make sure the review was removed from the account and deleted along with its review details
	with Session(engine) as session:
		statement = select(Account).where(Account.id==account_id)
		results = session.exec(statement)
		res = results.one()
		if len(res.reviews_created) != 0:
			assert False
		statement = select(Review).where(Review.id==review_id)
		results = session.exec(statement)
		if results.first() is not None:
			assert False
		statement = select(ReviewDetails).where(ReviewDetails.id==review_details_id)
		results = session.exec(statement)
		if results.first() is not None:
			assert False

	#cleanup
	with Session(engine) as session:
		session.delete(uni)
		session.delete(a)
		session.delete(c)
		session.delete(p)
		session.commit()
