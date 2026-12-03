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
        self.review_ops = ReviewOps()
        self.university_ops = UniversityOps()
        self.course_ops = CourseOps()
        self.account_ops = AccountOps()

    def update_class_review(self, review_id: int, rating: float, comment: str):
        if rating < 0 or rating > 5:
            raise HTTPException(
                status_code=400,
                detail="Rating must be between 0.0 and 5.0",
            )

        if len(comment) > 500:
            raise HTTPException(
                status_code=400,
                detail="Comment must be 500 characters or less",
            )

        r = self.review_ops.get_review_by_id(review_id)

        if r is None:
            raise HTTPException(
                status_code=400,
                detail="Review does not exist",
            )

        self.review_ops.update_review(r=r, rating=rating, comment=comment)

        # Update the course rating in case the review rating changed
        r = self.review_ops.get_review_by_id(review_id)
        c = r.get_class_reviewed()
        self.course_ops.update_course_rating_based_on_reviews(c)

    def delete_review(self, review_id: int):
        r = self.review_ops.get_review_by_id(review_id)

        if r is None:
            raise HTTPException(
                status_code=400,
                detail="Review does not exist",
            )

        self.review_ops.delete_review(r)

    def create_course(self, code: str, university: str):
        if len(code) < 3 or len(code) > 10:
            raise HTTPException(
                status_code=400,
                detail="Code must be between 3 to 10 characters",
            )

        uni = self.university_ops.getUniversityByName(university)

        if uni is None:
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

    def create_review(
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
        course = self.course_ops.get_course_by_id(course_id)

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

        return self.review_ops.create_review(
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

    def get_reviews(
        self,
        course_id: int,
        grade: str = None,
        semester: str = None,
        year: str = None
    ):
        course = self.course_ops.get_course_by_id(course_id)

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

        return self.review_ops.get_reviews(
            course_id=course_id,
            grade_received=grade,
            semester_taken=semester,
            year_taken=year
        )

    def get_reviews_ordered_by_likes(self, course_id: int):
        course = self.course_ops.get_course_by_id(course_id)

        if course is None:
            raise HTTPException(
                status_code=400,
                detail="Course does not exist",
            )

        return self.review_ops.get_reviews_ordered_by_likes(course_id)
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

		# Pass the validated parameters to account_ops and return
		return self.account_ops.deleteAccount(username, password)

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

	def get_review(self, review_id: int) -> Review:
		review = self.review_ops.get_review_by_id(review_id)
		if review is None:
			raise HTTPException(status_code=400, detail="Review does not exist")
		return review

	def get_course(self, course_id: int) -> Course:
		course = self.course_ops.get_course_by_id(course_id)
		if course is None:
			raise HTTPException(status_code=400, detail="Class does not exist")
		return course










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

	def update_favorite_class(self, account_id: int, course_ids: list[int]) -> bool:
		if len(course_ids) != len(set(course_ids)):
			raise HTTPException(status_code=400, detail="Course IDs must be unique")

		account = self._get_account(account_id)
		courses = [self._get_course(course_id) for course_id in course_ids]
		return self.account_ops.replaceFavoriteCoursesForAccount(account, courses)

	def remove_course_from_favorite_list(self, account_id: int, course_id: int) -> bool:
		account = self._get_account(account_id)
		course = self._get_course(course_id)
		self.account_ops.removeFavoriteCourseFromAccount(account, course)
		return True

	def like_review(self, account_id: int, review_id: int) -> bool:
		account = self._get_account(account_id)
		review = self._get_review(review_id)
		self.account_ops.likeReviewForAccount(account, review)
		return True

	def dislike_review(self, account_id: int, review_id: int) -> bool:
		account = self._get_account(account_id)
		review = self._get_review(review_id)
		self.account_ops.dislikeReviewForAccount(account, review)
		return True

	def get_top_rated_classes(self) -> list[Course]:
		courses = self.course_ops.get_courses("", None)
		rated_courses = [course for course in courses if course.reviews]
		rated_courses.sort(key=lambda course: (-course.rating, course.id))
		return rated_courses[:10]

	def get_bottom_rated_classes(self) -> list[Course]:
		courses = self.course_ops.get_courses("", None)
		rated_courses = [course for course in courses if course.reviews]
		rated_courses.sort(key=lambda course: (course.rating, course.id))
		return rated_courses[:10]

	def delete_class(self, course_id: int) -> bool:
		course = self._get_course(course_id)
		self.course_ops.delete_course(course)
		return True

	def update_class(self, course_id: int, code: str, university: str) -> bool:
		code = code.strip()
		if not 3 <= len(code) <= 10:
			raise HTTPException(
				status_code=400, detail="Code must be between 3 to 10 characters"
			)

		course = self._get_course(course_id)
		university_record = self.university_ops.getUniversityByName(university.strip())
		if university_record is None:
			raise HTTPException(status_code=400, detail="University does not exist")

		for existing in self.course_ops.get_courses(code, university_record):
			if existing.id != course_id and existing.code == code:
				raise HTTPException(
					status_code=400, detail="Course code already exists at this university"
				)

		self.course_ops.update_course_details(course, code, university_record)
		return True

	def get_account(self, account_id: int) -> Account:
		account = self.account_ops.getAccountByID(account_id)
		if account is None:
			raise HTTPException(status_code=400, detail="Account does not exist")
		return account




