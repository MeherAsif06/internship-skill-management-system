export const MIN_PASSWORD_LENGTH = 8;
export const MAX_PASSWORD_LENGTH = 128;
export const MAX_BCRYPT_BYTES = 72;

const EMAIL_STRUCTURE_RE = /^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$/;

// Keep in sync with src/backend/app/schemas/auth.py.
export const COMMON_TYPO_DOMAINS = {
  "gmail.co": "gmail.com",
  "gmail.con": "gmail.com",
  "gmail.cm": "gmail.com",
  "gmail.om": "gmail.com",
  "gmail.cim": "gmail.com",
  "gamil.com": "gmail.com",
  "gmial.com": "gmail.com",
  "gmal.com": "gmail.com",
  "gmaill.com": "gmail.com",
  "yahoo.co": "yahoo.com",
  "yahoo.con": "yahoo.com",
  "yaho.com": "yahoo.com",
  "hotmail.co": "hotmail.com",
  "hotmail.con": "hotmail.com",
  "hotmial.com": "hotmail.com",
  "outlook.co": "outlook.com",
  "outlook.con": "outlook.com",
  "outlok.com": "outlook.com",
  "icloud.co": "icloud.com",
  "icloud.con": "icloud.com",
};

function getUtf8ByteLength(value) {
  return new TextEncoder().encode(value).length;
}

export function normalizeName(value) {
  return String(value || "").trim().replace(/\s+/g, " ");
}

export function normalizeEmail(value) {
  return String(value || "").trim().toLowerCase();
}

export function validateEmail(rawEmail, { blockCommonTypos = false } = {}) {
  const email = normalizeEmail(rawEmail);
  if (!email) {
    return "Email address is required.";
  }
  if (email.length > 255 || email.includes(" ") || email.includes("..")) {
    return "Please enter a valid email address.";
  }
  if (!EMAIL_STRUCTURE_RE.test(email)) {
    return "Please enter a valid email address.";
  }

  const [localPart, domain] = email.split("@");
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
    return "Please enter a valid email address.";
  }

  if (blockCommonTypos) {
    const suggestion = COMMON_TYPO_DOMAINS[domain];
    if (suggestion) {
      return `Invalid email domain '${domain}'. Did you mean '${suggestion}'?`;
    }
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

  const emailError = validateEmail(email, { blockCommonTypos: isRegister });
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
