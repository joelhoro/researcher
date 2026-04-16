import { useQuery } from "@tanstack/react-query";
import Plot from "react-plotly.js";
import { api } from "../../api/client";
import { applyDarkPlotlyTheme } from "../../plotlyDark";
import type { Finding } from "../../types/findings";
import PanelShell from "./PanelShell";

export default function VolumeSpikePanel({ finding }: { finding: Finding }) {
  const { data } = useQuery({
    queryKey: ["chartdata", finding.id],
    queryFn: () => api.getChartData(finding.id),
  });

  return (
    <PanelShell finding={finding}>
      {data ? (
        <Plot {...applyDarkPlotlyTheme(data.plotly_figure as Record<string, unknown>)} style={{ width: "100%" }} />
      ) : (
        "Loading..."
      )}
    </PanelShell>
  );
}
