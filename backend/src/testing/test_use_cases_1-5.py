import pytest
from src.database import engine
from sqlmodel import *
from src.controller import Controller
from src.models.account import Account
from src.models.university import University
from src.models.review import Review
from src.models.review_details import ReviewDetails
from src.models.professor import Professor
from src.models.course import Course

controller = Controller()

#Use Case 1: create_new_account tests

#all inputs valid
def test_create_new_account_for_valid_inputs():
	#test method
	success = controller.create_new_account("test_account", "Password1!", "test@test.com")
	if success != True:
		assert False
	#make sure the account was created with a hashed password
	with Session(engine) as session:
		statement = select(Account).where(Account.username=="test_account")
		results = session.exec(statement)
		a = results.one()
		if a.email != "test@test.com":
			assert False #account was not saved correctly
		if a.password_hash == "Password1!":
			assert False #password was not hashed
		if not a.validatePassword("Password1!"):
			assert False
		#cleanup
		session.delete(a)
		session.commit()

#invalid username
def test_create_new_account_for_invalid_username():
	#test method
	success = controller.create_new_account("a!", "Password1!", "test@test.com")
	if success != False:
		assert False
	#make sure the account was not created
	with Session(engine) as session:
		statement = select(Account).where(Account.email=="test@test.com")
		results = session.exec(statement)
		if results.first() is not None:
			assert False

#invalid password
def test_create_new_account_for_invalid_password():
	#test method
	success = controller.create_new_account("test_account", "password", "test@test.com")
	if success != False:
		assert False
	#make sure the account was not created
	with Session(engine) as session:
		statement = select(Account).where(Account.username=="test_account")
		results = session.exec(statement)
		if results.first() is not None:
			assert False

#invalid email
def test_create_new_account_for_invalid_email():
	#test method
	success = controller.create_new_account("test_account", "Password1!", "not an email")
	if success != False:
		assert False
	#make sure the account was not created
	with Session(engine) as session:
		statement = select(Account).where(Account.username=="test_account")
		results = session.exec(statement)
		if results.first() is not None:
			assert False

#username is already taken
def test_create_new_account_for_existing_username():
	#setup
	#create needed rows in db
	a = Account("test_account", "Password1!", "test@test.com")
	with Session(engine) as session:
		session.add(a)
		session.commit()
		session.refresh(a)
	#test method
	success = controller.create_new_account("test_account", "Password1!", "other@test.com")
	if success != False:
		assert False
	#make sure a second account was not created
	with Session(engine) as session:
		statement = select(Account).where(Account.username=="test_account")
		results = session.exec(statement)
		if len(results.all()) != 1:
			assert False
	#cleanup
	with Session(engine) as session:
		session.delete(a)
		session.commit()

#email is already taken
def test_create_new_account_for_existing_email():
	#setup
	#create needed rows in db
	a = Account("test_account", "Password1!", "test@test.com")
	with Session(engine) as session:
		session.add(a)
		session.commit()
		session.refresh(a)
	#test method
	success = controller.create_new_account("other_account", "Password1!", "test@test.com")
	if success != False:
		assert False
	#make sure a second account was not created
	with Session(engine) as session:
		statement = select(Account).where(Account.username=="other_account")
		results = session.exec(statement)
		if results.first() is not None:
			assert False
	#cleanup
	with Session(engine) as session:
		session.delete(a)
		session.commit()



#Use Case 2: delete_account tests

#all inputs valid
def test_delete_account_for_valid_inputs():
	#setup
	#create needed rows in db
	a = Account("test_account", "Password1!", "test@test.com")
	with Session(engine) as session:
		session.add(a)
		session.commit()
		session.refresh(a)
	account_id = a.id
	controller.login("test_account", "Password1!")
	#test method
	success = controller.delete_account("test_account", "Password1!")
	if success != True:
		assert False
	#make sure the account was deleted and no longer has access
	with Session(engine) as session:
		statement = select(Account).where(Account.id==account_id)
		results = session.exec(statement)
		if results.first() is not None:
			assert False
	if "test_account" in controller.logged_in_accounts:
		assert False

#deleting an account also deletes the reviews it created
def test_delete_account_with_review():
	#setup
	#create needed rows in db
	uni = University(name="test university")
	a = Account("test_account", "Password1!", "test@test.com")
	c = Course(code="IT326", university=uni, rating=1.0)
	p = Professor(name="test", university=uni)
	test_review_details = ReviewDetails(class_reviewed=c, created_by_account=a, grade_received="A", semester_taken="Fall", year_taken="2026", textbook_required=True, attendance_required=True, professor=p)
	test_review = Review(review_details=test_review_details, rating=1.0, comment="testing delete_account method")
	a.favorite_courses.append(c)
	with Session(engine) as session:
		session.add(uni)
		session.add(a)
		session.add(c)
		session.add(p)
		session.add(test_review_details)
		session.add(test_review)
		session.commit()
		session.refresh(a)
		session.refresh(c)
		session.refresh(test_review)
		session.refresh(test_review_details)
	account_id = a.id
	course_id = c.id
	review_id = test_review.id
	review_details_id = test_review_details.id
	#test method
	success = controller.delete_account("test_account", "Password1!")
	if success != True:
		assert False
	#make sure the account and its review were deleted, but not the course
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
		statement = select(Course).where(Course.id==course_id)
		results = session.exec(statement)
		c = results.one()
		if len(c.favorited_by) != 0:
			assert False
	#cleanup
	with Session(engine) as session:
		session.delete(uni)
		session.delete(c)
		session.delete(p)
		session.commit()

#wrong password
def test_delete_account_for_wrong_password():
	#setup
	#create needed rows in db
	a = Account("test_account", "Password1!", "test@test.com")
	with Session(engine) as session:
		session.add(a)
		session.commit()
		session.refresh(a)
	account_id = a.id
	#test method
	success = controller.delete_account("test_account", "WrongPassword1!")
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

#invalid password
def test_delete_account_for_invalid_password():
	#setup
	#create needed rows in db
	a = Account("test_account", "Password1!", "test@test.com")
	with Session(engine) as session:
		session.add(a)
		session.commit()
		session.refresh(a)
	account_id = a.id
	#test method
	success = controller.delete_account("test_account", "")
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

#there is no account with that username
def test_delete_account_for_invalid_account():
	#test method
	success = controller.delete_account("test_account", "Password1!")
	if success != False:
		assert False



#Use Case 3: update_account tests

#all inputs valid
def test_update_account_for_valid_inputs():
	#setup
	#create needed rows in db
	a = Account("test_account", "Password1!", "test@test.com")
	with Session(engine) as session:
		session.add(a)
		session.commit()
		session.refresh(a)
	account_id = a.id
	#test method
	success = controller.update_account("test_account", "Password1!", "NewPassword1!", "new@test.com")
	if success != True:
		assert False
	#make sure the password and email were updated
	with Session(engine) as session:
		statement = select(Account).where(Account.id==account_id)
		results = session.exec(statement)
		res = results.one()
		if res.email != "new@test.com":
			assert False
		if not res.validatePassword("NewPassword1!"):
			assert False
	#make sure only the new password can be used to log in
	if controller.login("test_account", "Password1!") != False:
		assert False
	if controller.login("test_account", "NewPassword1!") != True:
		assert False
	controller.logout("test_account")
	#cleanup
	with Session(engine) as session:
		session.delete(a)
		session.commit()

#only the email is updated
def test_update_account_for_email_only():
	#setup
	#create needed rows in db
	a = Account("test_account", "Password1!", "test@test.com")
	with Session(engine) as session:
		session.add(a)
		session.commit()
		session.refresh(a)
	account_id = a.id
	#test method
	success = controller.update_account("test_account", "Password1!", "", "new@test.com")
	if success != True:
		assert False
	#make sure only the email was updated
	with Session(engine) as session:
		statement = select(Account).where(Account.id==account_id)
		results = session.exec(statement)
		res = results.one()
		if res.email != "new@test.com":
			assert False
		if not res.validatePassword("Password1!"):
			assert False
	#cleanup
	with Session(engine) as session:
		session.delete(a)
		session.commit()

#only the password is updated
def test_update_account_for_password_only():
	#setup
	#create needed rows in db
	a = Account("test_account", "Password1!", "test@test.com")
	with Session(engine) as session:
		session.add(a)
		session.commit()
		session.refresh(a)
	account_id = a.id
	#test method
	success = controller.update_account("test_account", "Password1!", "NewPassword1!", "")
	if success != True:
		assert False
	#make sure only the password was updated
	with Session(engine) as session:
		statement = select(Account).where(Account.id==account_id)
		results = session.exec(statement)
		res = results.one()
		if res.email != "test@test.com":
			assert False
		if not res.validatePassword("NewPassword1!"):
			assert False
	#cleanup
	with Session(engine) as session:
		session.delete(a)
		session.commit()

#no new password or email
def test_update_account_for_nothing_to_update():
	#setup
	#create needed rows in db
	a = Account("test_account", "Password1!", "test@test.com")
	with Session(engine) as session:
		session.add(a)
		session.commit()
		session.refresh(a)
	#test method
	success = controller.update_account("test_account", "Password1!", "", "")
	if success != False:
		assert False
	#cleanup
	with Session(engine) as session:
		session.delete(a)
		session.commit()

#wrong old password
def test_update_account_for_wrong_password():
	#setup
	#create needed rows in db
	a = Account("test_account", "Password1!", "test@test.com")
	with Session(engine) as session:
		session.add(a)
		session.commit()
		session.refresh(a)
	account_id = a.id
	#test method
	success = controller.update_account("test_account", "WrongPassword1!", "NewPassword1!", "new@test.com")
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

#invalid new password
def test_update_account_for_invalid_new_password():
	#setup
	#create needed rows in db
	a = Account("test_account", "Password1!", "test@test.com")
	with Session(engine) as session:
		session.add(a)
		session.commit()
		session.refresh(a)
	account_id = a.id
	#test method
	success = controller.update_account("test_account", "Password1!", "weak", "new@test.com")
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

#invalid new email
def test_update_account_for_invalid_email():
	#setup
	#create needed rows in db
	a = Account("test_account", "Password1!", "test@test.com")
	with Session(engine) as session:
		session.add(a)
		session.commit()
		session.refresh(a)
	account_id = a.id
	#test method
	success = controller.update_account("test_account", "Password1!", "NewPassword1!", "not an email")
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

#new email is already used by another account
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
	#test method
	success = controller.update_account("test_account", "Password1!", "", "other@test.com")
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

#there is no account with that username
def test_update_account_for_invalid_account():
	#test method
	success = controller.update_account("test_account", "Password1!", "NewPassword1!", "new@test.com")
	if success != False:
		assert False



#Use Case 4: login tests

#all inputs valid
def test_login_for_valid_inputs():
	#setup
	#create needed rows in db
	a = Account("test_account", "Password1!", "test@test.com")
	with Session(engine) as session:
		session.add(a)
		session.commit()
		session.refresh(a)
	#test method
	success = controller.login("test_account", "Password1!")
	if success != True:
		assert False
	#make sure the client was granted access to the account
	if "test_account" not in controller.logged_in_accounts:
		assert False
	#cleanup
	controller.logout("test_account")
	with Session(engine) as session:
		session.delete(a)
		session.commit()

#wrong password
def test_login_for_wrong_password():
	#setup
	#create needed rows in db
	a = Account("test_account", "Password1!", "test@test.com")
	with Session(engine) as session:
		session.add(a)
		session.commit()
		session.refresh(a)
	#test method
	success = controller.login("test_account", "WrongPassword1!")
	if success != False:
		assert False
	#make sure the client was not granted access to the account
	if "test_account" in controller.logged_in_accounts:
		assert False
	#cleanup
	with Session(engine) as session:
		session.delete(a)
		session.commit()

#invalid username
def test_login_for_invalid_username():
	#test method
	success = controller.login("a!", "Password1!")
	if success != False:
		assert False
	if "a!" in controller.logged_in_accounts:
		assert False

#there is no account with that username
def test_login_for_invalid_account():
	#test method
	success = controller.login("test_account", "Password1!")
	if success != False:
		assert False
	if "test_account" in controller.logged_in_accounts:
		assert False



#Use Case 5: logout tests

#account is logged in
def test_logout_for_logged_in_account():
	#setup
	#create needed rows in db
	a = Account("test_account", "Password1!", "test@test.com")
	with Session(engine) as session:
		session.add(a)
		session.commit()
		session.refresh(a)
	controller.login("test_account", "Password1!")
	#test method
	success = controller.logout("test_account")
	if success != True:
		assert False
	#make sure the client no longer has access to the account
	if "test_account" in controller.logged_in_accounts:
		assert False
	#cleanup
	with Session(engine) as session:
		session.delete(a)
		session.commit()

#account is not logged in
def test_logout_for_logged_out_account():
	#test method
	success = controller.logout("test_account")
	if success != False:
		assert False
