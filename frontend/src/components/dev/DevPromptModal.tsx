import { useQuery } from "@tanstack/react-query";
import { api } from "../../api/client";
import type { Finding } from "../../types/findings";

interface Props {
  open: boolean;
  onClose: () => void;
  finding: Finding;
}

export default function DevPromptModal({ open, onClose, finding }: Props) {
  const { data: fullFinding } = useQuery({
    queryKey: ["finding", finding.id],
    queryFn: () => api.getFinding(finding.id),
    enabled: open,
  });
  const { data: chartData } = useQuery({
    queryKey: ["chartdata", finding.id],
    queryFn: () => api.getChartData(finding.id),
    enabled: open,
  });

  if (!open) return null;

  const panelName =
    finding.type
      .split("_")
      .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
      .join("") + "Panel";

  const prompt = `Build a React + TypeScript panel component called ${panelName}
for displaying findings of type "${finding.type}".

Finding schema:
${JSON.stringify(fullFinding ?? finding, null, 2)}

Chart data returned by /api/findings/{id}/chartdata:
${JSON.stringify(chartData ?? {}, null, 2)}

Requirements:
- Use react-plotly.js for the chart
- Follow the PanelProps interface: ({ finding: Finding }) => JSX
- Export as default
- Register it in src/components/panels/index.ts under "${finding.type}"`;

  return (
    <div className="modal-backdrop" role="presentation" onClick={onClose}>
      <div className="modal-panel" role="dialog" aria-labelledby="dev-prompt-title" onClick={(e) => e.stopPropagation()}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "0.75rem" }}>
          <h3 id="dev-prompt-title" style={{ margin: 0, fontSize: "1rem", fontWeight: 600 }}>
            Build dedicated panel
          </h3>
          <button type="button" className="btn-icon-close" onClick={onClose} aria-label="Close">
            ×
          </button>
        </div>
        <textarea readOnly value={prompt} spellCheck={false} />
        <button type="button" onClick={onClose} style={{ marginTop: "0.75rem" }}>
          Close
        </button>
      </div>
    </div>
  );
}
