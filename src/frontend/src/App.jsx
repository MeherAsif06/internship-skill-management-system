
import { useCallback, useEffect, useState } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";

import {
  clearStoredAuth,
  getStoredStudent,
  getStoredToken,
  registerUnauthorizedHandler,
  setStoredAuth,
} from "./api/client";
import { authApi } from "./api/services";
import { LoadingSpinner } from "./components/common/StateViews";
import AppLayout from "./components/layout/AppLayout";
import ApplicationsPage from "./pages/ApplicationsPage";
import AuthPage from "./pages/AuthPage";
import DashboardPage from "./pages/DashboardPage";
import FindInternshipsPage from "./pages/FindInternshipsPage";
import SkillsPage from "./pages/SkillsPage";

// Admin Dashboard pages
import AdminApplicationsPage from "./pages/admin/AdminApplicationsPage";
import AdminInternshipsPage from "./pages/admin/AdminInternshipsPage";
import AdminOverviewPage from "./pages/admin/AdminOverviewPage";
import AdminUsersPage from "./pages/admin/AdminUsersPage";

// Skill Gap Analysis pages
import SkillGapPage from "./pages/SkillGapPage";
import SkillGapSelectionPage from "./pages/SkillGapSelectionPage";

export default function App() {
  const [student, setStudent] = useState(() => getStoredStudent());
  const [checkingSession, setCheckingSession] = useState(() =>
    Boolean(getStoredToken())
  );

  const handleLogout = useCallback(() => {
    clearStoredAuth();
    setStudent(null);
  }, []);

  const handleAuthenticated = useCallback(
    (token, authenticatedStudent, options = {}) => {
      if (options.source === "register") {
        const existingToken = getStoredToken();
        const existingUser = getStoredStudent();
        if (existingToken && existingUser?.role === "admin") {
          return { preservedAdmin: true };
        }
      }
      setStoredAuth(token, authenticatedStudent);
      setStudent(authenticatedStudent);
      return { preservedAdmin: false };
    },
    []
  );

  const handleResumeSession = useCallback(async () => {
    const token = getStoredToken();
    if (!token) return;
    try {
      const me = await authApi.me();
      setStoredAuth(token, me);
      setStudent(me);
    } catch {
      clearStoredAuth();
      setStudent(null);
    }
  }, []);

  useEffect(() => {
    registerUnauthorizedHandler(handleLogout);
  }, [handleLogout]);

  useEffect(() => {
    const token = getStoredToken();
    if (!token) {
      setCheckingSession(false);
      return;
    }

    let cancelled = false;
    authApi
      .me()
      .then((me) => {
        if (!cancelled) {
          setStoredAuth(token, me);
          setStudent(me);
        }
      })
      .catch(() => {
        if (!cancelled) {
          clearStoredAuth();
          setStudent(null);
        }
      })
      .finally(() => {
        if (!cancelled) {
          setCheckingSession(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, []);

  if (checkingSession) {
    return (
      <div className="mx-auto max-w-xl px-4 py-20">
        <LoadingSpinner label="Verifying your session..." />
      </div>
    );
  }

  if (!student) {
    return (
      <AuthPage
        onAuthenticated={handleAuthenticated}
        onResumeSession={handleResumeSession}
      />
    );
  }

  if (student.role === "admin") {
    return (
      <BrowserRouter>
        <AppLayout student={student} onLogout={handleLogout}>
          <Routes>
            <Route path="/admin" element={<AdminOverviewPage />} />
            <Route path="/admin/users" element={<AdminUsersPage />} />
            <Route path="/admin/internships" element={<AdminInternshipsPage />} />
            <Route path="/admin/applications" element={<AdminApplicationsPage />} />
            <Route path="*" element={<Navigate to="/admin" replace />} />
          </Routes>
        </AppLayout>
      </BrowserRouter>
    );
  }

  return (
    <BrowserRouter>
      <AppLayout student={student} onLogout={handleLogout}>
        <Routes>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/skills" element={<SkillsPage />} />
          <Route path="/internships" element={<FindInternshipsPage />} />
          <Route path="/applications" element={<ApplicationsPage />} />
          <Route path="/skill-gap" element={<SkillGapSelectionPage />} />
          <Route path="/skill-gap/:internshipId" element={<SkillGapPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </AppLayout>
    </BrowserRouter>
  );
}
