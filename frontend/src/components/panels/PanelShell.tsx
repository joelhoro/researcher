import type { PropsWithChildren } from "react";
import type { Finding } from "../../types/findings";
import { api } from "../../api/client";

interface Props extends PropsWithChildren {
  finding: Finding;
}

export default function PanelShell({ finding, children }: Props) {
  return (
    <section className="card-panel">
      <header className="card-panel__header">
        <span className="card-panel__badge">{finding.type.replace(/_/g, " ")}</span>
        <span className="card-panel__confidence">{Math.round(finding.confidence * 100)}% confidence</span>
      </header>
      <div style={{ marginBottom: "0.5rem" }}>{children}</div>
      <footer className="card-panel__footer">
        <div>
          {finding.tickers.join(", ")} · {finding.date_range.start} → {finding.date_range.end}
        </div>
        <div>{finding.explanation}</div>
        {finding.artifact_path ? <div>Artifact: {finding.artifact_path}</div> : null}
        <div className="card-panel__dismiss">
          <button type="button" className="btn-ghost" onClick={() => void api.dismissFinding(finding.id)}>
            Dismiss
          </button>
        </div>
      </footer>
    </section>
  );
}
