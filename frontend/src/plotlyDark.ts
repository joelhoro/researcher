/** Merge slate / storymaker-style dark chrome into a Plotly figure dict from the API. */
export function applyDarkPlotlyTheme(figure: Record<string, unknown>): Record<string, unknown> {
  const out = JSON.parse(JSON.stringify(figure)) as Record<string, unknown>;
  const prevLayout =
    out.layout && typeof out.layout === "object" && !Array.isArray(out.layout)
      ? (out.layout as Record<string, unknown>)
      : {};
  const layout = { ...prevLayout };
  const axisChrome = { gridcolor: "#334155", zerolinecolor: "#334155", linecolor: "#64748b" };
  for (const key of Object.keys(layout)) {
    if (/^(x|y)axis/.test(key)) {
      const ax = layout[key];
      if (ax && typeof ax === "object" && !Array.isArray(ax)) {
        layout[key] = { ...(ax as Record<string, unknown>), ...axisChrome };
      }
    }
  }
  const prevFont =
    layout.font && typeof layout.font === "object" && !Array.isArray(layout.font)
      ? (layout.font as Record<string, unknown>)
      : {};
  out.layout = {
    ...layout,
    paper_bgcolor: "#1e293b",
    plot_bgcolor: "#0f172a",
    font: { color: "#f1f5f9", ...prevFont },
  };
  return out;
}
