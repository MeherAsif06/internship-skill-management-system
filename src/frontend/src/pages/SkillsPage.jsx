import { useCallback, useEffect, useMemo, useState } from "react";
import { Award, Edit3, Plus, Search, Trash2, X } from "lucide-react";

import { extractErrorMessage } from "../api/client";
import { skillsApi } from "../api/services";
import ConfirmDialog from "../components/common/ConfirmDialog";
import ProficiencyBadge from "../components/common/ProficiencyBadge";
import { EmptyState, ErrorAlert, LoadingSpinner } from "../components/common/StateViews";
import {
  formatDate,
  PROFICIENCY_LEVELS,
  SKILL_CATEGORIES,
} from "../utils/formatters";

const INITIAL_FORM = {
  name: "",
  category: "Programming",
  proficiency_level: "Intermediate",
};

export default function SkillsPage() {
  const [skills, setSkills] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [formError, setFormError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const [form, setForm] = useState(INITIAL_FORM);
  const [editingSkill, setEditingSkill] = useState(null);

  const [searchQuery, setSearchQuery] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("All");
  const [levelFilter, setLevelFilter] = useState("All");

  const [skillToDelete, setSkillToDelete] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const loadSkills = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await skillsApi.list();
      setSkills(data);
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to load skills."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadSkills();
  }, [loadSkills]);

  const availableCategories = useMemo(() => {
    const existing = skills.map((s) => s.category);
    return Array.from(new Set([...SKILL_CATEGORIES, ...existing]));
  }, [skills]);

  const filteredSkills = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return skills.filter((skill) => {
      const matchesSearch =
        !q ||
        skill.name.toLowerCase().includes(q) ||
        skill.category.toLowerCase().includes(q);
      const matchesCategory =
        categoryFilter === "All" || skill.category === categoryFilter;
      const matchesLevel =
        levelFilter === "All" || skill.proficiency_level === levelFilter;
      return matchesSearch && matchesCategory && matchesLevel;
    });
  }, [skills, searchQuery, categoryFilter, levelFilter]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setFormError("");

    const trimmedName = form.name.trim();
    if (!trimmedName) {
      setFormError("Please enter a skill name.");
      return;
    }

    setSubmitting(true);
    try {
      if (editingSkill) {
        const updated = await skillsApi.update(editingSkill.id, {
          name: trimmedName,
          category: form.category,
          proficiency_level: form.proficiency_level,
        });
        setSkills((prev) =>
          prev.map((item) => (item.id === updated.id ? updated : item))
        );
        setEditingSkill(null);
      } else {
        const created = await skillsApi.create({
          name: trimmedName,
          category: form.category,
          proficiency_level: form.proficiency_level,
        });
        setSkills((prev) => [created, ...prev]);
      }
      setForm(INITIAL_FORM);
    } catch (err) {
      setFormError(extractErrorMessage(err, "Could not save skill."));
    } finally {
      setSubmitting(false);
    }
  };

  const handleStartEdit = (skill) => {
    setEditingSkill(skill);
    setForm({
      name: skill.name,
      category: skill.category,
      proficiency_level: skill.proficiency_level,
    });
    setFormError("");
  };

  const handleCancelEdit = () => {
    setEditingSkill(null);
    setForm(INITIAL_FORM);
    setFormError("");
  };

  const handleConfirmDelete = async () => {
    if (!skillToDelete) return;
    setDeleting(true);
    setError("");
    try {
      await skillsApi.remove(skillToDelete.id);
      setSkills((prev) => prev.filter((item) => item.id !== skillToDelete.id));
      if (editingSkill?.id === skillToDelete.id) {
        handleCancelEdit();
      }
      setSkillToDelete(null);
    } catch (err) {
      setError(extractErrorMessage(err, "Could not delete skill."));
    } finally {
      setDeleting(false);
    }
  };

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-bold tracking-tight text-charcoal">
          Skill Management
        </h1>
        <p className="mt-1 text-sm text-muted">
          Add, edit, organize, and track your personal technical and soft skills.
        </p>
      </header>

      {/* Add / Edit Skill Form */}
      <section className="theme-card p-6 shadow-xs">
        <div className="flex items-center justify-between">
          <h2 className="text-base font-semibold text-charcoal">
            {editingSkill ? `Edit Skill: ${editingSkill.name}` : "Add New Skill"}
          </h2>
          {editingSkill && (
            <button
              type="button"
              onClick={handleCancelEdit}
              className="btn-theme-secondary inline-flex items-center gap-1 px-2.5 py-1 text-xs"
            >
              <X className="h-3.5 w-3.5" />
              Cancel edit
            </button>
          )}
        </div>

        {formError && (
          <div className="mt-4">
            <ErrorAlert message={formError} />
          </div>
        )}

        <form
          onSubmit={handleSubmit}
          className="mt-4 grid grid-cols-1 gap-4 md:grid-cols-4"
        >
          <div>
            <label
              htmlFor="skill-name"
              className="block text-xs font-semibold tracking-wide text-charcoal uppercase"
            >
              Skill Name
            </label>
            <input
              id="skill-name"
              type="text"
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              placeholder="e.g., Python, React, SQL"
              maxLength={100}
              className="theme-input mt-1.5 w-full px-3.5 py-2.5 text-sm"
            />
          </div>

          <div>
            <label
              htmlFor="skill-category"
              className="block text-xs font-semibold tracking-wide text-charcoal uppercase"
            >
              Category
            </label>
            <select
              id="skill-category"
              value={form.category}
              onChange={(e) => setForm({ ...form, category: e.target.value })}
              className="theme-input mt-1.5 w-full px-3.5 py-2.5 text-sm"
            >
              {availableCategories.map((cat) => (
                <option key={cat} value={cat}>
                  {cat}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label
              htmlFor="skill-proficiency"
              className="block text-xs font-semibold tracking-wide text-charcoal uppercase"
            >
              Proficiency Level
            </label>
            <select
              id="skill-proficiency"
              value={form.proficiency_level}
              onChange={(e) =>
                setForm({ ...form, proficiency_level: e.target.value })
              }
              className="theme-input mt-1.5 w-full px-3.5 py-2.5 text-sm"
            >
              {PROFICIENCY_LEVELS.map((level) => (
                <option key={level} value={level}>
                  {level}
                </option>
              ))}
            </select>
          </div>

          <div className="flex items-end">
            <button
              type="submit"
              disabled={submitting}
              className="btn-theme-primary inline-flex w-full items-center justify-center gap-2 px-4 py-2.5 text-sm shadow-xs"
            >
              <Plus className="h-4 w-4" />
              {submitting
                ? "Saving..."
                : editingSkill
                ? "Update Skill"
                : "Add Skill"}
            </button>
          </div>
        </form>
      </section>

      {/* Search & Filter Controls */}
      <section className="theme-card p-4 shadow-xs">
        <div className="grid grid-cols-1 gap-3 md:grid-cols-4">
          <div className="relative md:col-span-2">
            <Search className="pointer-events-none absolute top-1/2 left-3.5 h-4 w-4 -translate-y-1/2 text-muted" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search skills by name or category..."
              className="theme-input w-full py-2 pr-3.5 pl-10 text-sm"
            />
          </div>

          <select
            aria-label="Filter by category"
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
            className="theme-input px-3.5 py-2 text-sm"
          >
            <option value="All">All Categories</option>
            {availableCategories.map((cat) => (
              <option key={cat} value={cat}>
                {cat}
              </option>
            ))}
          </select>

          <select
            aria-label="Filter by proficiency"
            value={levelFilter}
            onChange={(e) => setLevelFilter(e.target.value)}
            className="theme-input px-3.5 py-2 text-sm"
          >
            <option value="All">All Proficiency Levels</option>
            {PROFICIENCY_LEVELS.map((level) => (
              <option key={level} value={level}>
                {level}
              </option>
            ))}
          </select>
        </div>
      </section>

      {error && <ErrorAlert message={error} onRetry={loadSkills} />}

      {/* Skills Table */}
      {loading ? (
        <LoadingSpinner label="Loading skills..." />
      ) : filteredSkills.length === 0 ? (
        <EmptyState
          icon={Award}
          title={skills.length === 0 ? "No skills added yet" : "No matching skills"}
          description={
            skills.length === 0
              ? "Use the form above to add your first skill."
              : "Try clearing your search text or changing the category/proficiency filter."
          }
          action={
            skills.length > 0 && (
              <button
                type="button"
                onClick={() => {
                  setSearchQuery("");
                  setCategoryFilter("All");
                  setLevelFilter("All");
                }}
                className="btn-theme-secondary px-3.5 py-1.5 text-xs"
              >
                Reset filters
              </button>
            )
          }
        />
      ) : (
        <section className="theme-card overflow-hidden shadow-xs">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-line bg-surface text-xs font-semibold text-charcoal uppercase">
                <tr>
                  <th className="px-6 py-3.5">Skill Name</th>
                  <th className="px-6 py-3.5">Category</th>
                  <th className="px-6 py-3.5">Proficiency</th>
                  <th className="px-6 py-3.5">Last Updated</th>
                  <th className="px-6 py-3.5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {filteredSkills.map((skill) => (
                  <tr key={skill.id} className="hover:bg-surface/70">
                    <td className="px-6 py-3.5 font-semibold text-ink">
                      {skill.name}
                    </td>
                    <td className="px-6 py-3.5 text-muted">{skill.category}</td>
                    <td className="px-6 py-3.5">
                      <ProficiencyBadge level={skill.proficiency_level} />
                    </td>
                    <td className="px-6 py-3.5 text-muted">
                      {formatDate(skill.updated_at)}
                    </td>
                    <td className="px-6 py-3.5 text-right">
                      <div className="inline-flex items-center gap-1.5">
                        <button
                          type="button"
                          onClick={() => handleStartEdit(skill)}
                          className="btn-theme-secondary inline-flex items-center gap-1 px-2.5 py-1.5 text-xs"
                        >
                          <Edit3 className="h-3.5 w-3.5" />
                          Edit
                        </button>
                        <button
                          type="button"
                          onClick={() => setSkillToDelete(skill)}
                          className="inline-flex items-center gap-1 rounded-xl border border-[#E3B2B2] bg-[#FAEBEB] px-2.5 py-1.5 text-xs font-semibold text-[#7D2020] hover:bg-[#F3D8D8]"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                          Delete
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      <ConfirmDialog
        open={Boolean(skillToDelete)}
        title="Delete Skill"
        message={`Are you sure you want to remove "${skillToDelete?.name}" from your skill list?`}
        confirmLabel="Delete Skill"
        loading={deleting}
        onConfirm={handleConfirmDelete}
        onCancel={() => setSkillToDelete(null)}
      />
    </div>
  );
}
