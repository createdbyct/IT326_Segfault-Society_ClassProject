// Choices for the review fields the backend stores (ReviewDetails), shared by the class page and the review form.
export const SEMESTERS = ['Fall', 'Spring', 'Summer', 'Winter'];
export const GRADES = ['A', 'B', 'C', 'D', 'F', 'Pass', 'Withdrew'];

/** The review card's small labels: grade, textbook, attendance. */
export const reviewTags = (r) => [
  r.grade ? `GRADE ${r.grade}` : null,
  r.textbookRequired ? 'TEXTBOOK REQUIRED' : 'NO TEXTBOOK',
  r.attendanceRequired ? 'ATTENDANCE REQUIRED' : 'ATTENDANCE OPTIONAL',
].filter(Boolean);
