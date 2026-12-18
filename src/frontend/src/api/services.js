
import { apiClient } from "./client";

export const authApi = {
  register: async (payload) => {
    const { data } = await apiClient.post("/api/auth/register", payload);
    return data;
  },
  login: async (payload) => {
    const { data } = await apiClient.post("/api/auth/login", payload);
    return data;
  },
  me: async () => {
    const { data } = await apiClient.get("/api/auth/me");
    return data;
  },
};

export const dashboardApi = {
  getMine: async () => {
    const { data } = await apiClient.get("/api/dashboard");
    return data;
  },
};

export const skillsApi = {
  list: async () => {
    const { data } = await apiClient.get("/api/skills");
    return data;
  },
  create: async (payload) => {
    const { data } = await apiClient.post("/api/skills", payload);
    return data;
  },
  update: async (skillId, payload) => {
    const { data } = await apiClient.put(`/api/skills/${skillId}`, payload);
    return data;
  },
  remove: async (skillId) => {
    const { data } = await apiClient.delete(`/api/skills/${skillId}`);
    return data;
  },
};

export const internshipsApi = {
  list: async () => {
    const { data } = await apiClient.get("/api/internships");
    return data;
  },
  getSearchOptions: async () => {
    const { data } = await apiClient.get("/api/internships/search/options");
    return data;
  },
  search: async (payload) => {
    const { data } = await apiClient.post("/api/internships/search", payload, {
      timeout: 90000,
    });
    return data;
  },
};

export const applicationsApi = {
  list: async (status = "") => {
    const params = {};
    if (status) params.status = status;
    const { data } = await apiClient.get("/api/applications", { params });
    return data;
  },
  apply: async (payload) => {
    const { data } = await apiClient.post("/api/applications", payload);
    return data;
  },
  updateStatus: async (applicationId, payload) => {
    const { data } = await apiClient.patch(
      `/api/applications/${applicationId}/status`,
      payload
    );
    return data;
  },
  remove: async (applicationId) => {
    const { data } = await apiClient.delete(`/api/applications/${applicationId}`);
    return data;
  },
};

export const adminApi = {
  overview: async () => {
    const { data } = await apiClient.get("/api/admin/overview");
    return data;
  },
  listUsers: async (params) => {
    const { data } = await apiClient.get("/api/admin/users", { params });
    return data;
  },
  setUserActive: async (userId, isActive) => {
    const { data } = await apiClient.patch(`/api/admin/users/${userId}/status`, {
      is_active: isActive,
    });
    return data;
  },
  deleteUser: async (userId) => {
    const { data } = await apiClient.delete(`/api/admin/users/${userId}`);
    return data;
  },
  listInternships: async (params) => {
    const { data } = await apiClient.get("/api/admin/internships", { params });
    return data;
  },
  setInternshipActive: async (internshipId, isActive) => {
    const { data } = await apiClient.patch(
      `/api/admin/internships/${internshipId}/status`,
      { is_active: isActive }
    );
    return data;
  },
  deleteInternship: async (internshipId) => {
    const { data } = await apiClient.delete(
      `/api/admin/internships/${internshipId}`
    );
    return data;
  },
  listApplications: async (params) => {
    const { data } = await apiClient.get("/api/admin/applications", { params });
    return data;
  },
};

export const skillGapApi = {
  analyze: async (internshipId) => {
    const { data } = await apiClient.get(`/api/skill-gap/${internshipId}`);
    return data;
  },
};
