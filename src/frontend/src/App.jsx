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

  const handleAuthenticated = useCallback((token, authenticatedStudent) => {
    setStoredAuth(token, authenticatedStudent);
    setStudent(authenticatedStudent);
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
    return <AuthPage onAuthenticated={handleAuthenticated} />;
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
