import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  Award,
  Building2,
  ClipboardList,
  RefreshCw,
  ShieldCheck,
  UserPlus,
  Users,
} from "lucide-react";

import { extractErrorMessage } from "../../api/client";
import { adminApi } from "../../api/services";
import ActiveBadge from "../../components/common/ActiveBadge";
import StatCard from "../../components/common/StatCard";
import StatusBadge from "../../components/common/StatusBadge";
import { ErrorAlert, LoadingSpinner } from "../../components/common/StateViews";
import { formatDate } from "../../utils/formatters";

function BarList({ title, subtitle, items, barClass = "bg-brand", emptyText }) {
  const max = Math.max(1, ...items.map((item) => item.count));

  return (
    <div className="theme-card p-6 shadow-xs">
      <h2 className="text-base font-semibold text-charcoal">{title}</h2>
      <p className="text-xs text-muted">{subtitle}</p>
      {items.length === 0 ? (
        <div className="mt-5 rounded-xl border border-dashed border-line bg-surface/50 p-6 text-center text-sm text-muted">
          {emptyText}
        </div>
      ) : (
        <div className="mt-5 space-y-3.5">
          {items.map((item) => (
            <div key={item.name}>
              <div className="flex items-center justify-between text-sm">
                <span className="truncate pr-3 font-medium text-ink">{item.name}</span>
                <span className="font-semibold text-ink">{item.count}</span>
              </div>
              <div className="mt-1.5 h-2.5 w-full overflow-hidden rounded-full bg-surface ring-1 ring-line/60">
                <div
                  className={`h-full rounded-full ${barClass}`}
                  style={{ width: `${Math.round((item.count / max) * 100)}%` }}
                />
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default function AdminOverviewPage() {
  const [overview, setOverview] = useState(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");

  const load = useCallback(async ({ silent = false } = {}) => {
    if (silent) {
      setRefreshing(true);
    } else {
      setLoading(true);
    }
    setError("");
    try {
      setOverview(await adminApi.overview());
    } catch (err) {
      setError(extractErrorMessage(err, "Unable to load the admin overview."));
    } finally {
      if (silent) {
        setRefreshing(false);
      } else {
        setLoading(false);
      }
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    const refreshOnFocus = () => {
      if (document.visibilityState === "visible") {
        load({ silent: true });
      }
    };
    window.addEventListener("focus", refreshOnFocus);
    document.addEventListener("visibilitychange", refreshOnFocus);
    return () => {
      window.removeEventListener("focus", refreshOnFocus);
      document.removeEventListener("visibilitychange", refreshOnFocus);
    };
  }, [load]);

  if (loading) return <LoadingSpinner label="Loading platform overview..." />;
  if (error) return <ErrorAlert message={error} onRetry={load} />;
  if (!overview) return null;

  const {
    total_students,
    active_students,
    inactive_students,
    new_students_last_7_days,
    total_internships,
    active_internships,
    inactive_internships,
    total_applications,
    status_summary,
    total_skills,
    top_skills,
    skills_by_category,
    internships_by_source,
    recent_students,
    recent_applications,
  } = overview;

  const statusItems = [
    { name: "Pending", count: status_summary.pending, bar: "bg-[#B7791F]" },
    { name: "Under Review", count: status_summary.under_review, bar: "bg-brand" },
    { name: "Accepted", count: status_summary.accepted, bar: "bg-[#2B7A4B]" },
    { name: "Rejected", count: status_summary.rejected, bar: "bg-[#B83232]" },
  ];

  return (
    <div className="space-y-6">
      <section className="theme-card p-6 shadow-xs">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <div className="inline-flex items-center gap-1.5 rounded-full bg-lavender px-3 py-1 text-xs font-semibold text-charcoal">
              <ShieldCheck className="h-3.5 w-3.5 text-brand" />
              <span>Admin Dashboard</span>
            </div>
            <h1 className="mt-3 text-2xl font-bold tracking-tight text-charcoal">
              Platform Overview
            </h1>
            <p className="mt-1 text-sm text-muted">
              Monitor students, internships, applications and skills across the whole
              system.
            </p>
          </div>
          <button
            type="button"
            disabled={refreshing}
            onClick={() => load({ silent: true })}
            className="btn-theme-secondary inline-flex items-center gap-2 px-3.5 py-2 text-xs font-semibold disabled:opacity-60"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${refreshing ? "animate-spin" : ""}`} />
            {refreshing ? "Refreshing..." : "Refresh"}
          </button>
        </div>
      </section>

      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          title="Students"
          value={total_students}
          subtitle={`${active_students} active · ${inactive_students} inactive`}
          icon={Users}
          accent="purple"
        />
        <StatCard
          title="New This Week"
          value={new_students_last_7_days}
          subtitle="Students registered in the last 7 days"
          icon={UserPlus}
          accent="emerald"
        />
        <StatCard
          title="Internships"
          value={total_internships}
          subtitle={`${active_internships} visible · ${inactive_internships} hidden`}
          icon={Building2}
          accent="brand"
        />
        <StatCard
          title="Applications"
          value={total_applications}
          subtitle={`${total_skills} skills recorded by students`}
          icon={ClipboardList}
          accent="charcoal"
        />
      </section>

      <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="theme-card p-6 shadow-xs">
          <h2 className="text-base font-semibold text-charcoal">
            Application Status Summary
          </h2>
          <p className="text-xs text-muted">All applications across every student</p>
          <div className="mt-5 space-y-4">
            {statusItems.map((item) => {
              const pct =
                total_applications > 0
                  ? Math.round((item.count / total_applications) * 100)
                  : 0;
              return (
                <div key={item.name}>
                  <div className="flex items-center justify-between text-sm">
                    <StatusBadge status={item.name} />
                    <span className="font-semibold text-ink">
                      {item.count}{" "}
                      <span className="text-xs font-medium text-muted">({pct}%)</span>
                    </span>
                  </div>
                  <div className="mt-2 h-2.5 w-full overflow-hidden rounded-full bg-surface ring-1 ring-line/60">
                    <div
                      className={`h-full rounded-full ${item.bar}`}
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        <BarList
          title="Most Common Skills"
          subtitle="Skills shared by the most students"
          items={top_skills}
          emptyText="No student has added skills yet."
        />
      </section>

      <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <BarList
          title="Skills by Category"
          subtitle="How student skills are distributed"
          items={skills_by_category}
          barClass="bg-charcoal"
          emptyText="No skills recorded yet."
        />
        <BarList
          title="Internships by Source"
          subtitle="Where collected internships come from"
          items={internships_by_source}
          barClass="bg-[#2B7A4B]"
          emptyText="No internships collected yet."
        />
      </section>

      <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="theme-card overflow-hidden shadow-xs">
          <div className="flex items-center justify-between border-b border-line px-6 py-4">
            <div>
              <h2 className="text-base font-semibold text-charcoal">Newest Students</h2>
              <p className="text-xs text-muted">Latest registrations</p>
            </div>
            <Link
              to="/admin/users"
              className="inline-flex items-center gap-1 text-sm font-semibold text-brand hover:text-brand-hover"
            >
              <span>All users</span>
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
          {recent_students.length === 0 ? (
            <p className="p-6 text-sm text-muted">No students have registered yet.</p>
          ) : (
            <ul className="divide-y divide-line">
              {recent_students.map((student) => (
                <li
                  key={student.id}
                  className="flex items-center justify-between gap-3 px-6 py-3.5"
                >
                  <div className="min-w-0">
                    <p className="truncate text-sm font-semibold text-charcoal">
                      {student.full_name}
                    </p>
                    <p className="truncate text-xs text-muted">
                      {student.email} · joined {formatDate(student.created_at)}
                    </p>
                  </div>
                  <ActiveBadge active={student.is_active} />
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="theme-card overflow-hidden shadow-xs">
          <div className="flex items-center justify-between border-b border-line px-6 py-4">
            <div>
              <h2 className="text-base font-semibold text-charcoal">
                Recent Applications
              </h2>
              <p className="text-xs text-muted">Latest submissions from all students</p>
            </div>
            <Link
              to="/admin/applications"
              className="inline-flex items-center gap-1 text-sm font-semibold text-brand hover:text-brand-hover"
            >
              <span>All applications</span>
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
          {recent_applications.length === 0 ? (
            <p className="p-6 text-sm text-muted">No applications have been submitted yet.</p>
          ) : (
            <ul className="divide-y divide-line">
              {recent_applications.map((application) => (
                <li
                  key={application.id}
                  className="flex items-center justify-between gap-3 px-6 py-3.5"
                >
                  <div className="min-w-0">
                    <p className="truncate text-sm font-semibold text-charcoal">
                      {application.internship_title}
                    </p>
                    <p className="truncate text-xs text-muted">
                      {application.student_name} · {application.internship_company} ·{" "}
                      {formatDate(application.applied_at)}
                    </p>
                  </div>
                  <StatusBadge status={application.status} />
                </li>
              ))}
            </ul>
          )}
        </div>
      </section>
    </div>
  );
}
