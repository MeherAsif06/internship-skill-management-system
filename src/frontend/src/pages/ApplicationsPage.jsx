import { useCallback, useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import {
  Briefcase,
  Building2,
  Calendar,
  CheckCircle2,
  ExternalLink,
  MapPin,
  Search,
  Send,
  Trash2,
} from "lucide-react";

import { extractErrorMessage } from "../api/client";
import { applicationsApi, internshipsApi } from "../api/services";
import ConfirmDialog from "../components/common/ConfirmDialog";
import StatusBadge from "../components/common/StatusBadge";
import { EmptyState, ErrorAlert, LoadingSpinner } from "../components/common/StateViews";
import { APPLICATION_STATUSES, formatDate } from "../utils/formatters";

function todayDateInput() {
  return new Date().toISOString().slice(0, 10);
}

export default function ApplicationsPage() {
  const [activeTab, setActiveTab] = useState("history");
  const [internships, setInternships] = useState([]);
  const [applications, setApplications] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [actionError, setActionError] = useState("");

  const [searchQuery, setSearchQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState("All");

  // Apply modal state
  const [applyingInternship, setApplyingInternship] = useState(null);
  const [appliedDate, setAppliedDate] = useState(todayDateInput);
  const [notes, setNotes] = useState("");
  const [submittingApply, setSubmittingApply] = useState(false);

  // Status update & delete state
  const [updatingId, setUpdatingId] = useState(null);
  const [appToDelete, setAppToDelete] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [internshipList, applicationList] = await Promise.all([
        internshipsApi.list(),
        applicationsApi.list(),
      ]);
      setInternships(internshipList);
      setApplications(applicationList);
    } catch (err) {
      setError(
        extractErrorMessage(err, "Failed to load internships and applications.")
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData();
    setActionError("");
  }, [loadData]);

  const appliedByInternshipId = useMemo(() => {
    const map = new Map();
    for (const app of applications) {
      map.set(app.internship_id, app);
    }
    return map;
  }, [applications]);

  const filteredInternships = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return internships;
    return internships.filter(
      (item) =>
        item.title.toLowerCase().includes(q) ||
        item.company.toLowerCase().includes(q) ||
        item.location.toLowerCase().includes(q)
    );
  }, [internships, searchQuery]);

  const filteredApplications = useMemo(() => {
    if (statusFilter === "All") return applications;
    return applications.filter((app) => app.status === statusFilter);
  }, [applications, statusFilter]);

  const openApplyModal = (internship) => {
    setApplyingInternship(internship);
    setAppliedDate(todayDateInput());
    setNotes("");
    setActionError("");
  };

  const handleSubmitApply = async (e) => {
    e.preventDefault();
    if (!applyingInternship) return;
    setSubmittingApply(true);
    setActionError("");
    try {
      const isoDate = appliedDate ? `${appliedDate}T12:00:00Z` : undefined;
      const created = await applicationsApi.apply({
        internship_id: applyingInternship.id,
        applied_at: isoDate,
        notes: notes.trim() || null,
      });
      setApplications((prev) => [created, ...prev]);
      setApplyingInternship(null);
    } catch (err) {
      setActionError(extractErrorMessage(err, "Could not submit application."));
    } finally {
      setSubmittingApply(false);
    }
  };

  const handleStatusChange = async (applicationId, nextStatus) => {
    setUpdatingId(applicationId);
    setActionError("");
    try {
      const updated = await applicationsApi.updateStatus(applicationId, {
        status: nextStatus,
      });
      setApplications((prev) =>
        prev.map((app) => (app.id === updated.id ? updated : app))
      );
    } catch (err) {
      setActionError(extractErrorMessage(err, "Could not update status."));
    } finally {
      setUpdatingId(null);
    }
  };

  const handleConfirmDelete = async () => {
    if (!appToDelete) return;
    setDeleting(true);
    setActionError("");
    try {
      await applicationsApi.remove(appToDelete.id);
      setApplications((prev) => prev.filter((app) => app.id !== appToDelete.id));
      setAppToDelete(null);
    } catch (err) {
      setActionError(extractErrorMessage(err, "Could not remove application."));
    } finally {
      setDeleting(false);
    }
  };

  return (
    <div className="space-y-6">
      <header className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-charcoal">
            Internship Application Tracking
          </h1>
          <p className="mt-1 text-sm text-muted">
            View your application history, update review statuses, or apply to saved internships.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <Link
            to="/internships"
            className="btn-theme-secondary inline-flex items-center gap-1.5 px-3.5 py-2 text-xs font-semibold"
          >
            <Search className="h-3.5 w-3.5 text-brand" />
            Find Internships
          </Link>

          <div className="inline-flex gap-1 rounded-xl border border-line bg-white p-1 shadow-xs">
            <button
              type="button"
              onClick={() => setActiveTab("history")}
              className={`rounded-lg px-3.5 py-2 text-xs font-semibold transition-colors ${
                activeTab === "history"
                  ? "bg-brand text-white"
                  : "text-charcoal hover:bg-lavender/60"
              }`}
            >
              Application History ({applications.length})
            </button>
            <button
              type="button"
              onClick={() => setActiveTab("available")}
              className={`rounded-lg px-3.5 py-2 text-xs font-semibold transition-colors ${
                activeTab === "available"
                  ? "bg-brand text-white"
                  : "text-charcoal hover:bg-lavender/60"
              }`}
            >
              Saved Internships ({internships.length})
            </button>
          </div>
        </div>
      </header>

      {error && <ErrorAlert message={error} onRetry={loadData} />}
      {actionError && <ErrorAlert message={actionError} />}

      {loading ? (
        <LoadingSpinner label="Loading internships and application history..." />
      ) : activeTab === "available" ? (
        <div className="space-y-4">
          <div className="theme-card relative p-4 shadow-xs">
            <Search className="pointer-events-none absolute top-1/2 left-7 h-4 w-4 -translate-y-1/2 text-muted" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Filter saved internships by role, company, or location..."
              className="theme-input w-full py-2 pr-4 pl-10 text-sm"
            />
          </div>

          {filteredInternships.length === 0 ? (
            <EmptyState
              icon={Briefcase}
              title="No saved internships yet"
              description="Use Find Internships to search real openings in Peshawar, Islamabad, and Lahore."
              action={
                <Link
                  to="/internships"
                  className="btn-theme-primary inline-flex items-center gap-2 px-4 py-2 text-xs"
                >
                  Find Internships
                </Link>
              }
            />
          ) : (
            <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
              {filteredInternships.map((internship) => {
                const existingApp = appliedByInternshipId.get(internship.id);
                const skillTags = internship.required_skills
                  ? internship.required_skills
                      .split(",")
                      .map((s) => s.trim())
                      .filter(Boolean)
                  : [];

                return (
                  <article
                    key={internship.id}
                    className="theme-card flex flex-col justify-between p-5 shadow-xs transition-colors hover:border-brand"
                  >
                    <div>
                      <div className="flex items-start justify-between gap-3">
                        <div>
                          <h2 className="text-base font-semibold text-charcoal">
                            {internship.title}
                          </h2>
                          <div className="mt-1.5 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-muted">
                            <span className="inline-flex items-center gap-1 font-semibold text-ink">
                              <Building2 className="h-3.5 w-3.5 text-brand" />
                              {internship.company}
                            </span>
                            <span className="inline-flex items-center gap-1 font-medium text-muted">
                              <MapPin className="h-3.5 w-3.5 text-brand" />
                              {internship.location}
                            </span>
                          </div>
                        </div>
                        <span className="shrink-0 rounded-full bg-lavender px-2.5 py-0.5 text-[11px] font-semibold text-charcoal">
                          {internship.source_name}
                        </span>
                      </div>

                      <p className="mt-3 line-clamp-3 text-sm leading-relaxed text-muted">
                        {internship.description}
                      </p>

                      {skillTags.length > 0 && (
                        <div className="mt-3 flex flex-wrap gap-1.5">
                          {skillTags.map((tag) => (
                            <span
                              key={tag}
                              className="rounded-md border border-line bg-surface px-2 py-0.5 text-[11px] font-medium text-charcoal"
                            >
                              {tag}
                            </span>
                          ))}
                        </div>
                      )}
                    </div>

                    <div className="mt-5 flex flex-wrap items-center justify-between gap-3 border-t border-line pt-4">
                      <a
                        href={internship.application_url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1.5 text-xs font-semibold text-brand hover:text-brand-hover"
                      >
                        <ExternalLink className="h-3.5 w-3.5" />
                        Original Posting
                      </a>

                      {existingApp ? (
                        <div className="inline-flex items-center gap-2">
                          <CheckCircle2 className="h-4 w-4 text-[#2B7A4B]" />
                          <span className="text-xs font-semibold text-charcoal">
                            Applied
                          </span>
                          <StatusBadge status={existingApp.status} />
                        </div>
                      ) : (
                        <button
                          type="button"
                          onClick={() => openApplyModal(internship)}
                          className="btn-theme-primary inline-flex items-center gap-1.5 px-3.5 py-2 text-xs shadow-xs"
                        >
                          <Send className="h-3.5 w-3.5" />
                          Apply Now
                        </button>
                      )}
                    </div>
                  </article>
                );
              })}
            </div>
          )}
        </div>
      ) : (
        /* Application History Tab */
        <div className="space-y-4">
          <div className="theme-card flex flex-wrap items-center gap-2 p-4 shadow-xs">
            <span className="mr-1 text-xs font-semibold tracking-wide text-charcoal uppercase">
              Filter Status:
            </span>
            {["All", ...APPLICATION_STATUSES].map((status) => (
              <button
                key={status}
                type="button"
                onClick={() => setStatusFilter(status)}
                className={`rounded-full border px-3 py-1 text-xs font-semibold transition-colors ${
                  statusFilter === status
                    ? "border-charcoal bg-charcoal text-white"
                    : "border-line bg-surface text-charcoal hover:bg-lavender"
                }`}
              >
                {status}
              </button>
            ))}
          </div>

          {filteredApplications.length === 0 ? (
            <EmptyState
              icon={Briefcase}
              title={
                applications.length === 0
                  ? "No applications submitted yet"
                  : `No applications with status "${statusFilter}"`
              }
              description={
                applications.length === 0
                  ? "Search for internships and apply to begin tracking your application status."
                  : "Try selecting another status filter."
              }
              action={
                applications.length === 0 && (
                  <Link
                    to="/internships"
                    className="btn-theme-primary inline-flex px-4 py-2 text-xs"
                  >
                    Find Internships
                  </Link>
                )
              }
            />
          ) : (
            <section className="theme-card overflow-hidden shadow-xs">
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="border-b border-line bg-surface text-xs font-semibold text-charcoal uppercase">
                    <tr>
                      <th className="px-6 py-3.5">Internship</th>
                      <th className="px-6 py-3.5">Location</th>
                      <th className="px-6 py-3.5">Applied Date</th>
                      <th className="px-6 py-3.5">Status</th>
                      <th className="px-6 py-3.5">Update Status</th>
                      <th className="px-6 py-3.5 text-right">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-line">
                    {filteredApplications.map((app) => (
                      <tr key={app.id} className="hover:bg-surface/70">
                        <td className="px-6 py-4">
                          <a
                            href={app.internship.application_url}
                            target="_blank"
                            rel="noreferrer"
                            className="font-semibold text-ink hover:text-brand"
                          >
                            {app.internship.title}
                          </a>
                          <p className="text-xs font-medium text-muted">
                            {app.internship.company} · {app.internship.source_name}
                          </p>
                          {app.notes && (
                            <p className="mt-1 text-xs text-muted italic">
                              “{app.notes}”
                            </p>
                          )}
                        </td>
                        <td className="px-6 py-4 text-muted">
                          {app.internship.location}
                        </td>
                        <td className="px-6 py-4 text-muted">
                          <span className="inline-flex items-center gap-1.5">
                            <Calendar className="h-3.5 w-3.5 text-brand" />
                            {formatDate(app.applied_at)}
                          </span>
                        </td>
                        <td className="px-6 py-4">
                          <StatusBadge status={app.status} />
                        </td>
                        <td className="px-6 py-4">
                          <select
                            aria-label={`Status for ${app.internship.title}`}
                            value={app.status}
                            disabled={updatingId === app.id}
                            onChange={(e) =>
                              handleStatusChange(app.id, e.target.value)
                            }
                            className="theme-input px-2.5 py-1.5 text-xs font-medium disabled:opacity-50"
                          >
                            {APPLICATION_STATUSES.map((st) => (
                              <option key={st} value={st}>
                                {st}
                              </option>
                            ))}
                          </select>
                        </td>
                        <td className="px-6 py-4 text-right">
                          <button
                            type="button"
                            onClick={() => setAppToDelete(app)}
                            className="inline-flex items-center gap-1 rounded-xl border border-[#E3B2B2] bg-[#FAEBEB] px-2.5 py-1.5 text-xs font-semibold text-[#7D2020] hover:bg-[#F3D8D8]"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                            Remove
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          )}
        </div>
      )}

      {/* Apply Modal */}
      {applyingInternship && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-charcoal/50 p-4 backdrop-blur-[1px]">
          <div className="w-full max-w-lg rounded-2xl border border-line bg-white p-6 shadow-xl">
            <h3 className="text-lg font-semibold text-charcoal">
              Apply for Internship
            </h3>
            <p className="mt-1 text-sm text-muted">
              <span className="font-semibold text-ink">
                {applyingInternship.title}
              </span>{" "}
              at {applyingInternship.company}
            </p>

            {actionError && (
              <div className="mt-4">
                <ErrorAlert message={actionError} />
              </div>
            )}

            <form onSubmit={handleSubmitApply} className="mt-4 space-y-4">
              <div>
                <label
                  htmlFor="applied-date"
                  className="block text-xs font-semibold tracking-wide text-charcoal uppercase"
                >
                  Application Date
                </label>
                <input
                  id="applied-date"
                  type="date"
                  value={appliedDate}
                  onChange={(e) => setAppliedDate(e.target.value)}
                  required
                  className="theme-input mt-1.5 w-full px-3.5 py-2 text-sm"
                />
              </div>

              <div>
                <label
                  htmlFor="application-notes"
                  className="block text-xs font-semibold tracking-wide text-charcoal uppercase"
                >
                  Notes (Optional)
                </label>
                <textarea
                  id="application-notes"
                  rows={3}
                  maxLength={1000}
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  placeholder="e.g., Submitted portfolio link and tailored resume."
                  className="theme-input mt-1.5 w-full px-3.5 py-2 text-sm"
                />
              </div>

              <div className="flex justify-end gap-2.5 pt-2">
                <button
                  type="button"
                  disabled={submittingApply}
                  onClick={() => setApplyingInternship(null)}
                  className="btn-theme-secondary px-4 py-2 text-sm"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submittingApply}
                  className="btn-theme-primary inline-flex items-center gap-2 px-4 py-2 text-sm"
                >
                  <Send className="h-4 w-4" />
                  {submittingApply ? "Submitting..." : "Submit Application"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      <ConfirmDialog
        open={Boolean(appToDelete)}
        title="Remove Application"
        message={`Remove your application record for "${appToDelete?.internship?.title}"?`}
        confirmLabel="Remove"
        loading={deleting}
        onConfirm={handleConfirmDelete}
        onCancel={() => setAppToDelete(null)}
      />
    </div>
  );
}
