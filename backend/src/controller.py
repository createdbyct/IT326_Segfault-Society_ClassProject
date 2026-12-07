from src.service import Service

class Controller():
	def __init__(self):
		self.service = Service()
		self.logged_in_accounts = set() # usernames of the accounts the client currently has access to

	def create_new_account(self, username: str, password: str, email: str):
		# Pass raw parameters to service
		return self.service.create_new_account(username, password, email)

	def delete_account(self, username: str, password: str):
		# Pass raw parameters to service
		success = self.service.delete_account(username, password)
		# A deleted account can't stay logged in
		if success:
			self.logged_in_accounts.discard(username)
		return success

	def update_account(self, username: str, old_password: str, new_password: str, email: str):
		# Pass raw parameters to service
		return self.service.update_account(username, old_password, new_password, email)

	def login(self, username: str, password: str):
		# Pass raw parameters to service
		success = self.service.login(username, password)
		# Grant client access to the account if successful
		if success:
			self.logged_in_accounts.add(username)
		return success

	# Find an account by username (used to get the signed-in user's id and details)
	def get_account(self, username: str):
		return self.service.get_account(username)

	def logout(self, username):
		# No validation necessary, remove client access to the account if it has access
		if username in self.logged_in_accounts:
			self.logged_in_accounts.remove(username)
			return True
		return False

	def update_class_review(self, review_id: int, account_id: int, rating: float, comment: str):
		return self.service.update_class_review(review_id, account_id, rating, comment)

	def delete_review(self, review_id: int, account_id: int):
		return self.service.delete_review(review_id, account_id)

	def get_reviews(self, course_id: int, grade: str = None, semester: str = None, year: str = None,
			textbook: bool = None, attendance: bool = None, professor: str = None, rating: float = None):
		return self.service.get_reviews(course_id, grade, semester, year, textbook, attendance, professor, rating)

	def get_courses(self, code: str, university: str = None):
		return self.service.get_courses(code, university)

	def get_course(self, course_id: int):
		return self.service.get_course(course_id)

	def get_professors(self, name: str, university: str = None):
		return self.service.get_professors(name, university)


	def create_course(self, code: str, name: str, university: str, account_id: int):
		return self.service.create_course(code, name, university, account_id)

	def add_course_to_favorite_list(self, account_id: int, course_id: int):
		return self.service.add_course_to_favorite_list(account_id, course_id)

	def get_favorite_courses(self, account_id: int):
		return self.service.get_favorite_courses(account_id)

	def get_created_reviews(self, account_id: int):
		return self.service.get_created_reviews(account_id)

	def update_favorite_class(self, account_id: int, course_ids: list[int]) -> bool:
		return self.service.update_favorite_class(account_id, course_ids)

	def remove_course_from_favorite_list(self, account_id: int, course_id: int) -> bool:
		return self.service.remove_course_from_favorite_list(account_id, course_id)

	def like_review(self, account_id: int, review_id: int) -> bool:
		return self.service.like_review(account_id, review_id)

	def dislike_review(self, account_id: int, review_id: int) -> bool:
		return self.service.dislike_review(account_id, review_id)

	def remove_like_review(self, account_id: int, review_id: int) -> bool:
		return self.service.remove_like_review(account_id, review_id)

	def remove_dislike_review(self, account_id: int, review_id: int) -> bool:
		return self.service.remove_dislike_review(account_id, review_id)

	def create_university(self, name: str) -> int:
		return self.service.create_university(name)

	def create_professor(self, name: str, university: str) -> int:
		return self.service.create_professor(name, university)

	def get_top_rated_classes(self):
		return self.service.get_top_rated_classes()

	def get_bottom_rated_classes(self):
		return self.service.get_bottom_rated_classes()

	def delete_class(self, course_id: int, account_id: int) -> bool:
		return self.service.delete_class(course_id, account_id)

	def update_class(self, course_id: int, code: str, name: str, university: str, account_id: int) -> bool:
		return self.service.update_class(course_id, code, name, university, account_id)

	# Create a class review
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
		return self.service.create_reviews(
			course_id,
			account_id,
			grade_received,
			semester_taken,
			year_taken,
			textbook_required,
			attendance_required,
			professor_id,
			rating,
			comment
		)

	# Sort class reviews by likes
	def get_reviews_ordered_by_likes(self, course_id: int):
		return self.service.get_reviews_ordered_by_likes(course_id)
