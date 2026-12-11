import { useState } from "react";
import { GraduationCap, Lock, Mail, User } from "lucide-react";

import { extractErrorMessage } from "../api/client";
import { authApi } from "../api/services";
import { ErrorAlert } from "../components/common/StateViews";

export default function AuthPage({ onAuthenticated }) {
  const [mode, setMode] = useState("login");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [university, setUniversity] = useState("");
  const [major, setMajor] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  const switchMode = (nextMode) => {
    setMode(nextMode);
    setError("");
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");

    if (mode === "register" && fullName.trim().length < 2) {
      setError("Please enter your full name (at least 2 characters).");
      return;
    }
    if (!email.trim()) {
      setError("Please enter your email address.");
      return;
    }
    if (mode === "register" && password.length < 6) {
      setError("Password must be at least 6 characters long.");
      return;
    }
    if (mode === "login" && !password) {
      setError("Please enter your password.");
      return;
    }

    setSubmitting(true);
    try {
      const response =
        mode === "register"
          ? await authApi.register({
              full_name: fullName.trim(),
              email: email.trim(),
              password,
              university: university.trim() || null,
              major: major.trim() || null,
            })
          : await authApi.login({
              email: email.trim(),
              password,
            });
      onAuthenticated(response.access_token, response.student);
    } catch (err) {
      setError(
        extractErrorMessage(
          err,
          mode === "register"
            ? "Registration failed. Please check your details."
            : "Login failed. Please verify your email and password."
        )
      );
    } finally {
      setSubmitting(false);
    }
  };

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

        {error && (
          <div className="mt-4">
            <ErrorAlert message={error} />
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-5 space-y-4">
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
                  type="text"
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="e.g., xyz"
                  className="theme-input w-full py-2.5 pr-3.5 pl-10 text-sm"
                />
              </div>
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
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="student@university.edu"
                className="theme-input w-full py-2.5 pr-3.5 pl-10 text-sm"
              />
            </div>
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
                type="password"
                required
                minLength={mode === "register" ? 6 : 1}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder={
                  mode === "register" ? "At least 6 characters" : "Enter your password"
                }
                className="theme-input w-full py-2.5 pr-3.5 pl-10 text-sm"
              />
            </div>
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
                  type="text"
                  value={university}
                  onChange={(e) => setUniversity(e.target.value)}
                  placeholder="e.g., FAST / NUST"
                  className="theme-input mt-1.5 w-full px-3 py-2 text-sm"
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
                  type="text"
                  value={major}
                  onChange={(e) => setMajor(e.target.value)}
                  placeholder="e.g., Software Eng."
                  className="theme-input mt-1.5 w-full px-3 py-2 text-sm"
                />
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
