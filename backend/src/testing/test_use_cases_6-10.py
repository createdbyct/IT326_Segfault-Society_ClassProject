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

#test data uses a code that real data shouldn't have
TEST_CODE = "TEST326"



#helpers

#calls get_reviews with every filter turned off except the ones passed in
#if the Controller's parameter names are different, this is the only place to change
def get_filtered_reviews(course_id, professor=None, rating=None):
	return controller.get_reviews(
		course_id=course_id,
		grade=None,
		semester=None,
		year=None,
		textbook=None,
		attendance=None,
		professor=professor,
		rating=rating,
	)

#creates two universities, each with a TEST326 course, two professors at uni_a,
#and three reviews on uni_a's course:
#	review_1: professor_1, rating 5.0
#	review_2: professor_1, rating 2.0
#	review_3: professor_2, rating 4.0
#returns a dict of the ids so tests can check results and clean up
def create_test_data():
	uni_a = University(name="test university a")
	uni_b = University(name="test university b")
	course_a = Course(code=TEST_CODE, university=uni_a, rating=3.7)
	course_b = Course(code=TEST_CODE, university=uni_b, rating=3.0)
	professor_1 = Professor(name="test professor one", university=uni_a)
	professor_2 = Professor(name="test professor two", university=uni_a)
	account_1 = Account("test_account1", "Password1!", "test1@test.com")
	account_2 = Account("test_account2", "Password1!", "test2@test.com")
	account_3 = Account("test_account3", "Password1!", "test3@test.com")
	details_1 = ReviewDetails(class_reviewed=course_a, created_by_account=account_1, grade_received="A", semester_taken="Fall", year_taken="2026", textbook_required=True, attendance_required=True, professor=professor_1)
	details_2 = ReviewDetails(class_reviewed=course_a, created_by_account=account_2, grade_received="C", semester_taken="Spring", year_taken="2026", textbook_required=False, attendance_required=True, professor=professor_1)
	details_3 = ReviewDetails(class_reviewed=course_a, created_by_account=account_3, grade_received="B", semester_taken="Fall", year_taken="2025", textbook_required=False, attendance_required=False, professor=professor_2)
	review_1 = Review(review_details=details_1, rating=5.0, comment="test review one")
	review_2 = Review(review_details=details_2, rating=2.0, comment="test review two")
	review_3 = Review(review_details=details_3, rating=4.0, comment="test review three")
	with Session(engine) as session:
		for row in [uni_a, uni_b, course_a, course_b, professor_1, professor_2, account_1, account_2, account_3, details_1, details_2, details_3, review_1, review_2, review_3]:
			session.add(row)
		session.commit()
		for row in [uni_a, uni_b, course_a, course_b, professor_1, professor_2, account_1, account_2, account_3, details_1, details_2, details_3, review_1, review_2, review_3]:
			session.refresh(row)
		ids = {
			"uni_a": uni_a.id,
			"uni_b": uni_b.id,
			"course_a": course_a.id,
			"course_b": course_b.id,
			"professors": [professor_1.id, professor_2.id],
			"accounts": [account_1.id, account_2.id, account_3.id],
			"review_details": [details_1.id, details_2.id, details_3.id],
			"reviews": [review_1.id, review_2.id, review_3.id],
		}
	return ids

#deletes everything create_test_data made, children first
def delete_test_data(ids):
	with Session(engine) as session:
		for model, id_list in [(Review, ids["reviews"]), (ReviewDetails, ids["review_details"])]:
			for row_id in id_list:
				row = session.get(model, row_id)
				if row is not None:
					session.delete(row)
		session.commit()
		for model, id_list in [(Account, ids["accounts"]), (Professor, ids["professors"]), (Course, [ids["course_a"], ids["course_b"]]), (University, [ids["uni_a"], ids["uni_b"]])]:
			for row_id in id_list:
				row = session.get(model, row_id)
				if row is not None:
					session.delete(row)
		session.commit()

#an "empty" result can come back as either None or []
def is_empty(results):
	return results is None or len(results) == 0



#Use Case 6: search classes by code (get_courses)

#all inputs valid
def test_get_courses_by_code_for_valid_code():
	#setup
	ids = create_test_data()
	try:
		#test method
		results = controller.get_courses(TEST_CODE, None)
		#make sure the courses at both universities were found
		result_ids = [c.id for c in results]
		if ids["course_a"] not in result_ids or ids["course_b"] not in result_ids:
			assert False
		#make sure every result has the code that was searched for
		for c in results:
			if c.code != TEST_CODE:
				assert False
	finally:
		#cleanup
		delete_test_data(ids)

#no class has that code
def test_get_courses_by_code_for_no_matches():
	#test method
	results = controller.get_courses("NOTACLASS999", None)
	if not is_empty(results):
		assert False

#empty code
def test_get_courses_by_code_for_invalid_code():
	#test method
	results = controller.get_courses("", None)
	if not is_empty(results):
		assert False



#Use Case 7: filter class search results by university (get_courses)

#all inputs valid
def test_get_courses_by_university_for_valid_inputs():
	#setup
	ids = create_test_data()
	try:
		#test method
		results = controller.get_courses(TEST_CODE, "test university a")
		#make sure only the course at university a was returned
		result_ids = [c.id for c in results]
		if result_ids != [ids["course_a"]]:
			assert False
	finally:
		#cleanup
		delete_test_data(ids)

#there is no university with that name
def test_get_courses_by_university_for_invalid_university():
	#setup
	ids = create_test_data()
	try:
		#test method
		results = controller.get_courses(TEST_CODE, "not a real university")
		if not is_empty(results):
			assert False
	finally:
		#cleanup
		delete_test_data(ids)

#the university exists but doesn't offer that class
def test_get_courses_by_university_for_class_not_at_university():
	#setup
	ids = create_test_data()
	try:
		#test method
		results = controller.get_courses("NOTACLASS999", "test university a")
		if not is_empty(results):
			assert False
	finally:
		#cleanup
		delete_test_data(ids)



#Use Case 8: retrieve class (get_course)

#all inputs valid
def test_get_course_for_valid_id():
	#setup
	ids = create_test_data()
	try:
		#test method
		c = controller.get_course(ids["course_a"])
		#make sure the right course was returned
		if c is None:
			assert False
		if c.id != ids["course_a"]:
			assert False
		if c.code != TEST_CODE:
			assert False
	finally:
		#cleanup
		delete_test_data(ids)

#there is no class with that id
def test_get_course_for_nonexistent_id():
	#setup
	ids = create_test_data()
	missing_id = max(ids["course_a"], ids["course_b"]) + 1000
	try:
		#test method
		c = controller.get_course(missing_id)
		if c is not None:
			assert False
	finally:
		#cleanup
		delete_test_data(ids)

#invalid id
def test_get_course_for_invalid_id():
	#test method
	c = controller.get_course(-1)
	if c is not None:
		assert False



#Use Case 9: filter class reviews by rating (get_reviews)

#all inputs valid, rating is treated as a minimum
def test_get_reviews_by_rating_for_valid_inputs():
	#setup
	ids = create_test_data()
	try:
		#test method
		results = get_filtered_reviews(ids["course_a"], rating=4.0)
		#make sure only the 5.0 and 4.0 reviews were returned
		result_ids = sorted([r.id for r in results])
		if result_ids != sorted([ids["reviews"][0], ids["reviews"][2]]):
			assert False
	finally:
		#cleanup
		delete_test_data(ids)

#no review is rated that high
def test_get_reviews_by_rating_for_no_matches():
	#setup
	ids = create_test_data()
	try:
		#test method
		results = get_filtered_reviews(ids["course_a"], rating=5.0)
		#only review_1 is 5.0, so a 5.0 minimum should return just that one
		result_ids = [r.id for r in results]
		if result_ids != [ids["reviews"][0]]:
			assert False
		#a course with no reviews returns nothing
		results = get_filtered_reviews(ids["course_b"], rating=1.0)
		if not is_empty(results):
			assert False
	finally:
		#cleanup
		delete_test_data(ids)

#rating outside the allowed range
def test_get_reviews_by_rating_for_invalid_rating():
	#setup
	ids = create_test_data()
	try:
		#test method
		results = get_filtered_reviews(ids["course_a"], rating=6.0)
		if not is_empty(results):
			assert False
		results = get_filtered_reviews(ids["course_a"], rating=-1.0)
		if not is_empty(results):
			assert False
	finally:
		#cleanup
		delete_test_data(ids)



#Use Case 10: filter class reviews by professor (get_reviews)

#all inputs valid
def test_get_reviews_by_professor_for_valid_inputs():
	#setup
	ids = create_test_data()
	try:
		#test method
		results = get_filtered_reviews(ids["course_a"], professor="test professor one")
		#make sure only professor one's two reviews were returned
		result_ids = sorted([r.id for r in results])
		if result_ids != sorted([ids["reviews"][0], ids["reviews"][1]]):
			assert False
	finally:
		#cleanup
		delete_test_data(ids)

#there is no professor with that name
def test_get_reviews_by_professor_for_invalid_professor():
	#setup
	ids = create_test_data()
	try:
		#test method
		results = get_filtered_reviews(ids["course_a"], professor="not a real professor")
		if not is_empty(results):
			assert False
	finally:
		#cleanup
		delete_test_data(ids)

#the professor exists but has no reviews for that class
def test_get_reviews_by_professor_for_professor_with_no_reviews():
	#setup
	ids = create_test_data()
	try:
		#test method
		#course_b is at university b, and professor one has no reviews there
		results = get_filtered_reviews(ids["course_b"], professor="test professor one")
		if not is_empty(results):
			assert False
	finally:
		#cleanup
		delete_test_data(ids)

#empty professor name
def test_get_reviews_by_professor_for_empty_professor():
	#setup
	ids = create_test_data()
	try:
		#test method
		results = get_filtered_reviews(ids["course_a"], professor="")
		if not is_empty(results):
			assert False
	finally:
		#cleanup
		delete_test_data(ids)
