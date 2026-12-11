import { AlertCircle, Inbox, Loader2 } from "lucide-react";

export function LoadingSpinner({ label = "Loading data..." }) {
  return (
    <div className="theme-card flex flex-col items-center justify-center px-6 py-12 text-center shadow-xs">
      <Loader2 className="h-7 w-7 animate-spin text-brand" />
      <p className="mt-3 text-sm font-medium text-charcoal">{label}</p>
    </div>
  );
}

export function ErrorAlert({ message, onRetry }) {
  if (!message) return null;

  return (
    <div
      role="alert"
      className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#E3B2B2] bg-[#FAEBEB] px-4 py-3 text-sm font-medium text-[#7D2020]"
    >
      <div className="flex items-center gap-2.5">
        <AlertCircle className="h-4 w-4 shrink-0 text-[#B83232]" />
        <span>{message}</span>
      </div>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="rounded-lg border border-[#E3B2B2] bg-white px-3 py-1 text-xs font-semibold text-[#7D2020] hover:bg-[#F5F2F7]"
        >
          Retry
        </button>
      )}
    </div>
  );
}

export function EmptyState({ icon: Icon = Inbox, title, description, action }) {
  return (
    <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-line bg-white px-6 py-12 text-center">
      <div className="flex h-12 w-12 items-center justify-center rounded-full bg-lavender text-charcoal">
        <Icon className="h-6 w-6" />
      </div>
      <h3 className="mt-3 text-sm font-semibold text-charcoal">{title}</h3>
      {description && (
        <p className="mt-1 max-w-md text-sm text-muted">{description}</p>
      )}
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}
