export interface DateRange {
  start: string;
  end: string;
}

export interface Finding {
  id: string;
  type: string;
  tickers: string[];
  date_range: DateRange;
  confidence: number;
  explanation: string;
  severity: "low" | "medium" | "high";
  chart_spec?: Record<string, unknown>;
  artifact_path?: string;
  stats?: Record<string, number | string>;
  dismissed?: boolean;
}

export interface FindingsMeta {
  coverage: Record<string, unknown>;
  meta: {
    unknown_panel_types: string[];
    suggested_new_anomaly_types: string[];
  };
}
