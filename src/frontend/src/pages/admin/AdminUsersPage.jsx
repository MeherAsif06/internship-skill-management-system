import { useEffect, useState } from "react";
import { CheckCircle2, RefreshCw, ShieldCheck, Trash2, UserCheck, UserX, Users } from "lucide-react";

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

const ROLE_OPTIONS = [
  { value: "", label: "All roles" },
  { value: "student", label: "Students" },
  { value: "admin", label: "Admins" },
];

const STATUS_OPTIONS = [
  { value: "", label: "All statuses" },
  { value: "true", label: "Active" },
  { value: "false", label: "Inactive" },
];

export default function AdminUsersPage() {
  const [search, setSearch] = useState("");
  const [role, setRole] = useState("");
  const [active, setActive] = useState("");
  const debouncedSearch = useDebouncedValue(search);

  const list = usePagedList(adminApi.listUsers, {
    search: debouncedSearch.trim(),
    role,
    is_active: active,
  });

  useEffect(() => {
    const refreshOnFocus = () => {
      if (document.visibilityState === "visible") {
        list.reload();
      }
    };
    window.addEventListener("focus", refreshOnFocus);
    document.addEventListener("visibilitychange", refreshOnFocus);
    return () => {
      window.removeEventListener("focus", refreshOnFocus);
      document.removeEventListener("visibilitychange", refreshOnFocus);
    };
  }, [list.reload]);

  const [pending, setPending] = useState(null); // { type: "deactivate" | "delete", user }
  const [busy, setBusy] = useState(false);
  const [actionError, setActionError] = useState("");
  const [notice, setNotice] = useState("");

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

  const activate = (user) =>
    runAction(
      () => adminApi.setUserActive(user.id, true),
      `${user.full_name} was reactivated.`
    );

  const confirmPending = () => {
    if (!pending) return;
    const { type, user } = pending;
    if (type === "delete") {
      runAction(
        () => adminApi.deleteUser(user.id),
        `${user.full_name} and all their data were deleted.`
      );
    } else {
      runAction(
        () => adminApi.setUserActive(user.id, false),
        `${user.full_name} was deactivated and can no longer sign in.`
      );
    }
  };

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-charcoal">
            User Management
          </h1>
          <p className="mt-1 text-sm text-muted">
            Search registered accounts, deactivate students who should not sign in,
            or remove accounts permanently.
          </p>
        </div>
        <button
          type="button"
          disabled={list.loading}
          onClick={list.reload}
          className="btn-theme-secondary inline-flex items-center gap-2 px-3.5 py-2 text-xs font-semibold disabled:opacity-60"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${list.loading ? "animate-spin" : ""}`} />
          {list.loading ? "Refreshing..." : "Refresh"}
        </button>
      </header>

      <FilterBar
        search={search}
        onSearchChange={setSearch}
        searchPlaceholder="Search by name or email..."
        filters={[
          { label: "Role", value: role, onChange: setRole, options: ROLE_OPTIONS },
          { label: "Status", value: active, onChange: setActive, options: STATUS_OPTIONS },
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
        <LoadingSpinner label="Loading users..." />
      ) : !list.error && list.items.length === 0 ? (
        <EmptyState
          icon={Users}
          title="No users match your filters"
          description="Try a different search term or clear the filters."
        />
      ) : (
        <div className="theme-card overflow-hidden shadow-xs">
          <div className="overflow-x-auto">
            <table className="min-w-full text-left text-sm">
              <thead className="bg-surface text-xs font-semibold tracking-wide text-muted uppercase">
                <tr>
                  <th className="px-5 py-3">User</th>
                  <th className="px-5 py-3">University / Major</th>
                  <th className="px-5 py-3 text-center">Skills</th>
                  <th className="px-5 py-3 text-center">Applications</th>
                  <th className="px-5 py-3">Joined</th>
                  <th className="px-5 py-3">Status</th>
                  <th className="px-5 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {list.items.map((user) => (
                  <tr key={user.id} className="align-middle hover:bg-surface/60">
                    <td className="px-5 py-3.5">
                      <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
                        <p className="font-semibold text-charcoal">{user.full_name}</p>
                        {user.role === "admin" && (
                          <span className="inline-flex items-center gap-1 rounded-full bg-charcoal px-2 py-0.5 text-[11px] font-semibold text-white">
                            <ShieldCheck className="h-3 w-3" />
                            Admin
                          </span>
                        )}
                      </div>
                      <p className="text-xs text-muted">{user.email}</p>
                    </td>
                    <td className="px-5 py-3.5 text-muted">
                      {[user.university, user.major].filter(Boolean).join(" · ") || "—"}
                    </td>
                    <td className="px-5 py-3.5 text-center font-semibold text-ink">
                      {user.skills_count}
                    </td>
                    <td className="px-5 py-3.5 text-center font-semibold text-ink">
                      {user.applications_count}
                    </td>
                    <td className="px-5 py-3.5 whitespace-nowrap text-muted">
                      {formatDate(user.created_at)}
                    </td>
                    <td className="px-5 py-3.5">
                      <ActiveBadge active={user.is_active} />
                    </td>
                    <td className="px-5 py-3.5">
                      {user.role === "admin" ? (
                        <p className="text-right text-xs font-medium text-muted">
                          Protected
                        </p>
                      ) : (
                        <div className="flex justify-end gap-2">
                          {user.is_active ? (
                            <button
                              type="button"
                              disabled={busy}
                              onClick={() => setPending({ type: "deactivate", user })}
                              className="btn-theme-secondary inline-flex items-center gap-1.5 px-3 py-1.5 text-xs"
                            >
                              <UserX className="h-3.5 w-3.5" />
                              Deactivate
                            </button>
                          ) : (
                            <button
                              type="button"
                              disabled={busy}
                              onClick={() => activate(user)}
                              className="btn-theme-secondary inline-flex items-center gap-1.5 px-3 py-1.5 text-xs"
                            >
                              <UserCheck className="h-3.5 w-3.5" />
                              Activate
                            </button>
                          )}
                          <button
                            type="button"
                            disabled={busy}
                            onClick={() => setPending({ type: "delete", user })}
                            aria-label={`Delete ${user.full_name}`}
                            className="rounded-xl border border-[#E3B2B2] bg-white px-2.5 py-1.5 text-[#B83232] hover:bg-[#FAEBEB] disabled:opacity-50"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        </div>
                      )}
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
        title={pending?.type === "delete" ? "Delete this user?" : "Deactivate this user?"}
        message={
          pending?.type === "delete"
            ? `${pending?.user.full_name} (${pending?.user.email}) will be permanently deleted together with their skills and applications. This cannot be undone.`
            : `${pending?.user.full_name} will no longer be able to sign in. You can reactivate the account later.`
        }
        confirmLabel={pending?.type === "delete" ? "Delete user" : "Deactivate"}
        onConfirm={confirmPending}
        onCancel={() => setPending(null)}
      />
    </div>
  );
}
