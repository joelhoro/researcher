import { useEffect, useMemo, useRef, useState } from "react";
import { api } from "../../api/client";
import type { Finding } from "../../types/findings";

function buildDefaultHypothesis(findings: Finding[]): string {
  if (findings.length === 0) {
    return "Define a candidate anomaly (universe, signals, validation) and how the agent should search recent sessions for corroborating evidence.";
  }
  const f = findings[0];
  const typeLabel = f.type.replace(/_/g, " ");
  const tickers = f.tickers.slice(0, 5).join(", ") || "the highlighted tickers";
  const clip = f.explanation.trim();
  const lead = clip.length > 140 ? `${clip.slice(0, 140)}…` : clip;
  return `Hypothesis: the ${typeLabel} signal involving ${tickers} may reflect a repeatable market microstructure effect. Evidence to weigh: ${lead}`;
}

function sleep(ms: number) {
  return new Promise<void>((resolve) => {
    setTimeout(resolve, ms);
  });
}

interface Props {
  findings: Finding[];
  onRunComplete?: () => void | Promise<void>;
}

export default function NewAnomalyPrompt({ findings, onRunComplete }: Props) {
  const suggested = useMemo(() => buildDefaultHypothesis(findings), [findings]);
  const userEditedRef = useRef(false);
  const [hypothesis, setHypothesis] = useState(suggested);
  const [isRunning, setIsRunning] = useState(false);
  const [phaseMessage, setPhaseMessage] = useState("");
  const [progress, setProgress] = useState<{ done: number; total: number } | null>(null);
  const [resultMessage, setResultMessage] = useState("");
  const [errorMessage, setErrorMessage] = useState("");

  useEffect(() => {
    if (userEditedRef.current) return;
    setHypothesis(suggested);
  }, [suggested]);

  const submit = async () => {
    const trimmed = hypothesis.trim();
    if (!trimmed || isRunning) return;

    setIsRunning(true);
    setErrorMessage("");
    setResultMessage("");
    setProgress(null);
    setPhaseMessage("Submitting hypothesis to the agent…");

    try {
      const { run_id: runId, status: initialStatus } = await api.runAgent({ hypothesis: trimmed });
      setPhaseMessage(`Run ${runId.slice(0, 8)}… accepted (${initialStatus}). Waiting for orchestrator…`);

      const terminal = new Set(["complete", "failed", "cancelled"]);
      let finished = false;
      for (let i = 0; i < 150; i += 1) {
        const st = await api.getAgentRunStatus(runId);
        if (st.progress && st.progress.total > 0) {
          setProgress(st.progress);
          setPhaseMessage(
            `Run ${runId.slice(0, 8)}… — ${st.status} (${st.progress.done}/${st.progress.total})`,
          );
        } else {
          setPhaseMessage(`Run ${runId.slice(0, 8)}… — ${st.status}`);
        }
        if (terminal.has(st.status)) {
          setResultMessage(`Finished: ${st.status}. Run id ${runId}.`);
          setPhaseMessage("");
          await onRunComplete?.();
          finished = true;
          break;
        }
        await sleep(400);
      }
      if (!finished) {
        setPhaseMessage("");
        setResultMessage(`Run ${runId.slice(0, 8)}… is still in progress; refresh or check logs.`);
      }
    } catch (e) {
      setPhaseMessage("");
      const msg = e instanceof Error ? e.message : "Request failed";
      setErrorMessage(msg);
    } finally {
      setIsRunning(false);
    }
  };

  const pct =
    progress && progress.total > 0 ? Math.min(100, Math.round((100 * progress.done) / progress.total)) : null;

  return (
    <div className="findings-aside__investigate">
      <h3>Investigate new anomaly</h3>
      <input
        value={hypothesis}
        onChange={(e) => {
          userEditedRef.current = true;
          setHypothesis(e.target.value);
        }}
        placeholder="Hypothesis…"
        disabled={isRunning}
        aria-busy={isRunning}
      />
      <button
        type="button"
        className="btn-primary"
        style={{ width: "100%" }}
        disabled={isRunning || !hypothesis.trim()}
        onClick={() => void submit()}
      >
        {isRunning ? "Running…" : "Run with hypothesis"}
      </button>
      {isRunning ? (
        <div className="findings-aside__run-feedback" role="status">
          <div className="findings-aside__run-spinner" aria-hidden />
          {phaseMessage ? <p className="findings-aside__run-phase">{phaseMessage}</p> : null}
          {pct !== null ? (
            <div
              className="findings-aside__progress-track"
              role="progressbar"
              aria-valuenow={pct}
              aria-valuemin={0}
              aria-valuemax={100}
            >
              <div className="findings-aside__progress-fill" style={{ width: `${pct}%` }} />
            </div>
          ) : (
            <div className="findings-aside__progress-track findings-aside__progress-track--indeterminate" />
          )}
        </div>
      ) : null}
      {!isRunning && errorMessage ? <div className="findings-aside__status findings-aside__status--error">{errorMessage}</div> : null}
      {!isRunning && resultMessage ? <div className="findings-aside__status">{resultMessage}</div> : null}
    </div>
  );
}
