import { useState } from "react";
import { NavLink, useLocation } from "react-router-dom";
import {
  Award,
  Briefcase,
  Building2,
  ClipboardList,
  GraduationCap,
  LayoutDashboard,
  LogOut,
  Menu,
  Search,
  ShieldCheck,
  Target,
  User,
  Users,
  X,
} from "lucide-react";

const NAV_ITEMS = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/skills", label: "Skill Management", icon: Award },
  { to: "/internships", label: "Find Internships", icon: Search },
  { to: "/skill-gap", label: "Skill Gap Analysis", icon: Target },
  { to: "/applications", label: "My Applications", icon: Briefcase },
];

const ADMIN_NAV_ITEMS = [
  { to: "/admin", label: "Overview", icon: ShieldCheck, end: true },
  { to: "/admin/users", label: "Users", icon: Users },
  { to: "/admin/internships", label: "Internships", icon: Building2 },
  { to: "/admin/applications", label: "Applications", icon: ClipboardList },
];

const ROUTE_TITLES = {
  "/admin": "Admin Dashboard",
  "/admin/users": "User Management",
  "/admin/internships": "Internship Management",
  "/admin/applications": "Application Monitoring",
  "/skill-gap": "Skill Gap Analysis",
  "/": "Student Dashboard",
  "/skills": "Skill Management",
  "/internships": "Find Internships",
  "/applications": "My Applications",
};

export default function AppLayout({ student, onLogout, children }) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const location = useLocation();
  const pageTitle = ROUTE_TITLES[location.pathname] || "SkillBridge";
  const isAdmin = student.role === "admin";
  const navItems = isAdmin ? ADMIN_NAV_ITEMS : NAV_ITEMS;

  const sidebarContent = (
    <div className="flex h-full flex-col justify-between bg-brand px-4 py-6 text-white">
      <div>
        <div className="flex items-center gap-3 px-2">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-charcoal text-white shadow-xs">
            <GraduationCap className="h-5 w-5" />
          </div>
          <div>
            <p className="text-sm font-bold tracking-tight text-white">
              SkillBridge
            </p>
            <p className="text-xs text-surface">Career &amp; Internship Hub</p>
          </div>
        </div>

        <div className="mt-8">
          <p className="px-3 text-[11px] font-semibold tracking-wider text-lavender uppercase">
            {isAdmin ? "Admin Workspace" : "Student Workspace"}
          </p>
          <nav className="mt-2.5 space-y-1.5">
            {navItems.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.end}
                  onClick={() => setMobileOpen(false)}
                  className={({ isActive }) =>
                    `flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-colors ${
                      isActive
                        ? "bg-charcoal text-white shadow-xs"
                        : "text-white hover:bg-brand-hover"
                    }`
                  }
                >
                  <Icon className="h-4 w-4 shrink-0" />
                  <span>{item.label}</span>
                </NavLink>
              );
            })}
          </nav>
        </div>
      </div>

      <div className="rounded-xl border border-white/15 bg-charcoal p-3.5 text-white">
        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-brand text-white">
            <User className="h-4 w-4" />
          </div>
          <div className="min-w-0">
            <p className="truncate text-xs font-semibold text-white">
              {student.full_name}
            </p>
            <p className="truncate text-[11px] text-lavender">{student.email}</p>
          </div>
        </div>
        <button
          type="button"
          onClick={onLogout}
          className="mt-3 inline-flex w-full items-center justify-center gap-1.5 rounded-lg bg-brand px-3 py-2 text-xs font-semibold text-white transition-colors hover:bg-brand-hover"
        >
          <LogOut className="h-3.5 w-3.5" />
          Sign Out
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-surface lg:flex">
      {/* Desktop Sidebar */}
      <aside className="hidden w-64 shrink-0 border-r border-brand-hover bg-brand lg:block">
        <div className="sticky top-0 h-screen">{sidebarContent}</div>
      </aside>

      {/* Mobile Header + Drawer */}
      <div className="sticky top-0 z-30 flex items-center justify-between bg-brand px-4 py-3 text-white shadow-xs lg:hidden">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-charcoal text-white">
            <GraduationCap className="h-4 w-4" />
          </div>
          <span className="text-sm font-bold text-white">SkillBridge</span>
        </div>
        <button
          type="button"
          onClick={() => setMobileOpen(!mobileOpen)}
          aria-label="Toggle navigation"
          className="rounded-lg bg-charcoal p-2 text-white hover:bg-charcoal/90"
        >
          {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>

      {mobileOpen && (
        <div className="fixed inset-0 z-40 flex lg:hidden">
          <div className="w-64 bg-brand shadow-xl">{sidebarContent}</div>
          <div
            className="flex-1 bg-charcoal/45"
            onClick={() => setMobileOpen(false)}
          />
        </div>
      )}

      {/* Main Content Area + Top Navbar */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="hidden border-b border-line bg-white px-6 py-3.5 lg:flex lg:items-center lg:justify-between">
          <div>
            <p className="text-sm font-semibold text-charcoal">{pageTitle}</p>
            <p className="text-xs text-muted">
              Internship &amp; Skill Management System
            </p>
          </div>
          <div className="flex items-center gap-3">
            <div className="flex items-center gap-2 rounded-full border border-line bg-surface px-3.5 py-1.5">
              <span className="flex h-6 w-6 items-center justify-center rounded-full bg-brand text-xs font-semibold text-white">
                {student.full_name?.charAt(0)?.toUpperCase() || "S"}
              </span>
              <span className="text-xs font-semibold text-charcoal">
                {student.full_name}
              </span>
              {student.major && (
                <span className="text-xs text-muted">· {student.major}</span>
              )}
            </div>
          </div>
        </header>

        <main className="flex-1">
          <div className="mx-auto max-w-6xl px-4 py-6 sm:px-6 lg:px-8 lg:py-8">
            {children}
          </div>
        </main>
      </div>
    </div>
  );
}
