import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  Award,
  Building2,
  CheckCircle2,
  Clock,
  FileCheck2,
  Search,
  Sparkles,
} from "lucide-react";

import { extractErrorMessage } from "../api/client";
import { dashboardApi } from "../api/services";
import StatCard from "../components/common/StatCard";
import StatusBadge from "../components/common/StatusBadge";
import { EmptyState, ErrorAlert, LoadingSpinner } from "../components/common/StateViews";
import { formatDate } from "../utils/formatters";

export default function DashboardPage() {
  const [dashboard, setDashboard] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await dashboardApi.getMine();
      setDashboard(data);
    } catch (err) {
      setError(extractErrorMessage(err, "Unable to load student dashboard."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  if (loading) {
    return <LoadingSpinner label="Loading your dashboard summary..." />;
  }

  if (error) {
    return <ErrorAlert message={error} onRetry={loadDashboard} />;
  }

  if (!dashboard) {
    return null;
  }

  const {
    student,
    total_skills,
    available_internships,
    total_applications,
    status_summary,
    recent_applications,
    skills_by_category,
  } = dashboard;

  const statusItems = [
    { label: "Pending", count: status_summary.pending, bar: "bg-[#B7791F]" },
    { label: "Under Review", count: status_summary.under_review, bar: "bg-brand" },
    { label: "Accepted", count: status_summary.accepted, bar: "bg-[#2B7A4B]" },
    { label: "Rejected", count: status_summary.rejected, bar: "bg-[#B83232]" },
  ];

  const categoryEntries = Object.entries(skills_by_category || {});

  return (
    <div className="space-y-6">
      {/* Welcome Banner */}
      <section className="theme-card p-6 shadow-xs">
        <div className="flex flex-col justify-between gap-5 md:flex-row md:items-center">
          <div>
            <div className="inline-flex items-center gap-1.5 rounded-full bg-lavender px-3 py-1 text-xs font-semibold text-charcoal">
              <Sparkles className="h-3.5 w-3.5 text-brand" />
              <span>Student Career Dashboard</span>
            </div>
            <h1 className="mt-3 text-2xl font-bold tracking-tight text-charcoal">
              Welcome back, {student.full_name}
            </h1>
            <p className="mt-1 text-sm text-muted">
              {[student.major, student.university].filter(Boolean).join(" · ") ||
                "Track your technical skills, find real internships, and monitor every application."}
            </p>
          </div>
          <div className="flex flex-wrap gap-2.5">
            <Link
              to="/skills"
              className="btn-theme-secondary inline-flex items-center gap-2 px-4 py-2.5 text-sm"
            >
              <Award className="h-4 w-4 text-brand" />
              Manage Skills
            </Link>
            <Link
              to="/internships"
              className="btn-theme-primary inline-flex items-center gap-2 px-4 py-2.5 text-sm shadow-xs"
            >
              <Search className="h-4 w-4" />
              Find Internships
            </Link>
          </div>
        </div>
      </section>

      {/* Primary KPI Cards */}
      <section className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <StatCard
          title="Total Skills"
          value={total_skills}
          subtitle="Recorded on your student profile"
          icon={Award}
          accent="purple"
        />
        <StatCard
          title="Available Internships"
          value={available_internships}
          subtitle="Saved from internship search"
          icon={Building2}
          accent="brand"
        />
        <StatCard
          title="Total Applications"
          value={total_applications}
          subtitle="Tracked across all statuses"
          icon={FileCheck2}
          accent="charcoal"
        />
      </section>

      {/* Status Summary & Skill Breakdown */}
      <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="theme-card p-6 shadow-xs">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-semibold text-charcoal">
                Application Status Summary
              </h2>
              <p className="text-xs text-muted">
                Breakdown of your submitted applications
              </p>
            </div>
            <Link
              to="/applications"
              className="text-xs font-semibold text-brand hover:text-brand-hover"
            >
              View history
            </Link>
          </div>

          <div className="mt-5 space-y-4">
            {statusItems.map((item) => {
              const pct =
                total_applications > 0
                  ? Math.round((item.count / total_applications) * 100)
                  : 0;
              return (
                <div key={item.label}>
                  <div className="flex items-center justify-between text-sm">
                    <StatusBadge status={item.label} />
                    <span className="font-semibold text-ink">
                      {item.count}{" "}
                      <span className="text-xs font-medium text-muted">
                        ({pct}%)
                      </span>
                    </span>
                  </div>
                  <div className="mt-2 h-2.5 w-full overflow-hidden rounded-full bg-surface ring-1 ring-line/60">
                    <div
                      className={`h-full rounded-full transition-all ${item.bar}`}
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        <div className="theme-card p-6 shadow-xs">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-semibold text-charcoal">
                Skills by Category
              </h2>
              <p className="text-xs text-muted">
                Distribution of your current skill set
              </p>
            </div>
            <Link
              to="/skills"
              className="text-xs font-semibold text-brand hover:text-brand-hover"
            >
              Edit skills
            </Link>
          </div>

          {categoryEntries.length === 0 ? (
            <div className="mt-6 rounded-xl border border-dashed border-line bg-surface/50 p-6 text-center text-sm text-muted">
              No skills added yet. Add your first skill to see your breakdown.
            </div>
          ) : (
            <div className="mt-5 grid grid-cols-1 gap-3 sm:grid-cols-2">
              {categoryEntries.map(([category, count]) => (
                <div
                  key={category}
                  className="flex items-center justify-between rounded-xl border border-line bg-surface px-4 py-3"
                >
                  <span className="text-sm font-medium text-ink">{category}</span>
                  <span className="rounded-full bg-brand px-2.5 py-0.5 text-xs font-semibold text-white">
                    {count}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      </section>

      {/* Recent Applications */}
      <section className="theme-card overflow-hidden shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line px-6 py-4">
          <div>
            <h2 className="text-base font-semibold text-charcoal">
              Recent Applications
            </h2>
            <p className="text-xs text-muted">
              Your latest internship submissions and current review stage
            </p>
          </div>
          <Link
            to="/applications"
            className="inline-flex items-center gap-1 text-sm font-semibold text-brand hover:text-brand-hover"
          >
            <span>All applications</span>
            <ArrowRight className="h-4 w-4" />
          </Link>
        </div>

        {recent_applications.length === 0 ? (
          <div className="p-6">
            <EmptyState
              icon={Clock}
              title="No applications submitted yet"
              description="Search for internships in Peshawar, Islamabad, or Lahore and start tracking your applications."
              action={
                <Link
                  to="/internships"
                  className="btn-theme-primary inline-flex items-center gap-2 px-4 py-2 text-sm"
                >
                  Find Internships
                </Link>
              }
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-line bg-surface text-xs font-semibold text-charcoal uppercase">
                <tr>
                  <th className="px-6 py-3">Internship Role</th>
                  <th className="px-6 py-3">Company</th>
                  <th className="px-6 py-3">Location</th>
                  <th className="px-6 py-3">Applied Date</th>
                  <th className="px-6 py-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {recent_applications.map((app) => (
                  <tr key={app.id} className="hover:bg-surface/70">
                    <td className="px-6 py-3.5 font-semibold text-ink">
                      {app.internship.title}
                    </td>
                    <td className="px-6 py-3.5 text-muted">
                      {app.internship.company}
                    </td>
                    <td className="px-6 py-3.5 text-muted">
                      {app.internship.location}
                    </td>
                    <td className="px-6 py-3.5 text-muted">
                      {formatDate(app.applied_at)}
                    </td>
                    <td className="px-6 py-3.5">
                      <StatusBadge status={app.status} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* Quick Navigation Cards */}
      <section className="grid grid-cols-1 gap-4 md:grid-cols-3">
        <Link
          to="/skills"
          className="theme-card group p-5 shadow-xs transition-colors hover:border-brand"
        >
          <div className="flex items-center justify-between">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-lavender text-charcoal">
              <Award className="h-5 w-5" />
            </div>
            <ArrowRight className="h-4 w-4 text-muted transition-transform group-hover:translate-x-0.5 group-hover:text-brand" />
          </div>
          <h3 className="mt-3 text-sm font-semibold text-charcoal">
            Skill Management
          </h3>
          <p className="mt-1 text-xs text-muted">
            Add, update, categorize, and filter your technical and soft skills.
          </p>
        </Link>

        <Link
          to="/internships"
          className="theme-card group p-5 shadow-xs transition-colors hover:border-brand"
        >
          <div className="flex items-center justify-between">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand text-white">
              <Search className="h-5 w-5" />
            </div>
            <ArrowRight className="h-4 w-4 text-muted transition-transform group-hover:translate-x-0.5 group-hover:text-brand" />
          </div>
          <h3 className="mt-3 text-sm font-semibold text-charcoal">
            Find Internships
          </h3>
          <p className="mt-1 text-xs text-muted">
            Search live internships in Peshawar, Islamabad, and Lahore by field.
          </p>
        </Link>

        <Link
          to="/applications"
          className="theme-card group p-5 shadow-xs transition-colors hover:border-brand"
        >
          <div className="flex items-center justify-between">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-charcoal text-white">
              <CheckCircle2 className="h-5 w-5" />
            </div>
            <ArrowRight className="h-4 w-4 text-muted transition-transform group-hover:translate-x-0.5 group-hover:text-brand" />
          </div>
          <h3 className="mt-3 text-sm font-semibold text-charcoal">
            My Applications
          </h3>
          <p className="mt-1 text-xs text-muted">
            Review your application history and update statuses as you progress.
          </p>
        </Link>
      </section>
    </div>
  );
}
