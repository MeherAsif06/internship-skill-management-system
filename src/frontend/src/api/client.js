import axios from "axios";

import { hasActiveAdminSession } from "../utils/authSession";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL?.trim() || "http://127.0.0.1:8000";

const TOKEN_STORAGE_KEY = "skillbridge_access_token";
const STUDENT_STORAGE_KEY = "skillbridge_student";

export function getStoredToken() {
  return sessionStorage.getItem(TOKEN_STORAGE_KEY);
}

export function getStoredStudent() {
  const raw = sessionStorage.getItem(STUDENT_STORAGE_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw);
  } catch {
    return null;
  }
}

export function setStoredAuth(token, student) {
  sessionStorage.setItem(TOKEN_STORAGE_KEY, token);
  sessionStorage.setItem(STUDENT_STORAGE_KEY, JSON.stringify(student));
}

export function clearStoredAuth() {
  sessionStorage.removeItem(TOKEN_STORAGE_KEY);
  sessionStorage.removeItem(STUDENT_STORAGE_KEY);
}

export function hasStoredAdminSession() {
  return hasActiveAdminSession(getStoredToken(), getStoredStudent());
}

let unauthorizedHandler = null;
export function registerUnauthorizedHandler(handler) {
  unauthorizedHandler = handler;
}

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 45000,
  headers: {
    "Content-Type": "application/json",
  },
});

apiClient.interceptors.request.use((config) => {
  const requestUrl = config.url || "";
  const isPublicAuthEndpoint =
    requestUrl.includes("/api/auth/login") ||
    requestUrl.includes("/api/auth/register");

  if (!isPublicAuthEndpoint) {
    const token = getStoredToken();
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    const requestUrl = error.config?.url || "";
    const isAuthEndpoint =
      requestUrl.includes("/api/auth/login") ||
      requestUrl.includes("/api/auth/register");

    if (error.response?.status === 401 && !isAuthEndpoint && unauthorizedHandler) {
      unauthorizedHandler();
    }
    return Promise.reject(error);
  }
);

/**
 * Extract a clear, beginner-friendly error message from FastAPI/Axios errors.
 */
export function extractErrorMessage(
  error,
  fallback = "Something went wrong. Please try again."
) {
  if (!error) return fallback;

  if (error.response?.data?.detail) {
    const detail = error.response.data.detail;
    if (typeof detail === "string") {
      return detail;
    }
    if (Array.isArray(detail) && detail.length > 0) {
      return detail
        .map((item) => {
          const field = Array.isArray(item.loc)
            ? item.loc[item.loc.length - 1]
            : "";
          return field ? `${field}: ${item.msg}` : item.msg;
        })
        .join("; ");
    }
  }

  if (error.code === "ECONNABORTED") {
    return "The search request took too long and timed out. Please try again.";
  }

  if (error.code === "ERR_NETWORK" || !error.response) {
    return `Cannot reach the backend server at ${API_BASE_URL}. Make sure FastAPI is running.`;
  }

  return error.message || fallback;
}
