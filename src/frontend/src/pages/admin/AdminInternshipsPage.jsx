import { useEffect, useState } from "react";
import { Building2, CheckCircle2, ExternalLink, Eye, EyeOff, Trash2 } from "lucide-react";

import { extractErrorMessage } from "../../api/client";
import { adminApi } from "../../api/services";
import ActiveBadge from "../../components/common/ActiveBadge";
import ConfirmDialog from "../../components/common/ConfirmDialog";
import FilterBar from "../../components/common/FilterBar";
import Pagination from "../../components/common/Pagination";
import { EmptyState, ErrorAlert, LoadingSpinner } from "../../components/common/StateViews";
import useDebouncedValue from "../../hooks/useDebouncedValue";
import usePagedList from "../../hooks/usePagedList";
import { formatDate } from "../../utils/formatters";

const VISIBILITY_OPTIONS = [
  { value: "", label: "All listings" },
  { value: "true", label: "Visible" },
  { value: "false", label: "Hidden" },
];

export default function AdminInternshipsPage() {
  const [search, setSearch] = useState("");
  const [source, setSource] = useState("");
  const [visibility, setVisibility] = useState("");
  const [sourceOptions, setSourceOptions] = useState([{ value: "", label: "All sources" }]);
  const debouncedSearch = useDebouncedValue(search);

  const list = usePagedList(adminApi.listInternships, {
    search: debouncedSearch.trim(),
    source,
    is_active: visibility,
  });

  const [pending, setPending] = useState(null); // internship awaiting delete confirmation
  const [busy, setBusy] = useState(false);
  const [actionError, setActionError] = useState("");
  const [notice, setNotice] = useState("");

  // The source filter is filled from the platform overview (a source dropdown is optional).
  useEffect(() => {
    let cancelled = false;
    adminApi
      .overview()
      .then((overview) => {
        if (cancelled) return;
        setSourceOptions([
          { value: "", label: "All sources" },
          ...overview.internships_by_source.map((item) => ({
            value: item.name,
            label: `${item.name} (${item.count})`,
          })),
        ]);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, []);

  const runAction = async (action, successMessage) => {
    setBusy(true);
    setActionError("");
    setNotice("");
    try {
      await action();
      setNotice(successMessage);
      setPending(null);
      list.reload();
    } catch (err) {
      setActionError(extractErrorMessage(err, "The action could not be completed."));
      setPending(null);
    } finally {
      setBusy(false);
    }
  };

  const toggleVisibility = (internship) =>
    runAction(
      () => adminApi.setInternshipActive(internship.id, !internship.is_active),
      internship.is_active
        ? `"${internship.title}" is now hidden from new applications.`
        : `"${internship.title}" is visible again.`
    );

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-bold tracking-tight text-charcoal">
          Internship Management
        </h1>
        <p className="mt-1 text-sm text-muted">
          Review every internship collected by the scraper. Hide a listing to stop new
          applications, or delete it with its applications.
        </p>
      </header>

      <FilterBar
        search={search}
        onSearchChange={setSearch}
        searchPlaceholder="Search by title or company..."
        filters={[
          { label: "Source", value: source, onChange: setSource, options: sourceOptions },
          {
            label: "Visibility",
            value: visibility,
            onChange: setVisibility,
            options: VISIBILITY_OPTIONS,
          },
        ]}
      />

      {notice && (
        <div className="flex items-center gap-2.5 rounded-xl border border-[#A6D3B7] bg-[#E9F4EE] px-4 py-3 text-sm font-medium text-[#1D5432]">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          <span>{notice}</span>
        </div>
      )}
      <ErrorAlert message={actionError} />
      <ErrorAlert message={list.error} onRetry={list.reload} />

      {list.loading && list.items.length === 0 ? (
        <LoadingSpinner label="Loading internships..." />
      ) : !list.error && list.items.length === 0 ? (
        <EmptyState
          icon={Building2}
          title="No internships found"
          description="Internships appear here after students run an internship search."
        />
      ) : (
        <div className="theme-card overflow-hidden shadow-xs">
          <div className="overflow-x-auto">
            <table className="min-w-full text-left text-sm">
              <thead className="bg-surface text-xs font-semibold tracking-wide text-muted uppercase">
                <tr>
                  <th className="px-5 py-3">Internship</th>
                  <th className="px-5 py-3">Location</th>
                  <th className="px-5 py-3">Source</th>
                  <th className="px-5 py-3 text-center">Applications</th>
                  <th className="px-5 py-3">Added</th>
                  <th className="px-5 py-3">Visibility</th>
                  <th className="px-5 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {list.items.map((internship) => (
                  <tr key={internship.id} className="align-middle hover:bg-surface/60">
                    <td className="max-w-xs px-5 py-3.5">
                      <p className="truncate font-semibold text-charcoal">
                        {internship.title}
                      </p>
                      <p className="truncate text-xs text-muted">{internship.company}</p>
                    </td>
                    <td className="px-5 py-3.5 text-muted">{internship.location}</td>
                    <td className="px-5 py-3.5">
                      <a
                        href={internship.application_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 text-xs font-semibold text-brand hover:text-brand-hover"
                      >
                        {internship.source_name}
                        <ExternalLink className="h-3 w-3" />
                      </a>
                    </td>
                    <td className="px-5 py-3.5 text-center font-semibold text-ink">
                      {internship.applications_count}
                    </td>
                    <td className="px-5 py-3.5 whitespace-nowrap text-muted">
                      {formatDate(internship.created_at)}
                    </td>
                    <td className="px-5 py-3.5">
                      <ActiveBadge
                        active={internship.is_active}
                        activeLabel="Visible"
                        inactiveLabel="Hidden"
                      />
                    </td>
                    <td className="px-5 py-3.5">
                      <div className="flex justify-end gap-2">
                        <button
                          type="button"
                          disabled={busy}
                          onClick={() => toggleVisibility(internship)}
                          className="btn-theme-secondary inline-flex items-center gap-1.5 px-3 py-1.5 text-xs"
                        >
                          {internship.is_active ? (
                            <EyeOff className="h-3.5 w-3.5" />
                          ) : (
                            <Eye className="h-3.5 w-3.5" />
                          )}
                          {internship.is_active ? "Hide" : "Show"}
                        </button>
                        <button
                          type="button"
                          disabled={busy}
                          onClick={() => setPending(internship)}
                          aria-label={`Delete ${internship.title}`}
                          className="rounded-xl border border-[#E3B2B2] bg-white px-2.5 py-1.5 text-[#B83232] hover:bg-[#FAEBEB] disabled:opacity-50"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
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

      <ConfirmDialog
        open={Boolean(pending)}
        loading={busy}
        title="Delete this internship?"
        message={
          pending
            ? `"${pending.title}" at ${pending.company} will be permanently deleted together with ${pending.applications_count} application(s). This cannot be undone.`
            : ""
        }
        confirmLabel="Delete internship"
        onConfirm={() =>
          pending &&
          runAction(
            () => adminApi.deleteInternship(pending.id),
            `"${pending.title}" was deleted.`
          )
        }
        onCancel={() => setPending(null)}
      />
    </div>
  );
}
