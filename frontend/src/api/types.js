// Data shapes the pages use (JSDoc only — no runtime code).
// src/api/index.js builds these from the backend's JSON (the to*() helpers there).

/**
 * @typedef {Object} ClassSummary
 * @property {number} id
 * @property {string} code            "IT326"
 * @property {string} name            "Software Engineering"
 * @property {number} rating          0–5 average from the backend (0 until someone reviews it)
 * @property {number} reviewCount
 * @property {number|null} score      rating, or null when there are no reviews (shown as "Not enough scores yet")
 * @property {number} universityId
 * @property {string} university      the university's name
 * @property {number|null} createdBy  the account that added the class (only it can edit or delete it)
 */

/**
 * @typedef {Object} Review
 * @property {number} id
 * @property {number} classId
 * @property {number} accountId       the author; compare with the signed-in user's id to show Edit / Delete
 * @property {number} professorId
 * @property {number} score           0–5
 * @property {string} text
 * @property {string} grade           "A"
 * @property {string} semester        "Fall"
 * @property {string} year            "2026"
 * @property {string} term            "Fall 2026"
 * @property {boolean} textbookRequired
 * @property {boolean} attendanceRequired
 * @property {number} likes
 * @property {number} dislikes
 * @property {boolean} likedByMe       false when signed out
 * @property {boolean} dislikedByMe
 */

/** @typedef {{ id: number, name: string, universityId: number }} Professor */

/** @typedef {{ id: number, username: string, email: string, createdAt: string }} User  createdAt is an ISO date */

export {};
