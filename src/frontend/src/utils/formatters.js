export const PROFICIENCY_LEVELS = ["Beginner", "Intermediate", "Advanced", "Expert"];

export const SKILL_CATEGORIES = [
  "Programming",
  "Backend",
  "Frontend",
  "Database",
  "Data & Scraping",
  "DevOps & Tools",
  "Soft Skills",
  "Other",
];

export const APPLICATION_STATUSES = [
  "Pending",
  "Under Review",
  "Accepted",
  "Rejected",
];

export function formatDate(isoString) {
  if (!isoString) return "—";
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return "—";
  return date.toLocaleDateString("en-US", {
    year: "numeric",
    month: "short",
    day: "numeric",
  });
}

export function getStatusStyle(status) {
  switch (status) {
    case "Pending":
      return {
        badge: "bg-[#FBF4E4] text-[#6B4605] ring-1 ring-[#E2C485]",
        dot: "bg-[#B7791F]",
      };
    case "Under Review":
      return {
        badge: "bg-lavender text-charcoal ring-1 ring-brand/40",
        dot: "bg-brand",
      };
    case "Accepted":
      return {
        badge: "bg-[#E9F4EE] text-[#1D5432] ring-1 ring-[#A6D3B7]",
        dot: "bg-[#2B7A4B]",
      };
    case "Rejected":
      return {
        badge: "bg-[#FAEBEB] text-[#7D2020] ring-1 ring-[#E3B2B2]",
        dot: "bg-[#B83232]",
      };
    default:
      return {
        badge: "bg-surface text-charcoal ring-1 ring-line",
        dot: "bg-muted",
      };
  }
}

export function getProficiencyStyle(level) {
  switch (level) {
    case "Beginner":
      return "bg-surface text-charcoal ring-1 ring-line";
    case "Intermediate":
      return "bg-lavender text-charcoal ring-1 ring-brand/35";
    case "Advanced":
      return "bg-brand text-white";
    case "Expert":
      return "bg-charcoal text-white";
    default:
      return "bg-surface text-charcoal ring-1 ring-line";
  }
}
