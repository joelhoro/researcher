import { useState } from "react";
import type { Finding } from "../../types/findings";
import DevPromptModal from "../dev/DevPromptModal";
import PanelShell from "./PanelShell";

interface Props {
  finding: Finding;
}

export default function GenericPanel({ finding }: Props) {
  const [open, setOpen] = useState(false);
  return (
    <>
      <PanelShell finding={finding}>
        <p>No dedicated panel for "{finding.type}"</p>
        <button onClick={() => setOpen(true)}>Build {finding.type} panel</button>
        <pre style={{ overflowX: "auto" }}>{JSON.stringify(finding, null, 2)}</pre>
      </PanelShell>
      <DevPromptModal open={open} onClose={() => setOpen(false)} finding={finding} />
    </>
  );
}
