// Your JavaScript code can go here.
// Helpers shared by the calculation pages (loaded in layout.html).

const OPERATION_TYPES = ['addition', 'subtraction', 'multiplication', 'division'];

/**
 * Validate a calculation before it is sent to the API.
 *
 * Every comma-separated entry must be a number. Number() is used instead of
 * parseFloat() because parseFloat('5abc') returns 5 and would hide the typo.
 *
 * Returns { inputs, error }, where error is null if the calculation is valid.
 */
function validateCalculation(type, inputsText) {
  const invalid = (error) => ({ inputs: [], error });

  if (!OPERATION_TYPES.includes(type)) {
    return invalid('Please choose a valid operation type.');
  }

  const entries = inputsText.split(',').map((entry) => entry.trim());
  if (entries.filter((entry) => entry !== '').length < 2) {
    return invalid('Please enter at least two numbers, separated by commas.');
  }

  const inputs = [];
  for (const entry of entries) {
    if (entry === '') {
      return invalid('Please remove the extra comma.');
    }
    const number = Number(entry);
    if (!Number.isFinite(number)) {
      return invalid(`"${entry}" is not a valid number.`);
    }
    inputs.push(number);
  }

  if (type === 'division' && inputs.slice(1).includes(0)) {
    return invalid('Cannot divide by zero.');
  }

  return { inputs, error: null };
}

/**
 * Get a readable message from an API error response.
 *
 * FastAPI sends `detail` as a string for errors raised in the routes, but as a
 * list of objects when Pydantic rejects the request.
 */
function apiErrorMessage(data, fallback) {
  if (Array.isArray(data.detail)) {
    return data.detail.map((e) => e.msg.replace('Value error, ', '')).join('. ');
  }
  return data.detail || fallback;
}

/**
 * Parse an API timestamp. They are in UTC but have no timezone suffix, so
 * without the 'Z' the browser would read them as local time.
 */
function parseUtcDate(value) {
  return new Date(/(Z|[+-]\d\d:\d\d)$/.test(value) ? value : `${value}Z`);
}

/**
 * Validate the profile form. Returns an error message, or null if it is valid.
 */
function validateProfile({ username, email, first_name, last_name }) {
  if (username.length < 3 || username.length > 50) {
    return 'Username must be between 3 and 50 characters.';
  }
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
    return 'Please enter a valid email address.';
  }
  if (!first_name || !last_name) {
    return 'Please enter your first and last name.';
  }
  return null;
}

/**
 * Validate the password form. Returns an error message, or null if it is valid.
 * The rules match check_password_strength() in app/schemas/user.py.
 */
function validatePasswordChange({ current_password, new_password, confirm_new_password }) {
  if (!current_password) {
    return 'Please enter your current password.';
  }
  if (new_password.length < 8) {
    return 'New password must be at least 8 characters long.';
  }
  if (!/[A-Z]/.test(new_password) || !/[a-z]/.test(new_password) || !/[0-9]/.test(new_password)) {
    return 'New password must contain an uppercase letter, a lowercase letter and a number.';
  }
  if (!/[!@#$%^&*()_+\-=[\]{}|;:,.<>?]/.test(new_password)) {
    return 'New password must contain a special character, such as ! or #.';
  }
  if (new_password !== confirm_new_password) {
    return 'New passwords do not match.';
  }
  if (new_password === current_password) {
    return 'New password must be different from your current password.';
  }
  return null;
}