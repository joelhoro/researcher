import { useQuery } from "@tanstack/react-query";
import { useCallback, useEffect, useMemo, useState } from "react";
import type { DocsManualSection } from "../../api/client";
import { api } from "../../api/client";
import DocumentationArticleBody from "./DocumentationArticleBody";

const DOC_HASH_PREFIX = "doc/";

function parseDocHash(): string | null {
  const raw = window.location.hash.replace(/^#/, "");
  if (raw.startsWith(DOC_HASH_PREFIX)) {
    return decodeURIComponent(raw.slice(DOC_HASH_PREFIX.length)) || null;
  }
  return null;
}

function setDocHash(id: string) {
  const next = `#${DOC_HASH_PREFIX}${encodeURIComponent(id)}`;
  if (window.location.hash !== next) {
    window.history.replaceState(null, "", `${window.location.pathname}${window.location.search}${next}`);
  }
}

function displayTitle(section: DocsManualSection): string {
  if (section.category === "agent_spec" && section.title.startsWith("Agent Spec: ")) {
    return section.title.slice("Agent Spec: ".length);
  }
  return section.title;
}

function normalizeSections(raw: DocsManualSection[] | undefined): DocsManualSection[] {
  if (!raw || !raw.length) return [];
  return raw.map((section, index) => {
    const id = section.id?.trim() || `${section.title || "section"}-${index}`;
    const category = section.category === "agent_spec" ? "agent_spec" : "manual";
    return {
      id,
      category,
      title: section.title || `Section ${index + 1}`,
      content: section.content || "",
    };
  });
}

export default function DocumentationPage() {
  const { data, isLoading, isError, error } = useQuery({
    queryKey: ["docs-manual"],
    queryFn: () => api.getDocsManual(),
  });

  const [activeId, setActiveId] = useState<string | null>(null);

  const sections = useMemo(() => normalizeSections(data?.sections), [data?.sections]);
  const manualPages = useMemo(() => sections.filter((s) => s.category === "manual"), [sections]);
  const agentPages = useMemo(() => sections.filter((s) => s.category === "agent_spec"), [sections]);

  const activeSection = useMemo(() => {
    if (!sections.length) return undefined;
    const byId = sections.find((s) => s.id === activeId);
    return byId ?? sections[0];
  }, [sections, activeId]);

  useEffect(() => {
    if (!sections.length) return;
    const fromHash = parseDocHash();
    const valid = fromHash && sections.some((s) => s.id === fromHash) ? fromHash : null;
    const nextId = valid ?? sections[0].id;
    setActiveId(nextId);
    if (!valid) {
      setDocHash(nextId);
    }
  }, [sections]);

  const selectPage = useCallback((id: string) => {
    setActiveId(id);
    setDocHash(id);
  }, []);

  useEffect(() => {
    const onHashChange = () => {
      const id = parseDocHash();
      if (id && sections.some((s) => s.id === id)) {
        setActiveId(id);
      }
    };
    window.addEventListener("hashchange", onHashChange);
    return () => window.removeEventListener("hashchange", onHashChange);
  }, [sections]);

  if (isLoading) {
    return <div className="doc-portal doc-portal--loading text-muted">Loading knowledge base…</div>;
  }

  if (isError || !data || !sections.length) {
    const detail =
      error instanceof Error
        ? error.message
        : typeof error === "object" && error && "message" in error
          ? String((error as { message?: unknown }).message)
          : "";
    return (
      <div className="doc-portal doc-portal--loading text-error">
        <div>Failed to load documentation.</div>
        {detail ? <pre className="doc-pre" style={{ marginTop: 12, fontSize: 13 }}>{detail}</pre> : null}
        <p className="text-muted" style={{ marginTop: 12, fontSize: 13 }}>
          In dev, the UI calls <code>/api</code> through Vite (see <code>vite.config.ts</code>). Ensure the backend is on{" "}
          <code>127.0.0.1:8000</code> or set <code>VITE_API_BASE_URL</code>.
        </p>
      </div>
    );
  }

  const current = activeSection ?? sections[0];

  return (
    <div className="doc-portal">
      <aside className="doc-portal__sidebar" aria-label="Documentation spaces">
        <div className="doc-portal__space">
          <div className="doc-portal__space-icon" aria-hidden>
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75">
              <path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20" />
              <path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z" />
            </svg>
          </div>
          <div className="doc-portal__space-meta">
            <span className="doc-portal__space-name">Research workspace</span>
            <span className="doc-portal__space-label">Internal</span>
          </div>
        </div>

        <nav className="doc-portal__tree" aria-label="Page tree">
          {manualPages.length > 0 && (
            <div className="doc-portal__tree-group">
              <div className="doc-portal__tree-heading">Overview</div>
              <ul className="doc-portal__tree-list">
                {manualPages.map((s) => (
                  <li key={s.id}>
                    <button
                      type="button"
                      className={`doc-portal__tree-link${current.id === s.id ? " doc-portal__tree-link--active" : ""}`}
                      onClick={() => selectPage(s.id)}
                    >
                      <span className="doc-portal__tree-marker doc-portal__tree-marker--page" aria-hidden />
                      {displayTitle(s)}
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {agentPages.length > 0 && (
            <div className="doc-portal__tree-group">
              <div className="doc-portal__tree-heading">Agent specifications</div>
              <ul className="doc-portal__tree-list doc-portal__tree-list--nested">
                {agentPages.map((s) => (
                  <li key={s.id}>
                    <button
                      type="button"
                      className={`doc-portal__tree-link${current.id === s.id ? " doc-portal__tree-link--active" : ""}`}
                      onClick={() => selectPage(s.id)}
                    >
                      <span className="doc-portal__tree-marker doc-portal__tree-marker--spec" aria-hidden />
                      {displayTitle(s)}
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </nav>
      </aside>

      <main className="doc-portal__main">
        <header className="doc-portal__page-header">
          <div className="doc-portal__breadcrumb" aria-label="Breadcrumb">
            <span>Research workspace</span>
            <span className="doc-portal__breadcrumb-sep">/</span>
            <span>{current.category === "agent_spec" ? "Agent specifications" : "Overview"}</span>
            <span className="doc-portal__breadcrumb-sep">/</span>
            <span className="doc-portal__breadcrumb-current">{displayTitle(current)}</span>
          </div>
          <h1 className="doc-portal__title">{displayTitle(current)}</h1>
          <p className="doc-portal__lede">
            {current.category === "manual"
              ? "Project operational manual — architecture, workflows, and runbooks."
              : "Agent role and behavior specification for this workspace."}
          </p>
        </header>
        <article className="doc-portal__article">
          <DocumentationArticleBody markdown={current.content} />
        </article>
      </main>
    </div>
  );
}
