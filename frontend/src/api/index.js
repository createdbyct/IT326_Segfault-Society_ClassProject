// Every backend route the frontend uses, one function each. Each route goes through the
// backend's Controller (backend/src/routes.py). The backend sends snake_case JSON; the to*()
// helpers below turn it into the camelCase objects the pages use (shapes in ./types.js).
import { get, post, patch, put, del, token } from './client.js';

/** A class from the backend. score is null until someone has reviewed it ("Not enough scores yet"). */
export const toClass = (c) => ({
  id: c.id,
  code: c.code,
  name: c.name,
  rating: c.rating,
  reviewCount: c.review_count,
  score: c.review_count > 0 ? c.rating : null,
  universityId: c.university_id,
  university: c.university,
  createdBy: c.created_by_account_id,   // the account that added it; only it can edit or delete the class
});

/** "12 reviews" / "1 review" */
export const reviewsLabel = (n) => `${n} review${n === 1 ? '' : 's'}`;

/** A review from the backend. */
export const toReview = (r) => ({
  id: r.id,
  classId: r.course_id,
  accountId: r.account_id,
  professorId: r.professor_id,
  score: r.rating,
  text: r.comment,
  grade: r.grade_received,
  semester: r.semester_taken,
  year: r.year_taken,
  term: [r.semester_taken, r.year_taken].filter(Boolean).join(' '),
  textbookRequired: r.textbook_required,
  attendanceRequired: r.attendance_required,
  likes: r.likes,
  dislikes: r.dislikes,
  likedByMe: r.liked_by_me,
  dislikedByMe: r.disliked_by_me,
});

/** An account from the backend (GET /me). */
export const toUser = (a) => ({ id: a.id, username: a.username, email: a.email, createdAt: a.created_at });

export const toProfessor = (p) => ({ id: p.id, name: p.name, universityId: p.university_id });

const id = (v) => encodeURIComponent(v);

export const classes = {
  /** GET /classes?code&university → ClassSummary[]. code matches any part of the course code or name; empty returns []. */
  search: async ({ code, university } = {}) => (await get('/classes', { code, university })).map(toClass),
  /** GET /classes/:id → ClassSummary (404 if it doesn't exist) */
  get: async (classId) => toClass(await get(`/classes/${id(classId)}`)),
  /** GET /classes/:id/reviews?grade&semester&year&textbook&attendance&professor&rating → Review[]
   *  rating = minimum rating; professor = professor's name */
  reviews: async (classId, filters) => (await get(`/classes/${id(classId)}/reviews`, filters)).map(toReview),
  /** GET /classes/:id/reviews/by-likes → Review[] (most liked first) */
  reviewsByLikes: async (classId) => (await get(`/classes/${id(classId)}/reviews/by-likes`)).map(toReview),
  /** POST /classes  body: { code, name, university } → { id }   (the university has to exist already) */
  create: (body) => post('/classes', body),
  /** PUT /classes/:id  body: { code, name, university }   (only the account that added it) */
  update: (classId, body) => put(`/classes/${id(classId)}`, body),
  /** DELETE /classes/:id → 204   (only the account that added it; its reviews are deleted too) */
  remove: (classId) => del(`/classes/${id(classId)}`),
};

export const rankings = {
  /** GET /rankings/top → ClassSummary[] (up to 10 reviewed classes, highest first) */
  top: async () => (await get('/rankings/top')).map(toClass),
  /** GET /rankings/bottom → ClassSummary[] (up to 10 reviewed classes, lowest first) */
  bottom: async () => (await get('/rankings/bottom')).map(toClass),
};

export const professors = {
  /** GET /professors?name&university → Professor[] (exact name match) */
  search: async ({ name, university } = {}) => (await get('/professors', { name, university })).map(toProfessor),
  /** POST /professors  body: { name, university } → { id }   (the university has to exist) */
  create: (body) => post('/professors', body),
};

export const universities = {
  /** POST /universities  body: { name } → { id } */
  create: (body) => post('/universities', body),
};

export const reviews = {
  /** POST /classes/:id/reviews  body: { grade_received, semester_taken, year_taken, textbook_required,
   *  attendance_required, professor_id, rating, comment } → { id } */
  create: (classId, body) => post(`/classes/${id(classId)}/reviews`, body),
  /** PATCH /reviews/:id  body: { rating, comment }   (only the author can edit) */
  update: (reviewId, body) => patch(`/reviews/${id(reviewId)}`, body),
  /** DELETE /reviews/:id → 204   (only the author can delete) */
  remove: (reviewId) => del(`/reviews/${id(reviewId)}`),
  /** POST /reviews/:id/like → { liked }   (replaces a dislike) */
  like: (reviewId) => post(`/reviews/${id(reviewId)}/like`),
  /** POST /reviews/:id/dislike → { disliked }   (replaces a like) */
  dislike: (reviewId) => post(`/reviews/${id(reviewId)}/dislike`),
  /** DELETE /reviews/:id/like → 204   (undo a like) */
  unlike: (reviewId) => del(`/reviews/${id(reviewId)}/like`),
  /** DELETE /reviews/:id/dislike → 204   (undo a dislike) */
  undislike: (reviewId) => del(`/reviews/${id(reviewId)}/dislike`),
};

export const auth = {
  /** POST /auth/signup  body: { username, email, password }, then signs in (sign up doesn't return a token). */
  async signUp(body) {
    await post('/auth/signup', body);
    return auth.signIn({ username: body.username, password: body.password });
  },
  /** POST /auth/signin  body: { username, password } → { token, username }, then GET /me for the account. */
  async signIn(body) {
    const r = await post('/auth/signin', body);
    token.set(r.token);
    return auth.me();
  },
  /** POST /auth/signout → 204 */
  async signOut() { try { await post('/auth/signout'); } finally { token.set(null); } },
  /** GET /me → User   (401 when signed out) */
  me: async () => toUser(await get('/me')),
};

export const me = {
  /** PATCH /me  body: { old_password, new_password?, email? }   (at least one of new_password / email) */
  update: ({ oldPassword, newPassword, email }) => patch('/me', { old_password: oldPassword, new_password: newPassword || null, email: email || null }),
  /** DELETE /me  body: { password } → 204 */
  async remove(password) { await del('/me', { password }); token.set(null); },
  /** GET /me/reviews → Review[] you wrote, newest first, each with classCode / className / classUniversity */
  reviews: async () => (await get('/me/reviews')).map((r) => ({
    ...toReview(r), classCode: r.course.code, className: r.course.name, classUniversity: r.course.university,
  })),
  /** GET /me/favorites → ClassSummary[] */
  favorites: async () => (await get('/me/favorites')).map(toClass),
  /** PUT /me/favorites  body: { course_ids } — replaces the whole list (used to swap one class for another) */
  setFavorites: (classIds) => put('/me/favorites', { course_ids: classIds }),
  /** PUT /me/favorites/:classId */
  addFavorite: (classId) => put(`/me/favorites/${id(classId)}`),
  /** DELETE /me/favorites/:classId → 204 */
  removeFavorite: (classId) => del(`/me/favorites/${id(classId)}`),
};

export { ApiError } from './client.js';
