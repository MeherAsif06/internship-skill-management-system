import { getProficiencyStyle } from "../../utils/formatters";

export default function ProficiencyBadge({ level }) {
  return (
    <span
      className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${getProficiencyStyle(
        level
      )}`}
    >
      {level}
    </span>
  );
}
