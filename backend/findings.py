from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any
from uuid import uuid4


FINDINGS_PATH = Path(os.getenv("FINDINGS_PATH", "./findings.json"))


def _default_findings() -> dict[str, Any]:
    return {
        "run_id": str(uuid4()),
        "run_timestamp": None,
        "model": "unknown",
        "findings": [],
        "coverage": {
            "anomaly_types_investigated": [],
            "stocks_analyzed": 0,
            "date_range": {"start": None, "end": None},
        },
        "meta": {"unknown_panel_types": [], "suggested_new_anomaly_types": []},
    }


def load_findings() -> dict[str, Any]:
    if not FINDINGS_PATH.exists():
        data = _default_findings()
        save_findings(data)
        return data
    with FINDINGS_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def save_findings(data: dict[str, Any]) -> None:
    with FINDINGS_PATH.open("w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2)


def list_findings(
    finding_type: str | None = None,
    ticker: str | None = None,
    min_confidence: float | None = None,
) -> list[dict[str, Any]]:
    findings = load_findings().get("findings", [])
    if finding_type:
        findings = [f for f in findings if f.get("type") == finding_type]
    if ticker:
        findings = [f for f in findings if ticker in f.get("tickers", [])]
    if min_confidence is not None:
        findings = [f for f in findings if float(f.get("confidence", 0)) >= min_confidence]
    return findings


def get_finding(finding_id: str) -> dict[str, Any] | None:
    for finding in load_findings().get("findings", []):
        if finding.get("id") == finding_id:
            return finding
    return None


def dismiss_finding(finding_id: str) -> dict[str, Any] | None:
    data = load_findings()
    for finding in data.get("findings", []):
        if finding.get("id") == finding_id:
            finding["dismissed"] = True
            save_findings(data)
            return finding
    return None
