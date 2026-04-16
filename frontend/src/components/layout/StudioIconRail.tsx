interface Props {
  page: "dashboard" | "documentation";
  onPageChange: (page: "dashboard" | "documentation") => void;
}

function LayoutDashboardIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden>
      <rect x="3" y="3" width="7" height="9" rx="1" />
      <rect x="14" y="3" width="7" height="5" rx="1" />
      <rect x="14" y="12" width="7" height="9" rx="1" />
      <rect x="3" y="16" width="7" height="5" rx="1" />
    </svg>
  );
}

function DocIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden>
      <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z" />
      <path d="M14 2v6h6" />
      <path d="M16 13H8" />
      <path d="M16 17H8" />
      <path d="M10 9H8" />
    </svg>
  );
}

/** Narrow icon rail — same role as storymaker `StudioSidebarNav` (section switcher). */
export default function StudioIconRail({ page, onPageChange }: Props) {
  return (
    <nav className="studio-icon-rail" aria-label="App sections">
      <button
        type="button"
        className={`studio-icon-btn${page === "dashboard" ? " studio-icon-btn--active" : ""}`}
        title="Dashboard"
        aria-current={page === "dashboard" ? "page" : undefined}
        onClick={() => onPageChange("dashboard")}
      >
        <LayoutDashboardIcon />
        <span className="sr-only">Dashboard</span>
      </button>
      <button
        type="button"
        className={`studio-icon-btn${page === "documentation" ? " studio-icon-btn--active" : ""}`}
        title="Documentation"
        aria-current={page === "documentation" ? "page" : undefined}
        onClick={() => onPageChange("documentation")}
      >
        <DocIcon />
        <span className="sr-only">Documentation</span>
      </button>
      <div className="studio-icon-rail__spacer" aria-hidden />
    </nav>
  );
}
