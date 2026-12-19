export const MIN_PASSWORD_LENGTH = 8;
export const MAX_PASSWORD_LENGTH = 128;
export const MAX_BCRYPT_BYTES = 72;

export const GMAIL_DOMAIN = "gmail.com";
export const GMAIL_ONLY_ERROR = "Only valid @gmail.com email addresses are allowed.";

const EMAIL_STRUCTURE_RE = /^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$/;

function getUtf8ByteLength(value) {
  return new TextEncoder().encode(value).length;
}

export function normalizeName(value) {
  return String(value || "").trim().replace(/\s+/g, " ");
}

export function normalizeEmail(value) {
  return String(value || "").trim().toLowerCase();
}

export function validateEmail(rawEmail, { requireGmail = true } = {}) {
  const email = normalizeEmail(rawEmail);
  const invalidMessage = requireGmail
    ? GMAIL_ONLY_ERROR
    : "Please enter a valid email address.";

  if (!email) {
    return "Email address is required.";
  }
  if (email.length > 255 || email.includes(" ") || email.includes("..")) {
    return invalidMessage;
  }
  if (!EMAIL_STRUCTURE_RE.test(email)) {
    return invalidMessage;
  }

  const parts = email.split("@");
  if (parts.length !== 2) {
    return invalidMessage;
  }

  const [localPart, domain] = parts;
  if (
    !localPart ||
    !domain ||
    localPart.startsWith(".") ||
    localPart.endsWith(".") ||
    domain.startsWith(".") ||
    domain.endsWith(".") ||
    domain.startsWith("-") ||
    domain.endsWith("-")
  ) {
    return invalidMessage;
  }

  if (requireGmail && domain !== GMAIL_DOMAIN) {
    return GMAIL_ONLY_ERROR;
  }

  return "";
}

export function validatePassword(rawPassword, { isRegister = false } = {}) {
  const password = typeof rawPassword === "string" ? rawPassword : "";
  if (!password || !password.trim()) {
    return "Password is required.";
  }
  if (!isRegister) {
    return "";
  }
  if (password.length < MIN_PASSWORD_LENGTH) {
    return `Password must be at least ${MIN_PASSWORD_LENGTH} characters long.`;
  }
  if (
    password.length > MAX_PASSWORD_LENGTH ||
    getUtf8ByteLength(password) > MAX_BCRYPT_BYTES
  ) {
    return `Password must not exceed ${MAX_BCRYPT_BYTES} bytes.`;
  }
  if (!/[A-Za-z]/.test(password) || !/\d/.test(password)) {
    return "Password must include at least one letter and one number.";
  }
  return "";
}

export function validateAuthForm({
  mode,
  fullName,
  email,
  password,
  university,
  major,
}) {
  const isRegister = mode === "register";
  const errors = {};

  if (isRegister) {
    const cleanedName = normalizeName(fullName);
    if (!cleanedName) {
      errors.full_name = "Full name is required.";
    } else if (cleanedName.length < 2) {
      errors.full_name = "Full name must be at least 2 characters.";
    } else if (cleanedName.length > 120) {
      errors.full_name = "Full name must be 120 characters or fewer.";
    }

    const cleanedUniversity = normalizeName(university);
    if (cleanedUniversity.length > 180) {
      errors.university = "University name must be 180 characters or fewer.";
    }

    const cleanedMajor = normalizeName(major);
    if (cleanedMajor.length > 120) {
      errors.major = "Major must be 120 characters or fewer.";
    }
  }

  const emailError = validateEmail(email, { requireGmail: isRegister });
  if (emailError) {
    errors.email = emailError;
  }

  const passwordError = validatePassword(password, { isRegister });
  if (passwordError) {
    errors.password = passwordError;
  }

  return errors;
}

export function extractFieldErrors(error) {
  const detail = error?.response?.data?.detail;
  if (!Array.isArray(detail)) {
    return {};
  }

  const allowedFields = new Set([
    "full_name",
    "email",
    "password",
    "university",
    "major",
  ]);
  const fieldErrors = {};

  for (const item of detail) {
    const loc = Array.isArray(item?.loc) ? item.loc : [];
    const field = loc[loc.length - 1];
    if (allowedFields.has(field) && item?.msg) {
      fieldErrors[field] = String(item.msg).replace(/^Value error,\s*/i, "");
    }
  }

  return fieldErrors;
}
