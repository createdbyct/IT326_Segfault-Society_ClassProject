from fastapi import HTTPException
from sqlmodel import Session

from src.database import engine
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
from src.operations.professor_ops import ProfessorOps

class Service():
	def __init__(self):
		self.USERNAME_REGEX = re.compile(r"^[a-zA-Z0-9](?:[a-zA-Z0-9_-]{1,18}[a-zA-Z0-9])?$") 	# Limit username to 3-20 characters, start with alphanumeric character, and allow only letters, numbers, underscores, and hypens
		self.PASSWORD_REGEX = re.compile(r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&#])[A-Za-z\d@$!%*?&#]{8,}$") 	# Limit passwords to 8-20 chars, no spaces
		self.EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$") 	# Limit email to format username@website.domain

		self.review_ops = ReviewOps()
		self.university_ops = UniversityOps()
		self.course_ops = CourseOps()
		self.account_ops = AccountOps()
		self.professor_ops = ProfessorOps()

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

		# The password has to be correct before the account can be deleted
		if not self.account_ops.login(username, password):
			return False

		# Find the account by username, then delete it
		accounts = self.account_ops.getAccounts(username, None)
		if not accounts:
			return False
		# Deleting the account deletes its reviews, so remember which classes they were on
		course_ids = {review.review_details.class_id for review in self.account_ops.getReviewsCreatedForAccount(accounts[0])}
		deleted = self.account_ops.deleteAccount(accounts[0])
		# ...and update those classes' ratings without the deleted reviews
		for course_id in course_ids:
			course = self.course_ops.getCourseByID(course_id)
			if course is not None:
				self.course_ops.updateCourseRatingBasedOnReviews(course)
		return deleted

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

	# Find an account by username. Returns None when there isn't one.
	def get_account(self, username: str) -> Account:
		if username is None or re.match(self.USERNAME_REGEX, username) is None:
			return None
		accounts = self.account_ops.getAccounts(username, None)
		return accounts[0] if accounts else None

	def login(self, username: str, password: str):
		# Check parameters against regular expressions
		if re.match(self.USERNAME_REGEX, username) is None:
			return False
		if re.match(self.PASSWORD_REGEX, password) is None:
			return False

		# Pass the validated parameters to account_ops and return
		return self.account_ops.login(username, password)

	# Search classes by code, optionally only at one university (use cases 6 and 7)
	def get_courses(self, code: str, university: str = None) -> list[Course]:
		# An empty search returns nothing rather than every class
		if code is None or not code.strip():
			return []

		university_record = None
		if university is not None and university.strip():
			name = university.strip()
			university_record = self.university_ops.getUniversityByName(name)
			if university_record is None:
				return []

		return self.course_ops.getCourses(code.strip(), university_record)

	# Retrieve a class (use case 8). Returns None when the class doesn't exist.
	def get_course(self, course_id: int) -> Course:
		return self.course_ops.getCourseByID(course_id)

	# Look up professors by name, optionally at one university (so a review can get a professor_id)
	def get_professors(self, name: str, university: str = None) -> list[Professor]:
		# An empty search returns nothing rather than every professor
		if name is None or not name.strip():
			return []

		university_record = None
		if university is not None and university.strip():
			university_record = self.university_ops.getUniversityByName(university.strip())
			if university_record is None:
				return []

		return self.professor_ops.getProfessors(name.strip(), university_record)

	# Add a university so classes and professors can be added to it. Returns the new id.
	def create_university(self, name: str) -> int:
		name = (name or "").strip()
		if len(name) < 3 or len(name) > 100:
			raise HTTPException(status_code=400, detail="University name must be between 3 and 100 characters")
		if self.university_ops.getUniversityByName(name) is not None:
			raise HTTPException(status_code=400, detail="That university already exists")
		self.university_ops.createUniversity(University(name=name))
		return self.university_ops.getUniversityByName(name).id

	# Add a professor at a university that already exists. Returns the new id.
	def create_professor(self, name: str, university: str) -> int:
		name = (name or "").strip()
		if len(name) < 2 or len(name) > 100:
			raise HTTPException(status_code=400, detail="Professor name must be between 2 and 100 characters")
		university_record = self.university_ops.getUniversityByName((university or "").strip())
		if university_record is None:
			raise HTTPException(status_code=400, detail="University does not exist")
		if self.professor_ops.getProfessors(name, university_record):
			raise HTTPException(status_code=400, detail="That professor is already listed at this university")
		professor = Professor(name, university_id=university_record.id)
		self.professor_ops.createProfessor(professor)
		return professor.id










	def update_class_review(self, review_id: int, account_id: int, rating: float, comment: str):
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
		# Only the person who wrote the review can change it
		if r.get_review_details().created_by_account_id != account_id:
			raise HTTPException(
				status_code=403,
				detail="You can only change your own reviews",
			)
		self.review_ops.update_review(r=r, rating=rating, comment=comment)
		#have to make sure we update the class's rating too, in case it changed
		r = self.review_ops.get_review_by_id(review_id)
		c = r.get_class_reviewed()
		self.course_ops.updateCourseRatingBasedOnReviews(c)

	def delete_review(self, review_id: int, account_id: int):
		r = self.review_ops.get_review_by_id(review_id)
		if r == None:
			raise HTTPException(
				status_code=400,
				detail="Review does not exist",
			)
		# Only the person who wrote the review can delete it
		if r.get_review_details().created_by_account_id != account_id:
			raise HTTPException(
				status_code=403,
				detail="You can only delete your own reviews",
			)
		course_id = r.get_review_details().class_id
		self.review_ops.delete_review(r)
		# The class's rating changes when one of its reviews is removed
		self.course_ops.updateCourseRatingBasedOnReviews(self.course_ops.getCourseByID(course_id))
	
	def create_course(self, code: str, name: str, university: str, account_id: int):
		if len(code) < 3 or len(code) > 10: #make sure code is valid
			raise HTTPException(
				status_code=400,
				detail="Code must be between 3 to 10 characters",
			)	
		name = (name or "").strip()
		if not 3 <= len(name) <= 100: #make sure the class name is valid
			raise HTTPException(
				status_code=400,
				detail="Class name must be between 3 and 100 characters",
			)
		uni = None
		if university is not None:
			uni = self.university_ops.getUniversityByName(university)
		if uni is None: #make sure university exists
			raise HTTPException(
				status_code=400,
				detail="University does not exist",
			)	
		if self.account_ops.getAccountByID(account_id) is None:
			raise HTTPException(
				status_code=400,
				detail="Account does not exist",
			)
		course = Course(code=code, university=uni, name=name, created_by_account_id=account_id)
		return self.course_ops.createCourse(course)

	def add_course_to_favorite_list(self, account_id: int, course_id: int):
		account = self.account_ops.getAccountByID(account_id)
		if account is None:
			raise HTTPException(
				status_code=400,
				detail="Account does not exist",
			)	
		course = self.course_ops.getCourseByID(course_id)
		if course is None:
			raise HTTPException(
				status_code=400,
				detail="Class does not exist",
			)	
		self.account_ops.addFavoriteCourseToAccount(account, course)

	# The reviews an account wrote, newest first (shown on the account page)
	def get_created_reviews(self, account_id: int) -> list[Review]:
		account = self.account_ops.getAccountByID(account_id)
		if account is None:
			raise HTTPException(status_code=400, detail="Account does not exist")
		return self.account_ops.getReviewsCreatedForAccount(account)

	def get_favorite_courses(self, account_id: int):
		account = self.account_ops.getAccountByID(account_id)
		if account is None:
			raise HTTPException(
				status_code=400,
				detail="Account does not exist",
			)
		return self.account_ops.getFavoriteCoursesForAccount(account)

	def update_favorite_class(self, account_id: int, course_ids: list[int]) -> bool:
		if len(course_ids) != len(set(course_ids)):
			raise HTTPException(status_code=400, detail="Course IDs must be unique")

		account = self.account_ops.getAccountByID(account_id)
		if account is None:
			raise HTTPException(status_code=400, detail="Account does not exist")
		courses = []
		for course_id in course_ids:
			course = self.course_ops.getCourseByID(course_id)
			if course is None:
				raise HTTPException(status_code=400, detail="Class does not exist")
			courses.append(course)
		return self.account_ops.replaceFavoriteCoursesForAccount(account, courses)

	def remove_course_from_favorite_list(self, account_id: int, course_id: int) -> bool:
		account = self.account_ops.getAccountByID(account_id)
		if account is None:
			raise HTTPException(status_code=400, detail="Account does not exist")
		course = self.course_ops.getCourseByID(course_id)
		if course is None:
			raise HTTPException(status_code=400, detail="Class does not exist")
		self.account_ops.removeFavoriteCourseFromAccount(account, course)
		return True

	def like_review(self, account_id: int, review_id: int) -> bool:
		account = self.account_ops.getAccountByID(account_id)
		if account is None:
			raise HTTPException(status_code=400, detail="Account does not exist")
		review = self.review_ops.get_review_by_id(review_id)
		if review is None:
			raise HTTPException(status_code=400, detail="Review does not exist")
		self.account_ops.likeReviewForAccount(account, review)
		return True

	def dislike_review(self, account_id: int, review_id: int) -> bool:
		account = self.account_ops.getAccountByID(account_id)
		if account is None:
			raise HTTPException(status_code=400, detail="Account does not exist")
		review = self.review_ops.get_review_by_id(review_id)
		if review is None:
			raise HTTPException(status_code=400, detail="Review does not exist")
		self.account_ops.dislikeReviewForAccount(account, review)
		return True

	# Undo a like (does nothing if the account hadn't liked it)
	def remove_like_review(self, account_id: int, review_id: int) -> bool:
		account = self.account_ops.getAccountByID(account_id)
		if account is None:
			raise HTTPException(status_code=400, detail="Account does not exist")
		review = self.review_ops.get_review_by_id(review_id)
		if review is None:
			raise HTTPException(status_code=400, detail="Review does not exist")
		self.account_ops.removeLikedReviewForAccount(account, review)
		return True

	# Undo a dislike (does nothing if the account hadn't disliked it)
	def remove_dislike_review(self, account_id: int, review_id: int) -> bool:
		account = self.account_ops.getAccountByID(account_id)
		if account is None:
			raise HTTPException(status_code=400, detail="Account does not exist")
		review = self.review_ops.get_review_by_id(review_id)
		if review is None:
			raise HTTPException(status_code=400, detail="Review does not exist")
		self.account_ops.removeDislikedReviewForAccount(account, review)
		return True

	def get_top_rated_classes(self) -> list[Course]:
		courses = self.course_ops.getCourses("", None)
		rated_courses = [course for course in courses if course.reviews]
		rated_courses.sort(key=lambda course: (-course.rating, course.id))
		return rated_courses[:10]

	def get_bottom_rated_classes(self) -> list[Course]:
		courses = self.course_ops.getCourses("", None)
		rated_courses = [course for course in courses if course.reviews]
		rated_courses.sort(key=lambda course: (course.rating, course.id))
		return rated_courses[:10]

	def delete_class(self, course_id: int, account_id: int) -> bool:
		course = self.course_ops.getCourseByID(course_id)
		if course is None:
			raise HTTPException(status_code=400, detail="Class does not exist")
		# Only the account that added the class can delete it
		if course.created_by_account_id != account_id:
			raise HTTPException(status_code=403, detail="Only the person who added this class can delete it")
		# Delete the class's reviews first (their likes / dislikes go with them); the database
		# won't keep reviews that point to a class that no longer exists
		for review in self.review_ops.get_reviews(course_id=course_id):
			self.review_ops.delete_review(review)
		# Load the class again (its review list changed), then delete it; favorites of it go with it
		self.course_ops.deleteCourse(self.course_ops.getCourseByID(course_id))
		return True

	def update_class(self, course_id: int, code: str, name: str, university: str, account_id: int) -> bool:
		code = code.strip()
		if not 3 <= len(code) <= 10:
			raise HTTPException(
				status_code=400, detail="Code must be between 3 to 10 characters"
			)
		class_name = (name or "").strip()
		if not 3 <= len(class_name) <= 100:
			raise HTTPException(
				status_code=400, detail="Class name must be between 3 and 100 characters"
			)

		course = self.course_ops.getCourseByID(course_id)
		if course is None:
			raise HTTPException(status_code=400, detail="Class does not exist")
		# Only the account that added the class can edit it
		if course.created_by_account_id != account_id:
			raise HTTPException(status_code=403, detail="Only the person who added this class can edit it")
		name = university.strip()
		university_record = self.university_ops.getUniversityByName(name)
		if university_record is None:
			raise HTTPException(status_code=400, detail="University does not exist")

		for existing in self.course_ops.getCourses(code, university_record):
			if existing.id != course_id and existing.code == code:
				raise HTTPException(
					status_code=400, detail="Course code already exists at this university"
				)

		self.course_ops.updateCourseDetails(course, code, university_record, class_name)
		return True

	def create_reviews(
		self,
		course_id: int,
		account_id: int,
		grade_received: str,
		semester_taken: str,
		year_taken: str,
		textbook_required: bool,
		attendance_required: bool,
		professor_id: int,
		rating: float,
		comment: str
	):
		course = self.course_ops.getCourseByID(course_id)

		if course is None:
			raise HTTPException(
				status_code=400,
				detail="Course does not exist",
			)

		account = self.account_ops.getAccountByID(account_id)

		if account is None:
			raise HTTPException(
				status_code=400,
				detail="Account does not exist",
			)

		with Session(engine) as session:
			professor = session.get(Professor, professor_id)

		if professor is None:
			raise HTTPException(
				status_code=400,
				detail="Professor does not exist",
			)

		if not grade_received or not grade_received.strip():
			raise HTTPException(
				status_code=400,
				detail="Grade is required",
			)

		if not semester_taken or not semester_taken.strip():
			raise HTTPException(
				status_code=400,
				detail="Semester is required",
			)

		if not year_taken or not year_taken.strip():
			raise HTTPException(
				status_code=400,
				detail="Year is required",
			)

		if rating < 0 or rating > 5:
			raise HTTPException(
				status_code=400,
				detail="Rating must be between 0.0 and 5.0",
			)

		if not comment or len(comment) > 500:
			raise HTTPException(
				status_code=400,
				detail="Comment must be between 1 and 500 characters",
			)

		if not isinstance(textbook_required, bool):
			raise HTTPException(
				status_code=400,
				detail="Textbook required must be true or false",
			)

		if not isinstance(attendance_required, bool):
			raise HTTPException(
				status_code=400,
				detail="Attendance required must be true or false",
			)

		review_id = self.review_ops.create_review(
			course,
			account,
			grade_received,
			semester_taken,
			year_taken,
			textbook_required,
			attendance_required,
			professor,
			rating,
			comment
		)
		# Include the new review in the class's rating (load the class again; saving the review detaches it)
		self.course_ops.updateCourseRatingBasedOnReviews(self.course_ops.getCourseByID(course_id))
		return review_id

	def get_reviews(
		self,
		course_id: int,
		grade: str = None,
		semester: str = None,
		year: str = None,
		textbook: bool = None,
		attendance: bool = None,
		professor: str = None,
		rating: float = None
	):
		course = self.course_ops.getCourseByID(course_id)

		if course is None:
			raise HTTPException(
				status_code=400,
				detail="Course does not exist",
			)

		if grade is not None and not grade.strip():
			raise HTTPException(
				status_code=400,
				detail="Grade cannot be empty",
			)

		if semester is not None and not semester.strip():
			raise HTTPException(
				status_code=400,
				detail="Semester cannot be empty",
			)

		if year is not None and not year.strip():
			raise HTTPException(
				status_code=400,
				detail="Year cannot be empty",
			)

		# Rating is a minimum score, so anything outside 0-5 can't match a review (use case 9)
		if rating is not None and (rating < 0 or rating > 5):
			return []

		filters = dict(
			course_id=course_id,
			grade_received=grade,
			semester_taken=semester,
			year_taken=year,
			textbook_required=textbook,
			attendance_required=attendance,
		)

		# Professor is given by name; look them up at this course's university (use case 10)
		if professor is not None:
			if not professor.strip():
				return []
			university = self.university_ops.getUniversityById(course.university_id)
			professors = self.professor_ops.getProfessors(professor.strip(), university)
			reviews = []
			for p in professors:
				reviews.extend(self.review_ops.get_reviews(professor_id=p.id, **filters))
		else:
			reviews = list(self.review_ops.get_reviews(**filters))

		if rating is not None:
			reviews = [r for r in reviews if r.rating >= rating]

		return reviews

	def get_reviews_ordered_by_likes(self, course_id: int):
		course = self.course_ops.getCourseByID(course_id)

		if course is None:
			raise HTTPException(
				status_code=400,
				detail="Course does not exist",
			)

		return self.review_ops.get_reviews_ordered_by_likes(course_id)
