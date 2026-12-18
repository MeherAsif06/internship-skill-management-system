
import { useCallback, useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Building2,
  Check,
  CheckCircle2,
  ExternalLink,
  Layers,
  Loader2,
  MapPin,
  Search,
  Send,
  Target,
  X,
} from "lucide-react";

import { extractErrorMessage } from "../api/client";
import { applicationsApi, internshipsApi } from "../api/services";
import StatusBadge from "../components/common/StatusBadge";
import { EmptyState, ErrorAlert, LoadingSpinner } from "../components/common/StateViews";

function todayDateInput() {
  return new Date().toISOString().slice(0, 10);
}

export default function FindInternshipsPage() {
  const navigate = useNavigate();

  const [categoryGroups, setCategoryGroups] = useState([]);
  const [availableCities, setAvailableCities] = useState([
    "Peshawar",
    "Islamabad",
    "Lahore",
  ]);

  const [selectedCategories, setSelectedCategories] = useState([
    "Software & Web Development",
  ]);
  const [selectedSubcategories, setSelectedSubcategories] = useState([
    "Frontend Development",
    "Backend Development",
    "Python Development",
  ]);
  const [subcategoryQuery, setSubcategoryQuery] = useState("");
  const [selectedCities, setSelectedCities] = useState(["Islamabad", "Lahore"]);

  const [results, setResults] = useState([]);
  const [applications, setApplications] = useState([]);
  const [hasSearched, setHasSearched] = useState(false);
  const [outcomeStatus, setOutcomeStatus] = useState("");
  const [outcomeMessage, setOutcomeMessage] = useState("");
  const [sourceStatuses, setSourceStatuses] = useState([]);

  const [loadingOptions, setLoadingOptions] = useState(true);
  const [searching, setSearching] = useState(false);
  const [error, setError] = useState("");
  const [warnings, setWarnings] = useState([]);

  // Apply modal state
  const [applyingInternship, setApplyingInternship] = useState(null);
  const [appliedDate, setAppliedDate] = useState(todayDateInput);
  const [notes, setNotes] = useState("");
  const [submittingApply, setSubmittingApply] = useState(false);
  const [applyError, setApplyError] = useState("");

  const loadOptionsAndApps = useCallback(async () => {
    setLoadingOptions(true);
    setError("");

    try {
      const [optionsData, appList] = await Promise.all([
        internshipsApi.getSearchOptions(),
        applicationsApi.list(),
      ]);

      setCategoryGroups(optionsData.categories || []);
      setAvailableCities(optionsData.cities || ["Peshawar", "Islamabad", "Lahore"]);
      setApplications(appList || []);
    } catch (err) {
      setError(
        extractErrorMessage(err, "Unable to load internship search options.")
      );
    } finally {
      setLoadingOptions(false);
    }
  }, []);

  useEffect(() => {
    loadOptionsAndApps();
  }, [loadOptionsAndApps]);

  const appliedByInternshipId = useMemo(() => {
    const map = new Map();

    for (const app of applications) {
      map.set(app.internship_id, app);
    }

    return map;
  }, [applications]);

  const activeCategoryGroups = useMemo(() => {
    const selectedSet = new Set(selectedCategories);
    return categoryGroups.filter((group) => selectedSet.has(group.name));
  }, [categoryGroups, selectedCategories]);

  const filteredCategoryGroups = useMemo(() => {
    const q = subcategoryQuery.trim().toLowerCase();

    if (!q) return activeCategoryGroups;

    return activeCategoryGroups
      .map((group) => ({
        name: group.name,
        subcategories: group.subcategories.filter((sub) =>
          sub.toLowerCase().includes(q)
        ),
      }))
      .filter((group) => group.subcategories.length > 0);
  }, [activeCategoryGroups, subcategoryQuery]);

  const visibleSubcategories = useMemo(() => {
    return filteredCategoryGroups.flatMap((group) => group.subcategories);
  }, [filteredCategoryGroups]);

  const toggleMainCategory = (categoryName) => {
    const group = categoryGroups.find((g) => g.name === categoryName);
    const groupSubs = new Set(group?.subcategories || []);

    if (selectedCategories.includes(categoryName)) {
      setSelectedCategories((prev) => prev.filter((c) => c !== categoryName));

      setSelectedSubcategories((prev) =>
        prev.filter((sub) => !groupSubs.has(sub))
      );
    } else {
      setSelectedCategories((prev) => [...prev, categoryName]);
    }
  };

  const toggleSubcategory = (subcategoryName) => {
    setSelectedSubcategories((prev) =>
      prev.includes(subcategoryName)
        ? prev.filter((item) => item !== subcategoryName)
        : [...prev, subcategoryName]
    );
  };

  const handleSelectAllVisibleSubcategories = () => {
    setSelectedSubcategories((prev) =>
      Array.from(new Set([...prev, ...visibleSubcategories]))
    );
  };

  const handleClearVisibleSubcategories = () => {
    const visibleSet = new Set(visibleSubcategories);

    setSelectedSubcategories((prev) =>
      prev.filter((sub) => !visibleSet.has(sub))
    );
  };

  const toggleCity = (cityName) => {
    setSelectedCities((prev) =>
      prev.includes(cityName)
        ? prev.filter((item) => item !== cityName)
        : [...prev, cityName]
    );
  };

  const handleFindInternships = async (e) => {
    e.preventDefault();
    setError("");
    setWarnings([]);

    if (selectedCategories.length === 0) {
      setError("Please select at least one main internship category.");
      return;
    }

    if (selectedSubcategories.length === 0) {
      setError("Please select at least one internship subcategory.");
      return;
    }

    if (selectedCities.length === 0) {
      setError(
        "Please select at least one city (Peshawar, Islamabad, or Lahore)."
      );
      return;
    }

    setSearching(true);

    try {
      const data = await internshipsApi.search({
        categories: selectedCategories,
        subcategories: selectedSubcategories,
        cities: selectedCities,
        limit_per_source: 15,
      });

      setResults(data.internships || []);
      setWarnings(data.warnings || []);
      setOutcomeStatus(data.outcome_status || "");
      setOutcomeMessage(data.outcome_message || "");
      setSourceStatuses(data.source_statuses || []);
      setHasSearched(true);
    } catch (err) {
      setError(
        extractErrorMessage(err, "Unable to search internships right now.")
      );
    } finally {
      setSearching(false);
    }
  };

  const openApplyModal = (internship) => {
    setApplyingInternship(internship);
    setAppliedDate(todayDateInput());
    setNotes("");
    setApplyError("");
  };

  const handleSubmitApply = async (e) => {
    e.preventDefault();

    if (!applyingInternship) return;

    setSubmittingApply(true);
    setApplyError("");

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
      setApplyError(extractErrorMessage(err, "Could not record application."));
    } finally {
      setSubmittingApply(false);
    }
  };

  if (loadingOptions) {
    return <LoadingSpinner label="Preparing internship search..." />;
  }

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-bold tracking-tight text-charcoal">
          Find Internships
        </h1>

        <p className="mt-1 text-sm text-muted">
          Select career categories, specific subcategories, and cities to
          search genuine internship openings on demand.
        </p>
      </header>

      {error && <ErrorAlert message={error} />}

      {/* Search Criteria Card */}
      <form
        onSubmit={handleFindInternships}
        className="theme-card space-y-6 p-6 shadow-xs"
      >
        {/* 1. Main Categories */}
        <div>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <label className="block text-xs font-semibold tracking-wider text-charcoal uppercase">
              1. Select Main Categories ({selectedCategories.length} selected)
            </label>

            {selectedCategories.length > 0 && (
              <button
                type="button"
                disabled={searching}
                onClick={() => {
                  setSelectedCategories([]);
                  setSelectedSubcategories([]);
                }}
                className="text-xs font-semibold text-brand hover:text-brand-hover"
              >
                Clear categories
              </button>
            )}
          </div>

          <div className="mt-2.5 flex flex-wrap gap-2">
            {categoryGroups.map((group) => {
              const selected = selectedCategories.includes(group.name);

              return (
                <button
                  key={group.name}
                  type="button"
                  disabled={searching}
                  onClick={() => toggleMainCategory(group.name)}
                  className={`inline-flex items-center gap-1.5 rounded-xl border px-3.5 py-2 text-xs font-semibold transition-colors ${
                    selected
                      ? "border-brand bg-brand text-white shadow-xs"
                      : "border-line bg-white text-charcoal hover:border-brand hover:bg-lavender/50"
                  }`}
                >
                  {selected && <Check className="h-3.5 w-3.5" />}
                  <span>{group.name}</span>
                </button>
              );
            })}
          </div>
        </div>

        {/* 2. Searchable Subcategories */}
        <div className="border-t border-line pt-5">
          <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
            <label
              htmlFor="subcategory-search"
              className="block text-xs font-semibold tracking-wider text-charcoal uppercase"
            >
              2. Select Subcategories ({selectedSubcategories.length} selected)
            </label>

            {activeCategoryGroups.length > 0 && (
              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  disabled={searching || visibleSubcategories.length === 0}
                  onClick={handleSelectAllVisibleSubcategories}
                  className="btn-theme-secondary px-3 py-1.5 text-xs disabled:opacity-50"
                >
                  Select All
                </button>

                <button
                  type="button"
                  disabled={searching || selectedSubcategories.length === 0}
                  onClick={handleClearVisibleSubcategories}
                  className="btn-theme-secondary px-3 py-1.5 text-xs disabled:opacity-50"
                >
                  Clear
                </button>
              </div>
            )}
          </div>

          {activeCategoryGroups.length === 0 ? (
            <div className="mt-3 rounded-xl border border-dashed border-line bg-surface px-4 py-5 text-center text-sm text-muted">
              Select one or more main categories above to view and search their
              subcategories.
            </div>
          ) : (
            <div className="mt-3 space-y-4">
              <div className="relative">
                <Search className="pointer-events-none absolute top-1/2 left-3.5 h-4 w-4 -translate-y-1/2 text-muted" />

                <input
                  id="subcategory-search"
                  type="text"
                  value={subcategoryQuery}
                  onChange={(e) => setSubcategoryQuery(e.target.value)}
                  placeholder="Search subcategories (e.g., Frontend, Machine Learning, HR, Electrical)..."
                  className="theme-input w-full py-2 pr-9 pl-10 text-sm"
                />

                {subcategoryQuery && (
                  <button
                    type="button"
                    aria-label="Clear subcategory search"
                    onClick={() => setSubcategoryQuery("")}
                    className="absolute top-1/2 right-3 -translate-y-1/2 text-muted hover:text-charcoal"
                  >
                    <X className="h-4 w-4" />
                  </button>
                )}
              </div>

              {filteredCategoryGroups.length === 0 ? (
                <p className="rounded-xl border border-line bg-surface px-4 py-4 text-center text-xs font-medium text-muted">
                  No subcategories match “{subcategoryQuery}”.
                </p>
              ) : (
                <div className="space-y-3 rounded-xl border border-line bg-surface p-4">
                  {filteredCategoryGroups.map((group) => (
                    <div key={group.name}>
                      <p className="mb-2 flex items-center gap-1.5 text-xs font-semibold text-charcoal">
                        <Layers className="h-3.5 w-3.5 text-brand" />
                        <span>{group.name}</span>
                      </p>

                      <div className="flex flex-wrap gap-2">
                        {group.subcategories.map((sub) => {
                          const selected = selectedSubcategories.includes(sub);

                          return (
                            <button
                              key={sub}
                              type="button"
                              disabled={searching}
                              onClick={() => toggleSubcategory(sub)}
                              className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-medium transition-colors ${
                                selected
                                  ? "border-charcoal bg-charcoal text-white shadow-xs"
                                  : "border-line bg-white text-charcoal hover:border-brand hover:bg-lavender/60"
                              }`}
                            >
                              {selected && <Check className="h-3 w-3" />}
                              <span>{sub}</span>
                            </button>
                          );
                        })}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>

        {/* 3. City Selection */}
        <div className="border-t border-line pt-5">
          <label className="block text-xs font-semibold tracking-wider text-charcoal uppercase">
            3. Select Cities
          </label>

          <div className="mt-2.5 flex flex-wrap gap-2.5">
            {availableCities.map((city) => {
              const selected = selectedCities.includes(city);

              return (
                <button
                  key={city}
                  type="button"
                  disabled={searching}
                  onClick={() => toggleCity(city)}
                  className={`inline-flex items-center gap-2 rounded-xl border px-4 py-2 text-sm font-semibold transition-colors ${
                    selected
                      ? "border-charcoal bg-charcoal text-white shadow-xs"
                      : "border-line bg-white text-charcoal hover:border-brand hover:bg-lavender/50"
                  }`}
                >
                  <MapPin className="h-4 w-4" />
                  <span>{city}</span>
                </button>
              );
            })}
          </div>
        </div>

        {/* Selected Criteria Summary & Find Button */}
        <div className="space-y-3 border-t border-line pt-4">
          {selectedSubcategories.length > 0 && (
            <div className="flex flex-wrap items-center gap-1.5">
              <span className="mr-1 text-xs font-semibold text-charcoal">
                Selected Subcategories:
              </span>

              {selectedSubcategories.map((sub) => (
                <button
                  key={sub}
                  type="button"
                  onClick={() => toggleSubcategory(sub)}
                  title="Click to remove"
                  className="inline-flex items-center gap-1 rounded-full bg-lavender px-2.5 py-0.5 text-[11px] font-semibold text-charcoal hover:bg-brand hover:text-white"
                >
                  <span>{sub}</span>
                  <X className="h-3 w-3" />
                </button>
              ))}
            </div>
          )}

          <div className="flex flex-wrap items-center justify-between gap-3">
            <p className="text-xs font-medium text-muted">
              Searching{" "}
              <span className="font-semibold text-ink">
                {selectedCategories.length} category(s)
              </span>{" "}
              ·{" "}
              <span className="font-semibold text-ink">
                {selectedSubcategories.length} subcategory(s)
              </span>{" "}
              in{" "}
              <span className="font-semibold text-ink">
                {selectedCities.join(", ") || "none"}
              </span>
            </p>

            <button
              type="submit"
              disabled={searching}
              className="btn-theme-primary inline-flex items-center gap-2 px-5 py-2.5 text-sm shadow-xs"
            >
              {searching ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Searching...
                </>
              ) : (
                <>
                  <Search className="h-4 w-4" />
                  Find Internships
                </>
              )}
            </button>
          </div>
        </div>
      </form>

      {hasSearched && !searching && outcomeStatus === "source_inaccessible" && (
        <ErrorAlert
          message={outcomeMessage || "Internship sources could not be accessed."}
        />
      )}

      {hasSearched && !searching && outcomeStatus === "search_failed" && (
        <ErrorAlert
          message={outcomeMessage || "Search failed due to source errors."}
        />
      )}

      {hasSearched &&
        !searching &&
        outcomeStatus === "relevance_unverified" && (
          <div className="rounded-xl border border-[#E2C485] bg-[#FBF4E4] px-4 py-3 text-xs font-medium text-[#6B4605]">
            {outcomeMessage}
          </div>
        )}

      {hasSearched &&
        !searching &&
        warnings.length > 0 &&
        outcomeStatus === "no_matches" && (
          <div className="rounded-xl border border-[#E2C485] bg-[#FBF4E4] px-4 py-3 text-xs font-medium text-[#6B4605]">
            Accessible sources returned no matching internships. Note:{" "}
            {warnings.join(" | ")}
          </div>
        )}

      {/* Search Results */}
      {searching ? (
        <LoadingSpinner label="Searching legitimate internship boards for your selected subcategories and cities..." />
      ) : !hasSearched ? (
        <EmptyState
          icon={Search}
          title="Ready to search internships"
          description="Select categories, subcategories, and cities above, then click Find Internships to view live opportunities."
        />
      ) : results.length === 0 ? (
        <EmptyState
          icon={Search}
          title={
            outcomeStatus === "source_inaccessible"
              ? "Sources currently inaccessible"
              : outcomeStatus === "search_failed"
              ? "Search failed"
              : "No matching internships found."
          }
          description={
            outcomeStatus === "source_inaccessible" ||
            outcomeStatus === "search_failed"
              ? outcomeMessage
              : `No live opportunities matched ${selectedSubcategories.join(
                  ", "
                )} in ${selectedCities.join(", ")}. Try selecting additional subcategories or cities.`
          }
        />
      ) : (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-base font-semibold text-charcoal">
              Matching Internships ({results.length})
            </h2>

            {sourceStatuses.length > 0 && (
              <p className="text-xs font-medium text-muted">
                Sources checked:{" "}
                {sourceStatuses
                  .filter((s) => s.status === "accessible")
                  .map((s) => s.source_name)
                  .join(", ")}
              </p>
            )}
          </div>

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            {results.map((internship) => {
              const existingApp = appliedByInternshipId.get(internship.id);

              const matchedTags = internship.required_skills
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
                        <h3 className="text-base font-semibold text-charcoal">
                          {internship.title}
                        </h3>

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

                    {internship.deadline_text && (
                      <p
                        className={`mt-2 text-xs font-semibold ${
                          internship.is_potentially_expired
                            ? "text-[#7D2020]"
                            : "text-charcoal"
                        }`}
                      >
                        {internship.is_potentially_expired
                          ? `Potentially Expired (Deadline: ${internship.deadline_text})`
                          : `Apply by: ${internship.deadline_text}`}
                      </p>
                    )}

                    {matchedTags.length > 0 && (
                      <div className="mt-3 flex flex-wrap gap-1.5">
                        {matchedTags.map((tag) => (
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

                  {/* Internship Card Actions */}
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

                    <div className="flex flex-wrap items-center gap-2">
                      {/* Skill Gap Analysis Button */}
                      <button
                        type="button"
                        onClick={() =>
                          navigate(`/skill-gap/${internship.id}`)
                        }
                        className="inline-flex items-center gap-1.5 rounded-xl border border-brand px-3.5 py-2 text-xs font-semibold text-brand transition hover:bg-lavender"
                      >
                        <Target className="h-3.5 w-3.5" />
                        Analyze Skill Gap
                      </button>

                      {/* Existing Application Status / Track Button */}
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
                          Track / Apply
                        </button>
                      )}
                    </div>
                  </div>
                </article>
              );
            })}
          </div>
        </div>
      )}

      {/* Apply / Track Modal */}
      {applyingInternship && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-charcoal/50 p-4 backdrop-blur-[1px]">
          <div className="w-full max-w-lg rounded-2xl border border-line bg-white p-6 shadow-xl">
            <h3 className="text-lg font-semibold text-charcoal">
              Apply &amp; Track Internship
            </h3>

            <p className="mt-1 text-sm text-muted">
              <span className="font-semibold text-ink">
                {applyingInternship.title}
              </span>{" "}
              at {applyingInternship.company}
            </p>

            {applyError && (
              <div className="mt-4">
                <ErrorAlert message={applyError} />
              </div>
            )}

            <form onSubmit={handleSubmitApply} className="mt-4 space-y-4">
              <div>
                <label
                  htmlFor="find-applied-date"
                  className="block text-xs font-semibold tracking-wide text-charcoal uppercase"
                >
                  Application Date
                </label>

                <input
                  id="find-applied-date"
                  type="date"
                  value={appliedDate}
                  onChange={(e) => setAppliedDate(e.target.value)}
                  required
                  className="theme-input mt-1.5 w-full px-3.5 py-2 text-sm"
                />
              </div>

              <div>
                <label
                  htmlFor="find-application-notes"
                  className="block text-xs font-semibold tracking-wide text-charcoal uppercase"
                >
                  Notes (Optional)
                </label>

                <textarea
                  id="find-application-notes"
                  rows={3}
                  maxLength={1000}
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  placeholder="e.g., Applied on original posting with CV."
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
                  {submittingApply ? "Saving..." : "Save Application"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
