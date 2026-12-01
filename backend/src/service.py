from fastapi import HTTPException
import re
from src.models.account import Account  
from src.models.university import University
from src.models.review import Review 
from src.models.professor import Professor  
from src.models.course import Course
from src.operations.review_ops import ReviewOps
from src.operations.university_ops import UniversityOps
from src.operations.course_ops import CourseOps
from src.operations.account_ops import AccountOps

class Service():
	def __init__(self):
		self.USERNAME_REGEX = re.compile(r"^[a-zA-Z0-9](?:[a-zA-Z0-9_-]{1,18}[a-zA-Z0-9])?$") 	# Limit username to 3-20 characters, start with alphanumeric character, and allow only letters, numbers, underscores, and hypens
		self.PASSWORD_REGEX = re.compile(r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&#])[A-Za-z\d@$!%*?&#]{8,}$") 	# Limit passwords to 8-20 chars, no spaces
		self.EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$") 	# Limit email to format username@website.domain

		self.review_ops = ReviewOps()
		self.university_ops = UniversityOps()
		self.course_ops = CourseOps()
		self.account_ops = AccountOps()

	def create_new_account(self, username: str, password: str, email: str):
		# Check parameters against regular expressions
		if re.match(self.USERNAME_REGEX, username) is None:
			return False
		if re.match(self.PASSWORD_REGEX, password) is None:
			return False
		if re.match(self.EMAIL_REGEX, email) is None:
			return False

		# Pass the validated parameters to account_ops and return
		return self.account_ops.createAccount(username, password, email)

	def delete_account(self, username: str, password: str):
		# Check parameters against regular expressions
		if re.match(self.USERNAME_REGEX, username) is None:
			return False
		if re.match(self.PASSWORD_REGEX, password) is None:
			return False

		# Return false if the username doesn't exist
		account = self.account_ops.getAccountByUsername(username)
		if account is None:
			return False

		# Return false if the password doesn't match the account's password hash
		if not account.validatePassword(password):
			return False

		# Pass the validated account to account_ops and return
		return self.account_ops.deleteAccount(account)

	def update_account(self, username: str, old_password: str, new_password: str, email: str):
		# Check parameters against regular expressions
		if re.match(self.USERNAME_REGEX, username) is None:
			return False
		if re.match(self.PASSWORD_REGEX, old_password) is None:
			return False
		# A new password and/or a new email must be provided, only check the ones that were
		if not new_password and not email:
			return False
		if new_password and re.match(self.PASSWORD_REGEX, new_password) is None:
			return False
		if email and re.match(self.EMAIL_REGEX, email) is None:
			return False

		# Pass the validated parameters to account_ops and return
		return self.account_ops.updateAccount(username, old_password, new_password, email)

	def login(self, username: str, password: str):
		# Check parameters against regular expressions
		if re.match(self.USERNAME_REGEX, username) is None:
			return False
		if re.match(self.PASSWORD_REGEX, password) is None:
			return False

		# Pass the validated parameters to account_ops and return
		return self.account_ops.login(username, password)

	def update_class_review(self, review_id: int, rating: float, comment: str):
		if rating < 0 or rating > 5:
			raise HTTPException(
				status_code=400,
				detail="Rating must be between 0.0 and 5.0",
			)
		if len(comment) > 500: #this value is arbitrary, we could change it
			raise HTTPException(
				status_code=400,
				detail="Comment must be 500 characters or less",
			)
		r = self.review_ops.get_review_by_id(review_id)
		if r == None:
			raise HTTPException(
				status_code=400,
				detail="Review does not exist",
			)
		self.review_ops.update_review(r=r, rating=rating, comment=comment)
		#have to make sure we update the class's rating too, in case it changed
		r = self.review_ops.get_review_by_id(review_id)
		c = r.get_class_reviewed()
		self.course_ops.update_course_rating_based_on_reviews(c)

	def delete_review(self, review_id: int):
		r = self.review_ops.get_review_by_id(review_id)
		if r == None:
			raise HTTPException(
				status_code=400,
				detail="Review does not exist",
			)	
		self.review_ops.delete_review(r)
	
	def create_course(self, code: str, university: str):
		if len(code) < 3 or len(code) > 10: #make sure code is valid
			raise HTTPException(
				status_code=400,
				detail="Code must be between 3 to 10 characters",
			)	
		uni = self.university_ops.getUniversityByName(university)
		if uni is None: #make sure university exists
			raise HTTPException(
				status_code=400,
				detail="University does not exist",
			)	
		course = Course(code=code, university=uni)	
		return self.course_ops.create_course(course)

	def add_course_to_favorite_list(self, account_id: int, course_id: int):
		account = self.account_ops.getAccountByID(account_id)
		if account is None:
			raise HTTPException(
				status_code=400,
				detail="Account does not exist",
			)	
		course = self.course_ops.get_course_by_id(course_id)
		if course is None:
			raise HTTPException(
				status_code=400,
				detail="Class does not exist",
			)	
		self.account_ops.addFavoriteCourseToAccount(account, course)

	def get_favorite_courses(self, account_id: int):
		account = self.account_ops.getAccountByID(account_id)
		if account is None:
			raise HTTPException(
				status_code=400,
				detail="Account does not exist",
			)
		return self.account_ops.getFavoriteCoursesForAccount(account)
