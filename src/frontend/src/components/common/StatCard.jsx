export default function StatCard({
  title,
  value,
  subtitle,
  icon: Icon,
  accent = "purple",
}) {
  const accentStyles = {
    purple: "bg-lavender text-charcoal",
    charcoal: "bg-charcoal text-white",
    brand: "bg-brand text-white",
    emerald: "bg-[#E9F4EE] text-[#1D5432]",
  };

  return (
    <div className="theme-card p-5 shadow-xs transition-colors hover:border-brand">
      <div className="flex items-start justify-between gap-4">
        <div>
          <p className="text-sm font-semibold text-muted">{title}</p>
          <p className="mt-2 text-3xl font-bold tracking-tight text-ink">
            {value}
          </p>
          {subtitle && (
            <p className="mt-1.5 text-xs font-medium text-muted">{subtitle}</p>
          )}
        </div>
        {Icon && (
          <div
            className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl ${
              accentStyles[accent] || accentStyles.purple
            }`}
          >
            <Icon className="h-5 w-5" />
          </div>
        )}
      </div>
    </div>
  );
}
