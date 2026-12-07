// The same rules the backend checks (backend/src/service.py), so mistakes show up before submitting.
export const USERNAME = /^[a-zA-Z0-9](?:[a-zA-Z0-9_-]{1,18}[a-zA-Z0-9])?$/;
export const PASSWORD = /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&#])[A-Za-z\d@$!%*?&#]{8,}$/;
export const EMAIL = /^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$/;
export const USERNAME_HINT = '3–20 letters, numbers, - or _, starting and ending with a letter or number.';
export const PASSWORD_HINT = '8+ characters with an uppercase letter, a lowercase letter, a number and one of @$!%*?&#.';
export const COMMENT_MAX = 500;   // the backend's limit for a review comment
