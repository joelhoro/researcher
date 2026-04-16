import { useState } from "react";
import { api } from "./api/client";
import DocumentationPage from "./components/docs/DocumentationPage";
import Sidebar from "./components/layout/Sidebar";
import StudioIconRail from "./components/layout/StudioIconRail";
import TopBar from "./components/layout/TopBar";
import SupportChat from "./components/support/SupportChat";
import { resolvePanel } from "./components/panels";
import { useFindings } from "./hooks/useFindings";

export default function App() {
  const { data: findings = [], refetch } = useFindings();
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
              <Sidebar findings={findings} />
              <div className="studio-content">
                {findings.map((finding) => {
                  const Panel = resolvePanel(finding.type);
                  return <Panel key={finding.id} finding={finding} />;
                })}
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
