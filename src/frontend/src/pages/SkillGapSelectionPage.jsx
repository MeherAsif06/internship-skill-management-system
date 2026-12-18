
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowRight, Building2, Target } from "lucide-react";

import { extractErrorMessage } from "../api/client";
import { internshipsApi } from "../api/services";
import {
  EmptyState,
  ErrorAlert,
  LoadingSpinner,
} from "../components/common/StateViews";

export default function SkillGapSelectionPage() {
  const navigate = useNavigate();

  const [internships, setInternships] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;

    async function loadInternships() {
      try {
        const data = await internshipsApi.list();

        if (!cancelled) {
          setInternships(data);
        }
      } catch (err) {
        if (!cancelled) {
          setError(
            extractErrorMessage(err, "Unable to load your internships.")
          );
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    loadInternships();

    return () => {
      cancelled = true;
    };
  }, []);

  if (loading) {
    return <LoadingSpinner label="Loading your internships..." />;
  }

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-bold tracking-tight text-charcoal">
          Skill Gap Analysis
        </h1>
        <p className="mt-1 text-sm text-muted">
          Select an internship to compare its required technical skills with
          the skills saved in your profile.
        </p>
      </header>

      {error && <ErrorAlert message={error} />}

      {!error && internships.length === 0 && (
        <EmptyState
          title="No internships available"
          description="Find internships first. They will appear here when you search for them."
          actionLabel="Find Internships"
          onAction={() => navigate("/internships")}
        />
      )}

      {internships.length > 0 && (
        <div className="grid grid-cols-1 gap-4">
          {internships.map((internship) => (
            <section
              key={internship.id}
              className="theme-card flex flex-col gap-4 p-5 shadow-xs sm:flex-row sm:items-center sm:justify-between"
            >
              <div className="min-w-0">
                <h2 className="font-semibold text-charcoal">
                  {internship.title}
                </h2>

                <p className="mt-1 flex items-center gap-2 text-sm text-muted">
                  <Building2 className="h-4 w-4 shrink-0" />
                  {internship.company}
                </p>

                {internship.location && (
                  <p className="mt-1 text-xs text-muted">
                    {internship.location}
                  </p>
                )}
              </div>

              <button
                type="button"
                onClick={() => navigate(`/skill-gap/${internship.id}`)}
                className="inline-flex shrink-0 items-center justify-center gap-2 rounded-xl bg-brand px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-brand-hover"
              >
                <Target className="h-4 w-4" />
                Analyze Skills
                <ArrowRight className="h-4 w-4" />
              </button>
            </section>
          ))}
        </div>
      )}
    </div>
  );
}
