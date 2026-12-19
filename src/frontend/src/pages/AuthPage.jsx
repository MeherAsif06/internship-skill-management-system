import { useState } from "react";
import {
  CheckCircle2,
  Eye,
  EyeOff,
  GraduationCap,
  Lock,
  Mail,
  User,
} from "lucide-react";

import {
  extractErrorMessage,
  getStoredStudent,
  getStoredToken,
} from "../api/client";
import { authApi } from "../api/services";
import { ErrorAlert } from "../components/common/StateViews";
import { resolveRegistrationSession } from "../utils/authSession";
import {
  extractFieldErrors,
  normalizeEmail,
  normalizeName,
  validateAuthForm,
} from "../utils/authValidation";

function FieldError({ id, message }) {
  if (!message) return null;
  return (
    <p id={id} role="alert" className="mt-1.5 text-xs font-medium text-red-600">
      {message}
    </p>
  );
}

export default function AuthPage({ onAuthenticated, onResumeSession }) {
  const [mode, setMode] = useState("login");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [university, setUniversity] = useState("");
  const [major, setMajor] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [successMessage, setSuccessMessage] = useState("");
  const [preservedAdminSession, setPreservedAdminSession] = useState(false);
  const [fieldErrors, setFieldErrors] = useState({});

  const clearFieldError = (field) => {
    setFieldErrors((prev) => {
      if (!prev[field]) return prev;
      const next = { ...prev };
      delete next[field];
      return next;
    });
  };

  const switchMode = (nextMode) => {
    setMode(nextMode);
    setPassword("");
    setShowPassword(false);
    setError("");
    setSuccessMessage("");
    setPreservedAdminSession(false);
    setFieldErrors({});
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSuccessMessage("");
    setPreservedAdminSession(false);

    const validationErrors = validateAuthForm({
      mode,
      fullName,
      email,
      password,
      university,
      major,
    });
    if (Object.keys(validationErrors).length > 0) {
      setFieldErrors(validationErrors);
      return;
    }

    setFieldErrors({});
    setSubmitting(true);
    try {
      const cleanedEmail = normalizeEmail(email);
      const response =
        mode === "register"
          ? await authApi.register({
              full_name: normalizeName(fullName),
              email: cleanedEmail,
              password,
              university: normalizeName(university) || null,
              major: normalizeName(major) || null,
            })
          : await authApi.login({
              email: cleanedEmail,
              password,
            });
      setPassword("");
      setShowPassword(false);

      if (mode === "register") {
        const sessionPlan = resolveRegistrationSession({
          existingToken: getStoredToken(),
          existingUser: getStoredStudent(),
          newToken: response.access_token,
          newUser: response.student,
        });

        if (sessionPlan.preserveExisting) {
          setFullName("");
          setEmail("");
          setUniversity("");
          setMajor("");
          setFieldErrors({});
          setSuccessMessage(sessionPlan.message);
          setPreservedAdminSession(true);
          return;
        }

        const result = onAuthenticated(response.access_token, response.student, {
          source: "register",
        });
        if (result?.preservedAdmin) {
          setFullName("");
          setEmail("");
          setUniversity("");
          setMajor("");
          setFieldErrors({});
          setSuccessMessage(
            `Student account created successfully for ${response.student.full_name} (${response.student.email}). Your existing admin session was preserved.`
          );
          setPreservedAdminSession(true);
        }
        return;
      }

      onAuthenticated(response.access_token, response.student, {
        source: "login",
      });
    } catch (err) {
      const serverFieldErrors = extractFieldErrors(err);
      if (Object.keys(serverFieldErrors).length > 0) {
        setFieldErrors(serverFieldErrors);
        return;
      }

      const statusCode = err?.response?.status;
      if (mode === "register" && statusCode === 409) {
        setFieldErrors({
          email:
            err.response?.data?.detail ||
            "An account with this email already exists. Please sign in instead.",
        });
        return;
      }

      setError(
        extractErrorMessage(
          err,
          mode === "register"
            ? "Registration failed. Please check your details."
            : "Invalid email or password."
        )
      );
    } finally {
      setSubmitting(false);
    }
  };

  const inputErrorClass = (field) =>
    fieldErrors[field] ? "border-red-500 focus:border-red-500 focus:ring-red-200" : "";

  return (
    <div className="flex min-h-screen items-center justify-center bg-surface px-4 py-10">
      <div className="w-full max-w-md rounded-2xl border border-line bg-white p-8 shadow-sm">
        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-brand text-white shadow-xs">
            <GraduationCap className="h-6 w-6" />
          </div>
          <div>
            <h1 className="text-lg font-bold tracking-tight text-charcoal">
              SkillBridge
            </h1>
            <p className="text-xs font-medium text-muted">
              Internship &amp; Skill Management System
            </p>
          </div>
        </div>

        {/* Mode Tabs */}
        <div className="mt-6 grid grid-cols-2 gap-1 rounded-xl border border-line bg-surface p-1">
          <button
            type="button"
            onClick={() => switchMode("login")}
            className={`rounded-lg py-2 text-xs font-semibold transition-colors ${
              mode === "login"
                ? "bg-charcoal text-white shadow-xs"
                : "text-charcoal hover:bg-lavender/70"
            }`}
          >
            Sign In
          </button>
          <button
            type="button"
            onClick={() => switchMode("register")}
            className={`rounded-lg py-2 text-xs font-semibold transition-colors ${
              mode === "register"
                ? "bg-charcoal text-white shadow-xs"
                : "text-charcoal hover:bg-lavender/70"
            }`}
          >
            Create Account
          </button>
        </div>

        <div className="mt-5">
          <h2 className="text-xl font-bold text-charcoal">
            {mode === "login" ? "Welcome back" : "Create your student account"}
          </h2>
          <p className="mt-1 text-sm text-muted">
            {mode === "login"
              ? "Sign in to access your personal skills, internships, and applications."
              : "Register to manage your skills and track internship applications."}
          </p>
        </div>

        {successMessage && (
          <div
            role="status"
            className="mt-4 rounded-xl border border-[#A6D3B7] bg-[#E9F4EE] px-4 py-3 text-sm text-[#1D5432]"
          >
            <div className="flex items-start gap-2.5">
              <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
              <div className="space-y-2">
                <p className="font-medium">{successMessage}</p>
                {preservedAdminSession && onResumeSession && (
                  <button
                    type="button"
                    onClick={onResumeSession}
                    className="inline-flex items-center rounded-lg bg-[#1D5432] px-3 py-1.5 text-xs font-semibold text-white transition-colors hover:bg-[#174328]"
                  >
                    Return to Admin Dashboard
                  </button>
                )}
              </div>
            </div>
          </div>
        )}

        {error && (
          <div className="mt-4">
            <ErrorAlert message={error} />
          </div>
        )}

        <form
          key={mode}
          onSubmit={handleSubmit}
          noValidate
          autoComplete="off"
          className="mt-5 space-y-4"
        >
          {mode === "register" && (
            <div>
              <label
                htmlFor="auth-full-name"
                className="block text-xs font-semibold tracking-wide text-charcoal uppercase"
              >
                Full Name
              </label>
              <div className="relative mt-1.5">
                <User className="pointer-events-none absolute top-1/2 left-3.5 h-4 w-4 -translate-y-1/2 text-muted" />
                <input
                  id="auth-full-name"
                  name="full_name"
                  type="text"
                  autoComplete="name"
                  value={fullName}
                  onChange={(e) => {
                    setFullName(e.target.value);
                    clearFieldError("full_name");
                  }}
                  aria-invalid={Boolean(fieldErrors.full_name)}
                  aria-describedby={
                    fieldErrors.full_name ? "auth-full-name-error" : undefined
                  }
                  placeholder="Enter your full name"
                  className={`theme-input w-full py-2.5 pr-3.5 pl-10 text-sm ${inputErrorClass(
                    "full_name"
                  )}`}
                />
              </div>
              <FieldError id="auth-full-name-error" message={fieldErrors.full_name} />
            </div>
          )}

          <div>
            <label
              htmlFor="auth-email"
              className="block text-xs font-semibold tracking-wide text-charcoal uppercase"
            >
              Email Address
            </label>
            <div className="relative mt-1.5">
              <Mail className="pointer-events-none absolute top-1/2 left-3.5 h-4 w-4 -translate-y-1/2 text-muted" />
              <input
                id="auth-email"
                name="email"
                type="email"
                autoComplete="email"
                value={email}
                onChange={(e) => {
                  setEmail(e.target.value);
                  clearFieldError("email");
                }}
                aria-invalid={Boolean(fieldErrors.email)}
                aria-describedby={
                  fieldErrors.email
                    ? "auth-email-error"
                    : mode === "register"
                    ? "auth-email-hint"
                    : undefined
                }
                placeholder={
                  mode === "register" ? "student@gmail.com" : "you@gmail.com"
                }
                className={`theme-input w-full py-2.5 pr-3.5 pl-10 text-sm ${inputErrorClass(
                  "email"
                )}`}
              />
            </div>
            {mode === "register" && !fieldErrors.email && (
              <p id="auth-email-hint" className="mt-1.5 text-xs text-muted">
                Only valid @gmail.com email addresses are allowed for student registration.
              </p>
            )}
            <FieldError id="auth-email-error" message={fieldErrors.email} />
          </div>

          <div>
            <label
              htmlFor="auth-password"
              className="block text-xs font-semibold tracking-wide text-charcoal uppercase"
            >
              Password
            </label>
            <div className="relative mt-1.5">
              <Lock className="pointer-events-none absolute top-1/2 left-3.5 h-4 w-4 -translate-y-1/2 text-muted" />
              <input
                id="auth-password"
                name="password"
                type={showPassword ? "text" : "password"}
                autoComplete={
                  mode === "register" ? "new-password" : "current-password"
                }
                value={password}
                onChange={(e) => {
                  setPassword(e.target.value);
                  clearFieldError("password");
                }}
                aria-invalid={Boolean(fieldErrors.password)}
                aria-describedby={
                  fieldErrors.password
                    ? "auth-password-error"
                    : mode === "register"
                    ? "auth-password-hint"
                    : undefined
                }
                placeholder={
                  mode === "register"
                    ? "At least 8 characters"
                    : "Enter your password"
                }
                className={`theme-input w-full py-2.5 pr-10 pl-10 text-sm ${inputErrorClass(
                  "password"
                )}`}
              />
              <button
                type="button"
                onClick={() => setShowPassword((prev) => !prev)}
                aria-label={showPassword ? "Hide password" : "Show password"}
                aria-pressed={showPassword}
                className="absolute top-1/2 right-2.5 -translate-y-1/2 rounded-md p-1 text-muted transition-colors hover:text-charcoal"
              >
                {showPassword ? (
                  <EyeOff className="h-4 w-4" />
                ) : (
                  <Eye className="h-4 w-4" />
                )}
              </button>
            </div>
            {mode === "register" && !fieldErrors.password && (
              <p id="auth-password-hint" className="mt-1.5 text-xs text-muted">
                Use at least 8 characters with at least one letter and one number.
              </p>
            )}
            <FieldError id="auth-password-error" message={fieldErrors.password} />
          </div>

          {mode === "register" && (
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <div>
                <label
                  htmlFor="auth-university"
                  className="block text-xs font-semibold tracking-wide text-charcoal uppercase"
                >
                  University (Optional)
                </label>
                <input
                  id="auth-university"
                  name="university"
                  type="text"
                  autoComplete="organization"
                  value={university}
                  onChange={(e) => {
                    setUniversity(e.target.value);
                    clearFieldError("university");
                  }}
                  aria-invalid={Boolean(fieldErrors.university)}
                  aria-describedby={
                    fieldErrors.university ? "auth-university-error" : undefined
                  }
                  placeholder="e.g., FAST / NUST"
                  className={`theme-input mt-1.5 w-full px-3 py-2 text-sm ${inputErrorClass(
                    "university"
                  )}`}
                />
                <FieldError
                  id="auth-university-error"
                  message={fieldErrors.university}
                />
              </div>
              <div>
                <label
                  htmlFor="auth-major"
                  className="block text-xs font-semibold tracking-wide text-charcoal uppercase"
                >
                  Major (Optional)
                </label>
                <input
                  id="auth-major"
                  name="major"
                  type="text"
                  autoComplete="off"
                  value={major}
                  onChange={(e) => {
                    setMajor(e.target.value);
                    clearFieldError("major");
                  }}
                  aria-invalid={Boolean(fieldErrors.major)}
                  aria-describedby={
                    fieldErrors.major ? "auth-major-error" : undefined
                  }
                  placeholder="e.g., Software Eng."
                  className={`theme-input mt-1.5 w-full px-3 py-2 text-sm ${inputErrorClass(
                    "major"
                  )}`}
                />
                <FieldError id="auth-major-error" message={fieldErrors.major} />
              </div>
            </div>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="btn-theme-primary w-full px-4 py-2.5 text-sm shadow-xs"
          >
            {submitting
              ? mode === "login"
                ? "Signing in..."
                : "Creating account..."
              : mode === "login"
              ? "Sign In"
              : "Create Student Account"}
          </button>
        </form>
      </div>
    </div>
  );
}
