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

	def logout(self, username):
		# No validation necessary, remove client access to the account if it has access
		if username in self.logged_in_accounts:
			self.logged_in_accounts.remove(username)
			return True
		return False

	def update_class_review(self, review_id: int, rating: float, comment: str):
		self.service.update_class_review(review_id, rating, comment)

	def delete_review(self, review_id: int):
		self.service.delete_review(review_id)

	def create_course(self, code: str, university: str):
		return self.service.create_course(code, university)

	def add_course_to_favorite_list(self, account_id: int, course_id: int):
		self.service.add_course_to_favorite_list(account_id, course_id)

	def get_favorite_courses(self, account_id: int):
		return self.service.get_favorite_courses(account_id)
