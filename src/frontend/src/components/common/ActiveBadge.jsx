export default function ActiveBadge({
  active,
  activeLabel = "Active",
  inactiveLabel = "Inactive",
}) {
  const style = active
    ? "bg-[#E9F4EE] text-[#1D5432] ring-1 ring-[#A6D3B7]"
    : "bg-[#FAEBEB] text-[#7D2020] ring-1 ring-[#E3B2B2]";
  const dot = active ? "bg-[#2B7A4B]" : "bg-[#B83232]";

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium ${style}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${dot}`} />
      {active ? activeLabel : inactiveLabel}
    </span>
  );
}
