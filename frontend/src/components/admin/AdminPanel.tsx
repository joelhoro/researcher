import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { api, type LlmUsageBreakdownRow, type SupportTicket } from "../../api/client";

const STORAGE_KEY = "mad_admin_key";

function StatCard({ label, value, sub }: { label: string; value: string | number; sub?: string }) {
  return (
    <div
      style={{
        background: "var(--card)",
        border: "1px solid var(--border)",
        borderRadius: "var(--radius-card)",
        padding: "12px 14px",
        minWidth: 120,
      }}
    >
      <div style={{ fontSize: 11, color: "var(--muted)", textTransform: "uppercase", letterSpacing: "0.04em" }}>{label}</div>
      <div style={{ fontSize: 22, fontWeight: 600, marginTop: 4 }}>{value}</div>
      {sub ? <div style={{ fontSize: 12, color: "var(--muted)", marginTop: 4 }}>{sub}</div> : null}
    </div>
  );
}

function BreakdownTable({
  title,
  rows,
  showErrors,
}: {
  title: string;
  rows: LlmUsageBreakdownRow[];
  showErrors?: boolean;
}) {
  const th = { textAlign: "left" as const, padding: "8px 10px", borderBottom: "1px solid var(--border)", color: "var(--muted)", fontSize: 12 };
  const td = { padding: "8px 10px", borderBottom: "1px solid color-mix(in oklab, var(--border) 70%, transparent)", fontSize: 13 };
  return (
    <section style={{ marginTop: 24 }}>
      <h2 style={{ fontSize: 15, margin: "0 0 10px" }}>{title}</h2>
      <div style={{ overflowX: "auto", border: "1px solid var(--border)", borderRadius: "var(--radius-card)" }}>
        <table style={{ width: "100%", borderCollapse: "collapse" }}>
          <thead>
            <tr>
              <th style={th}>{title.includes("principal") ? "Principal id" : "Key"}</th>
              <th style={th}>Calls</th>
              <th style={th}>Input tokens</th>
              <th style={th}>Output tokens</th>
              {showErrors ? <th style={th}>Errors</th> : null}
            </tr>
          </thead>
          <tbody>
            {rows.length === 0 ? (
              <tr>
                <td colSpan={showErrors ? 5 : 4} style={{ ...td, color: "var(--muted)" }}>
                  No data yet.
                </td>
              </tr>
            ) : (
              rows.map((r) => (
                <tr key={`${title}-${r.key}`}>
                  <td style={{ ...td, fontFamily: "ui-monospace, monospace", fontSize: 12 }}>{r.key}</td>
                  <td style={td}>{r.calls}</td>
                  <td style={td}>{r.input_tokens}</td>
                  <td style={td}>{r.output_tokens}</td>
                  {showErrors ? <td style={td}>{r.errors ?? 0}</td> : null}
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}

export default function AdminPanel() {
  const [adminKey, setAdminKey] = useState("");
  const [inputKey, setInputKey] = useState("");
  const queryClient = useQueryClient();

  useEffect(() => {
    const stored = sessionStorage.getItem(STORAGE_KEY);
    if (stored) {
      setAdminKey(stored);
      setInputKey(stored);
    }
  }, []);

  const summaryQuery = useQuery({
    queryKey: ["admin-llm-summary", adminKey],
    queryFn: () => api.getAdminLlmUsageSummary(adminKey),
    enabled: Boolean(adminKey),
    retry: false,
  });

  const eventsQuery = useQuery({
    queryKey: ["admin-llm-events", adminKey],
    queryFn: () => api.getAdminLlmUsageEvents(adminKey, 250),
    enabled: Boolean(adminKey),
    retry: false,
  });

  const ticketsQuery = useQuery({
    queryKey: ["admin-tickets", adminKey],
    queryFn: () => api.getAdminSupportTickets(adminKey),
    enabled: Boolean(adminKey),
    retry: false,
  });

  const statusMutation = useMutation({
    mutationFn: ({ id, status }: { id: string; status: string }) => api.patchAdminSupportTicket(adminKey, id, status),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["admin-tickets", adminKey] });
    },
  });

  const saveKey = () => {
    const v = inputKey.trim();
    if (!v) {
      sessionStorage.removeItem(STORAGE_KEY);
      setAdminKey("");
      void queryClient.removeQueries({ queryKey: ["admin-llm-summary"] });
      void queryClient.removeQueries({ queryKey: ["admin-llm-events"] });
      void queryClient.removeQueries({ queryKey: ["admin-tickets"] });
      return;
    }
    sessionStorage.setItem(STORAGE_KEY, v);
    setAdminKey(v);
  };

  const authError = summaryQuery.isError || eventsQuery.isError || ticketsQuery.isError;

  const totals = summaryQuery.data?.totals;

  return (
    <div className="studio-content studio-content--solo" style={{ maxWidth: 1100, margin: "0 auto" }}>
      <header style={{ marginBottom: 20 }}>
        <h1 style={{ fontSize: 22, margin: "0 0 6px" }}>Admin</h1>
        <p style={{ margin: 0, color: "var(--muted)", fontSize: 14 }}>
          Feature tickets and LLM usage. Requires <code style={{ color: "var(--accent)" }}>SUPPORT_ADMIN_KEY</code> as{" "}
          <code>X-Admin-Key</code> (stored only in this browser tab until you clear it).
        </p>
      </header>

      <div style={{ display: "flex", gap: 10, flexWrap: "wrap", alignItems: "flex-end", marginBottom: 20 }}>
        <label style={{ flex: "1 1 280px", display: "flex", flexDirection: "column", gap: 6 }}>
          <span style={{ fontSize: 12, color: "var(--muted)" }}>Admin key</span>
          <input type="password" autoComplete="off" value={inputKey} onChange={(e) => setInputKey(e.target.value)} placeholder="Paste admin key" />
        </label>
        <button type="button" className="btn-primary" onClick={saveKey}>
          Unlock
        </button>
      </div>

      {!adminKey ? <p style={{ color: "var(--muted)" }}>Enter the admin key to load usage and tickets.</p> : null}

      {adminKey && authError ? (
        <p style={{ color: "#f87171" }}>Unauthorized or admin not configured. Check the key and server env.</p>
      ) : null}

      {adminKey && summaryQuery.isSuccess && totals ? (
        <div style={{ display: "flex", flexWrap: "wrap", gap: 12 }}>
          <StatCard label="LLM calls" value={totals.calls} />
          <StatCard label="Input tokens" value={totals.input_tokens} />
          <StatCard label="Output tokens" value={totals.output_tokens} />
          <StatCard label="Failed calls" value={totals.errors} sub="Logged at HTTP/API error" />
        </div>
      ) : null}

      {adminKey && summaryQuery.isSuccess && summaryQuery.data ? (
        <>
          <BreakdownTable title="Usage by agent role" rows={summaryQuery.data.by_agent_role} showErrors />
          <BreakdownTable title="Usage by task" rows={summaryQuery.data.by_task} showErrors />
          <BreakdownTable title="Usage by actor type" rows={summaryQuery.data.by_actor_type} />
          <BreakdownTable title="Top principals (opaque ids)" rows={summaryQuery.data.by_principal} />
          <BreakdownTable title="By calendar day (UTC, key = date)" rows={summaryQuery.data.by_day} />
          <section style={{ marginTop: 24 }}>
            <h2 style={{ fontSize: 15, margin: "0 0 10px" }}>Agent role × task matrix</h2>
            <div style={{ overflowX: "auto", border: "1px solid var(--border)", borderRadius: "var(--radius-card)" }}>
              <table style={{ width: "100%", borderCollapse: "collapse" }}>
                <thead>
                  <tr>
                    <th style={{ textAlign: "left", padding: "8px 10px", borderBottom: "1px solid var(--border)", color: "var(--muted)", fontSize: 12 }}>
                      Agent role
                    </th>
                    <th style={{ textAlign: "left", padding: "8px 10px", borderBottom: "1px solid var(--border)", color: "var(--muted)", fontSize: 12 }}>
                      Task
                    </th>
                    <th style={{ textAlign: "left", padding: "8px 10px", borderBottom: "1px solid var(--border)", color: "var(--muted)", fontSize: 12 }}>
                      Calls
                    </th>
                    <th style={{ textAlign: "left", padding: "8px 10px", borderBottom: "1px solid var(--border)", color: "var(--muted)", fontSize: 12 }}>
                      In / out tokens
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {summaryQuery.data.by_agent_role_and_task.map(
                    (r) => (
                      <tr key={`${r.agent_role}-${r.task}`}>
                        <td style={{ padding: "8px 10px", borderBottom: "1px solid color-mix(in oklab, var(--border) 70%, transparent)", fontSize: 13 }}>{r.agent_role}</td>
                        <td style={{ padding: "8px 10px", borderBottom: "1px solid color-mix(in oklab, var(--border) 70%, transparent)", fontSize: 13 }}>{r.task}</td>
                        <td style={{ padding: "8px 10px", borderBottom: "1px solid color-mix(in oklab, var(--border) 70%, transparent)", fontSize: 13 }}>{r.calls}</td>
                        <td style={{ padding: "8px 10px", borderBottom: "1px solid color-mix(in oklab, var(--border) 70%, transparent)", fontSize: 13, fontFamily: "ui-monospace, monospace" }}>
                          {r.input_tokens} / {r.output_tokens}
                        </td>
                      </tr>
                    ),
                  )}
                </tbody>
              </table>
            </div>
          </section>
        </>
      ) : null}

      {adminKey && eventsQuery.isSuccess ? (
        <section style={{ marginTop: 28 }}>
          <h2 style={{ fontSize: 15, margin: "0 0 10px" }}>Recent LLM calls</h2>
          <div style={{ overflowX: "auto", border: "1px solid var(--border)", borderRadius: "var(--radius-card)", maxHeight: 360, overflowY: "auto" }}>
            <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 12 }}>
              <thead style={{ position: "sticky", top: 0, background: "var(--card)" }}>
                <tr>
                  {["Time (UTC)", "Agent", "Task", "Turn", "Actor", "Principal", "Model", "In", "Out", "Stop", "Error"].map((h) => (
                    <th key={h} style={{ textAlign: "left", padding: "6px 8px", borderBottom: "1px solid var(--border)", color: "var(--muted)" }}>
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {eventsQuery.data.events.map((e) => (
                  <tr key={e.id}>
                    <td style={{ padding: "6px 8px", borderBottom: "1px solid color-mix(in oklab, var(--border) 60%, transparent)", whiteSpace: "nowrap" }}>
                      {e.created_at.slice(0, 19).replace("T", " ")}
                    </td>
                    <td style={{ padding: "6px 8px", borderBottom: "1px solid color-mix(in oklab, var(--border) 60%, transparent)" }}>{e.acting_agent_role}</td>
                    <td style={{ padding: "6px 8px", borderBottom: "1px solid color-mix(in oklab, var(--border) 60%, transparent)" }}>{e.task}</td>
                    <td style={{ padding: "6px 8px", borderBottom: "1px solid color-mix(in oklab, var(--border) 60%, transparent)" }}>{e.turn_index}</td>
                    <td style={{ padding: "6px 8px", borderBottom: "1px solid color-mix(in oklab, var(--border) 60%, transparent)" }}>{e.actor_type}</td>
                    <td style={{ padding: "6px 8px", borderBottom: "1px solid color-mix(in oklab, var(--border) 60%, transparent)", fontFamily: "ui-monospace, monospace", maxWidth: 120 }} title={e.principal_id}>
                      {e.principal_id.slice(0, 8)}…
                    </td>
                    <td style={{ padding: "6px 8px", borderBottom: "1px solid color-mix(in oklab, var(--border) 60%, transparent)", maxWidth: 160 }} title={e.model ?? ""}>
                      {(e.model ?? "—").slice(0, 24)}
                    </td>
                    <td style={{ padding: "6px 8px", borderBottom: "1px solid color-mix(in oklab, var(--border) 60%, transparent)" }}>{e.input_tokens ?? "—"}</td>
                    <td style={{ padding: "6px 8px", borderBottom: "1px solid color-mix(in oklab, var(--border) 60%, transparent)" }}>{e.output_tokens ?? "—"}</td>
                    <td style={{ padding: "6px 8px", borderBottom: "1px solid color-mix(in oklab, var(--border) 60%, transparent)" }}>{e.stop_reason ?? "—"}</td>
                    <td style={{ padding: "6px 8px", borderBottom: "1px solid color-mix(in oklab, var(--border) 60%, transparent)", color: e.error ? "#f87171" : "var(--muted)" }}>
                      {e.error ? e.error.slice(0, 80) : "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      ) : null}

      {adminKey && ticketsQuery.isSuccess ? (
        <section style={{ marginTop: 32 }}>
          <h2 style={{ fontSize: 15, margin: "0 0 10px" }}>Feature tickets</h2>
          <div style={{ overflowX: "auto", border: "1px solid var(--border)", borderRadius: "var(--radius-card)" }}>
            <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
              <thead>
                <tr>
                  {["Created", "User", "Title", "Status", "Source", "Actions"].map((h) => (
                    <th key={h} style={{ textAlign: "left", padding: "8px 10px", borderBottom: "1px solid var(--border)", color: "var(--muted)", fontSize: 12 }}>
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {(ticketsQuery.data.tickets as SupportTicket[]).map((t) => (
                  <tr key={t.id}>
                    <td style={{ padding: "8px 10px", borderBottom: "1px solid color-mix(in oklab, var(--border) 60%, transparent)", whiteSpace: "nowrap" }}>
                      {t.created_at.slice(0, 10)}
                    </td>
                    <td style={{ padding: "8px 10px", borderBottom: "1px solid color-mix(in oklab, var(--border) 60%, transparent)", fontFamily: "ui-monospace, monospace", fontSize: 12 }}>
                      {t.user_id.slice(0, 8)}…
                    </td>
                    <td style={{ padding: "8px 10px", borderBottom: "1px solid color-mix(in oklab, var(--border) 60%, transparent)" }}>{t.title}</td>
                    <td style={{ padding: "8px 10px", borderBottom: "1px solid color-mix(in oklab, var(--border) 60%, transparent)" }}>{t.status}</td>
                    <td style={{ padding: "8px 10px", borderBottom: "1px solid color-mix(in oklab, var(--border) 60%, transparent)" }}>{t.source}</td>
                    <td style={{ padding: "8px 10px", borderBottom: "1px solid color-mix(in oklab, var(--border) 60%, transparent)" }}>
                      <select
                        value={t.status}
                        disabled={statusMutation.isPending}
                        onChange={(ev) => {
                          const status = ev.target.value;
                          statusMutation.mutate({ id: t.id, status });
                        }}
                        style={{ fontSize: 12 }}
                      >
                        {["open", "triaged", "in_progress", "done", "rejected"].map((s) => (
                          <option key={s} value={s}>
                            {s}
                          </option>
                        ))}
                      </select>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      ) : null}
    </div>
  );
}
