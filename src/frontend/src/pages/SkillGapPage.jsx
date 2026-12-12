
import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import {
  ArrowLeft,
  CheckCircle2,
  Target,
  TrendingUp,
  XCircle,
} from "lucide-react";

import { extractErrorMessage } from "../api/client";
import { skillGapApi } from "../api/services";
import { ErrorAlert, LoadingSpinner } from "../components/common/StateViews";

export default function SkillGapPage() {
  const { internshipId } = useParams();
  const navigate = useNavigate();

  const [analysis, setAnalysis] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;

    async function loadAnalysis() {
      setLoading(true);
      setError("");

      try {
        const data = await skillGapApi.analyze(internshipId);

        if (!cancelled) {
          setAnalysis(data);
        }
      } catch (err) {
        if (!cancelled) {
          setError(
            extractErrorMessage(err, "Unable to analyze the skill gap.")
          );
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    loadAnalysis();

    return () => {
      cancelled = true;
    };
  }, [internshipId]);

  if (loading) {
    return <LoadingSpinner label="Analyzing your skills..." />;
  }

  return (
    <div className="space-y-6">
      <button
        type="button"
        onClick={() => navigate("/internships")}
        className="inline-flex items-center gap-2 text-sm font-semibold text-brand hover:text-brand-hover"
      >
        <ArrowLeft className="h-4 w-4" />
        Back to Internships
      </button>

      <header>
        <h1 className="text-2xl font-bold tracking-tight text-charcoal">
          Skill Gap Analysis
        </h1>
        <p className="mt-1 text-sm text-muted">
          Compare your saved skills with the technical skills identified in
          this internship description.
        </p>
      </header>

      {error && <ErrorAlert message={error} />}

      {analysis && (
        <>
          <section className="theme-card p-5 shadow-xs">
            <p className="text-xs font-semibold uppercase tracking-wider text-muted">
              Selected Internship
            </p>
            <h2 className="mt-2 text-lg font-bold text-charcoal">
              {analysis.internship_title}
            </h2>
            <p className="mt-1 text-sm text-muted">{analysis.company}</p>
          </section>

          {analysis.match_percentage === null ? (
            <section className="theme-card p-6 text-center shadow-xs">
              <Target className="mx-auto h-10 w-10 text-muted" />
              <h2 className="mt-3 text-lg font-semibold text-charcoal">
                Not Enough Information
              </h2>
              <p className="mt-2 text-sm text-muted">{analysis.message}</p>
            </section>
          ) : (
            <>
              <section className="theme-card p-6 shadow-xs">
                <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
                  <div>
                    <p className="text-xs font-semibold uppercase tracking-wider text-muted">
                      Overall Skill Match
                    </p>
                    <p className="mt-2 text-4xl font-bold text-brand">
                      {analysis.match_percentage}%
                    </p>
                    <p className="mt-1 text-sm text-muted">
                      {analysis.matched_skills.length} out of{" "}
                      {analysis.identified_skills.length} identified skills
                      matched.
                    </p>
                  </div>

                  <div className="flex h-20 w-20 items-center justify-center rounded-full bg-lavender">
                    <TrendingUp className="h-9 w-9 text-brand" />
                  </div>
                </div>

                <div className="mt-5 h-3 overflow-hidden rounded-full bg-surface">
                  <div
                    className="h-full rounded-full bg-brand transition-all"
                    style={{
                      width: `${analysis.match_percentage}%`,
                    }}
                  />
                </div>
              </section>

              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <section className="theme-card p-5 shadow-xs">
                  <div className="flex items-center gap-2">
                    <CheckCircle2 className="h-5 w-5 text-[#2B7A4B]" />
                    <h2 className="font-semibold text-charcoal">
                      Matched Skills ({analysis.matched_skills.length})
                    </h2>
                  </div>

                  {analysis.matched_skills.length > 0 ? (
                    <div className="mt-4 flex flex-wrap gap-2">
                      {analysis.matched_skills.map((skill) => (
                        <span
                          key={skill}
                          className="rounded-lg border border-[#B8DEC7] bg-[#EDF8F0] px-3 py-1.5 text-xs font-semibold text-[#24643E]"
                        >
                          {skill}
                        </span>
                      ))}
                    </div>
                  ) : (
                    <p className="mt-4 text-sm text-muted">
                      No matching skills found. Add relevant skills to your
                      Skill Management profile.
                    </p>
                  )}
                </section>

                <section className="theme-card p-5 shadow-xs">
                  <div className="flex items-center gap-2">
                    <XCircle className="h-5 w-5 text-[#B45353]" />
                    <h2 className="font-semibold text-charcoal">
                      Missing Skills ({analysis.missing_skills.length})
                    </h2>
                  </div>

                  {analysis.missing_skills.length > 0 ? (
                    <div className="mt-4 flex flex-wrap gap-2">
                      {analysis.missing_skills.map((skill) => (
                        <span
                          key={skill}
                          className="rounded-lg border border-[#E7C3C3] bg-[#FDF0F0] px-3 py-1.5 text-xs font-semibold text-[#923B3B]"
                        >
                          {skill}
                        </span>
                      ))}
                    </div>
                  ) : (
                    <p className="mt-4 text-sm text-muted">
                      Excellent! No identified skill gaps for this internship.
                    </p>
                  )}
                </section>
              </div>

              <section className="theme-card p-5 shadow-xs">
                <h2 className="font-semibold text-charcoal">
                  All Identified Internship Skills
                </h2>
                <p className="mt-1 text-xs text-muted">
                  Technical skills detected in the internship description.
                </p>

                <div className="mt-4 flex flex-wrap gap-2">
                  {analysis.identified_skills.map((skill) => (
                    <span
                      key={skill}
                      className="rounded-lg border border-line bg-surface px-3 py-1.5 text-xs font-medium text-charcoal"
                    >
                      {skill}
                    </span>
                  ))}
                </div>
              </section>

              <p className="text-xs text-muted">{analysis.message}</p>
            </>
          )}
        </>
      )}
    </div>
  );
}
