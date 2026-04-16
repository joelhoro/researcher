import type { Finding } from "../../types/findings";
import NewAnomalyPrompt from "../dev/NewAnomalyPrompt";

interface Props {
  findings: Finding[];
  onInvestigationComplete?: () => void | Promise<void>;
}

export default function Sidebar({ findings, onInvestigationComplete }: Props) {
  return (
    <aside className="findings-aside" aria-label="Findings">
      <div className="findings-aside__header">
        <h2>Findings</h2>
        <p>{findings.length} in this run</p>
      </div>
      <ul className="findings-aside__list">
        {findings.map((f) => (
          <li key={f.id} className="findings-aside__item">
            <span className="findings-aside__type">{f.type.replace(/_/g, " ")}</span>
            <span className="findings-aside__tickers">{f.tickers.join(", ")}</span>
          </li>
        ))}
      </ul>
      <div className="findings-aside__footer">
        <NewAnomalyPrompt findings={findings} onRunComplete={onInvestigationComplete} />
      </div>
    </aside>
  );
}
