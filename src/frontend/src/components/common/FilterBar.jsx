import { Search } from "lucide-react";

/** Search box plus optional <select> filters used by the admin list pages. */
export default function FilterBar({
  search,
  onSearchChange,
  searchPlaceholder = "Search...",
  filters = [],
}) {
  return (
    <div className="theme-card flex flex-wrap items-center gap-3 p-4 shadow-xs">
      <div className="relative min-w-[220px] flex-1">
        <Search className="pointer-events-none absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-muted" />
        <input
          type="search"
          value={search}
          onChange={(event) => onSearchChange(event.target.value)}
          placeholder={searchPlaceholder}
          className="theme-input w-full py-2.5 pr-3 pl-9 text-sm"
        />
      </div>
      {filters.map((filter) => (
        <select
          key={filter.label}
          aria-label={filter.label}
          value={filter.value}
          onChange={(event) => filter.onChange(event.target.value)}
          className="theme-input px-3 py-2.5 text-sm"
        >
          {filter.options.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
      ))}
    </div>
  );
}
