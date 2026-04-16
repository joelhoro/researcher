interface Props {
  onRun: () => void;
  lastRun?: string;
}

export default function TopBar({ onRun, lastRun }: Props) {
  return (
    <header className="studio-top-bar">
      <div className="studio-top-bar__title-block">
        <h1 className="studio-top-bar__title">Market Anomaly Detection</h1>
        <p className="studio-top-bar__subtitle">Findings viewer &amp; agent harness</p>
      </div>
      <div className="studio-top-bar__actions">
        <button type="button" className="btn-primary" onClick={onRun}>
          Run agent
        </button>
        <span className="studio-top-bar__meta">Last run: {lastRun ?? "never"}</span>
      </div>
    </header>
  );
}
