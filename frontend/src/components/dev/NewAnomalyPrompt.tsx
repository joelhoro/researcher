import { useState } from "react";
import { api } from "../../api/client";

export default function NewAnomalyPrompt() {
  const [hypothesis, setHypothesis] = useState("");
  const [status, setStatus] = useState<string>("");

  const submit = async () => {
    const result = await api.runAgent({ hypothesis });
    setStatus(`Run ${result.run_id} ${result.status}`);
  };

  return (
    <div className="findings-aside__investigate">
      <h3>Investigate new anomaly</h3>
      <input
        value={hypothesis}
        onChange={(e) => setHypothesis(e.target.value)}
        placeholder="Hypothesis…"
      />
      <button type="button" className="btn-primary" style={{ width: "100%" }} onClick={() => void submit()}>
        Run with hypothesis
      </button>
      {status ? <div className="findings-aside__status">{status}</div> : null}
    </div>
  );
}
