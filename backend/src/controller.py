from src.service import Service

class Controller():
	def __init__(self):
		self.service = Service()
	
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

	def update_favorite_class(self, account_id: int, course_ids: list[int]) -> bool:
		return self.service.update_favorite_class(account_id, course_ids)

	def remove_course_from_favorite_list(self, account_id: int, course_id: int) -> bool:
		return self.service.remove_course_from_favorite_list(account_id, course_id)

	def like_review(self, account_id: int, review_id: int) -> bool:
		return self.service.like_review(account_id, review_id)

	def dislike_review(self, account_id: int, review_id: int) -> bool:
		return self.service.dislike_review(account_id, review_id)

	def get_top_rated_classes(self):
		return self.service.get_top_rated_classes()

	def get_bottom_rated_classes(self):
		return self.service.get_bottom_rated_classes()

	def delete_class(self, course_id: int) -> bool:
		return self.service.delete_class(course_id)

	def update_class(self, course_id: int, code: str, university: str) -> bool:
		return self.service.update_class(course_id, code, university)