import { useMemo, useState } from "react";
import { api } from "./api/client";
import DocumentationPage from "./components/docs/DocumentationPage";
import Sidebar from "./components/layout/Sidebar";
import StudioIconRail from "./components/layout/StudioIconRail";
import TopBar from "./components/layout/TopBar";
import SupportChat from "./components/support/SupportChat";
import { resolvePanel } from "./components/panels";
import { useFindings } from "./hooks/useFindings";

export default function App() {
  const { data: findings = [], refetch, isError, error, isFetching, isLoading } = useFindings();
  const visibleFindings = useMemo(() => findings.filter((f) => !f.dismissed), [findings]);
  const [lastRun, setLastRun] = useState<string | undefined>();
  const [page, setPage] = useState<"dashboard" | "documentation">("dashboard");

  const runAgent = async () => {
    const result = await api.runAgent();
    setLastRun(new Date().toLocaleTimeString());
    if (result.status) {
      await refetch();
    }
  };

  return (
    <div className="studio-shell">
      <StudioIconRail page={page} onPageChange={setPage} />
      <div className="studio-main-column">
        <TopBar onRun={() => void runAgent()} lastRun={lastRun} />
        <div className="studio-body">
          {page === "dashboard" ? (
            <>
              <Sidebar findings={visibleFindings} onInvestigationComplete={() => void refetch()} />
              <div className="studio-content">
                {isError ? (
                  <div className="studio-empty studio-empty--error" role="alert">
                    <h2 className="studio-empty__title">Could not load findings</h2>
                    <p className="studio-empty__text">
                      {error instanceof Error ? error.message : "Request failed. Is the API running on port 8000?"}
                    </p>
                  </div>
                ) : isLoading ? (
                  <div className="studio-empty">
                    <p className="studio-empty__text">Loading findings…</p>
                  </div>
                ) : visibleFindings.length === 0 ? (
                  <div className="studio-empty">
                    <h2 className="studio-empty__title">No findings in this run</h2>
                    <p className="studio-empty__text">
                      Run the agent from the header or add a hypothesis in the sidebar. Results appear here as
                      panels.
                    </p>
                  </div>
                ) : (
                  visibleFindings.map((finding) => {
                    const Panel = resolvePanel(finding.type);
                    return <Panel key={finding.id} finding={finding} />;
                  })
                )}
                {!isError && !isLoading && visibleFindings.length > 0 && isFetching ? (
                  <p className="studio-content__refresh-hint" aria-live="polite">
                    Refreshing…
                  </p>
                ) : null}
              </div>
            </>
          ) : (
            <div className="studio-content studio-content--solo">
              <DocumentationPage />
            </div>
          )}
        </div>
      </div>
      <SupportChat />
    </div>
  );
}
