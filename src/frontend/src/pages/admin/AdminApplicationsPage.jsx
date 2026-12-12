import { useState } from "react";
import { ClipboardList } from "lucide-react";

import { adminApi } from "../../api/services";
import FilterBar from "../../components/common/FilterBar";
import Pagination from "../../components/common/Pagination";
import StatusBadge from "../../components/common/StatusBadge";
import { EmptyState, ErrorAlert, LoadingSpinner } from "../../components/common/StateViews";
import useDebouncedValue from "../../hooks/useDebouncedValue";
import usePagedList from "../../hooks/usePagedList";
import { APPLICATION_STATUSES, formatDate } from "../../utils/formatters";

const STATUS_OPTIONS = [
  { value: "", label: "All statuses" },
  ...APPLICATION_STATUSES.map((status) => ({ value: status, label: status })),
];

export default function AdminApplicationsPage() {
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const debouncedSearch = useDebouncedValue(search);

  const list = usePagedList(adminApi.listApplications, {
    search: debouncedSearch.trim(),
    status,
  });

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-bold tracking-tight text-charcoal">
          Application Monitoring
        </h1>
        <p className="mt-1 text-sm text-muted">
          See every application students are tracking. Students update their own
          statuses, so this view is read-only.
        </p>
      </header>

      <FilterBar
        search={search}
        onSearchChange={setSearch}
        searchPlaceholder="Search by student, email, internship or company..."
        filters={[
          { label: "Status", value: status, onChange: setStatus, options: STATUS_OPTIONS },
        ]}
      />

      <ErrorAlert message={list.error} onRetry={list.reload} />

      {list.loading && list.items.length === 0 ? (
        <LoadingSpinner label="Loading applications..." />
      ) : !list.error && list.items.length === 0 ? (
        <EmptyState
          icon={ClipboardList}
          title="No applications found"
          description="Applications appear here once students start applying."
        />
      ) : (
        <div className="theme-card overflow-hidden shadow-xs">
          <div className="overflow-x-auto">
            <table className="min-w-full text-left text-sm">
              <thead className="bg-surface text-xs font-semibold tracking-wide text-muted uppercase">
                <tr>
                  <th className="px-5 py-3">Student</th>
                  <th className="px-5 py-3">Internship</th>
                  <th className="px-5 py-3">Source</th>
                  <th className="px-5 py-3">Applied</th>
                  <th className="px-5 py-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {list.items.map((application) => (
                  <tr key={application.id} className="align-middle hover:bg-surface/60">
                    <td className="px-5 py-3.5">
                      <p className="font-semibold text-charcoal">
                        {application.student_name}
                      </p>
                      <p className="text-xs text-muted">{application.student_email}</p>
                    </td>
                    <td className="max-w-xs px-5 py-3.5">
                      <p className="truncate font-medium text-ink">
                        {application.internship_title}
                      </p>
                      <p className="truncate text-xs text-muted">
                        {application.internship_company}
                      </p>
                    </td>
                    <td className="px-5 py-3.5 text-muted">
                      {application.internship_source}
                    </td>
                    <td className="px-5 py-3.5 whitespace-nowrap text-muted">
                      {formatDate(application.applied_at)}
                    </td>
                    <td className="px-5 py-3.5">
                      <StatusBadge status={application.status} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Pagination
            total={list.total}
            limit={list.pageSize}
            offset={list.offset}
            onChange={list.setOffset}
          />
        </div>
      )}
    </div>
  );
}
