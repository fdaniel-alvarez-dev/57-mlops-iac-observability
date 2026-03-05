from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any


def _now_iso_utc() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def render_report_json(report: dict[str, Any]) -> str:
    envelope = {
        "generated_at": _now_iso_utc(),
        **report,
    }
    return json.dumps(envelope, indent=2, sort_keys=True) + "\n"


def render_markdown_report(report: dict[str, Any]) -> str:
    findings = report.get("findings", [])
    controls = report.get("controls", [])
    drift = report.get("drift", {})
    meta = report.get("meta", {})

    lines: list[str] = []
    lines.append("# Portfolio Proof Report")
    lines.append("")
    lines.append(f"- Generated at (UTC): `{_now_iso_utc()}`")
    lines.append(f"- Examples dir: `{meta.get('examples_dir','')}`")
    lines.append("")

    lines.append("## What this demonstrates (mapped to 3 pains)")
    lines.append("")
    lines.append("1) **MLOps/XOps productionization**: pinned artifacts, explicit gates, rollback metadata.")
    lines.append("2) **IaC drift + fragile automation**: drift detection + review-before-apply guardrails.")
    lines.append("3) **Low-signal observability**: correlation IDs, traces, golden signals, AI-specific metrics.")
    lines.append("")

    lines.append("## Input fingerprints (sha256)")
    lines.append("")
    inputs = meta.get("inputs_sha256", {})
    for k in sorted(inputs):
        lines.append(f"- `{k}`: `{inputs[k]}`")
    if not inputs:
        lines.append("- (none)")
    lines.append("")

    lines.append("## Drift summary (IaC)")
    lines.append("")
    lines.append(f"- Missing resources: `{len(drift.get('missing', []))}`")
    lines.append(f"- Extra resources: `{len(drift.get('extra', []))}`")
    lines.append(f"- Changed resources: `{len(drift.get('changed', []))}`")
    lines.append("")

    lines.append("## Validated controls (evidence you can point to)")
    lines.append("")
    if not controls:
        lines.append("- (none)")
    else:
        by_pain: dict[str, list[dict[str, Any]]] = {}
        for c in controls:
            by_pain.setdefault(c.get("pain_point", "unknown"), []).append(c)
        for pain in sorted(by_pain):
            lines.append(f"### {pain}")
            lines.append("")
            for c in sorted(by_pain[pain], key=lambda x: x.get('id','')):
                status = "PASS" if c.get("passed") else "FAIL"
                lines.append(f"- `{c.get('id','')}`: **{status}** — {c.get('evidence','')}")
            lines.append("")

    lines.append("## Findings")
    lines.append("")
    if not findings:
        lines.append("- No findings. Inputs meet the defined guardrails.")
    else:
        for f in findings:
            lines.append(f"### {f.get('id')} — {f.get('severity','').upper()}: {f.get('title','')}")
            lines.append("")
            lines.append(f"- Pain point: `{f.get('pain_point','')}`")
            lines.append(f"- Details: {f.get('details','')}")
            lines.append(f"- Remediation: {f.get('remediation','')}")
            lines.append(f"- Runbook: `{f.get('runbook','')}`")
            lines.append("")

    lines.append("## Recommended runbooks")
    lines.append("")
    lines.append("- `docs/runbooks/01-mlops-release-guardrails.md`")
    lines.append("- `docs/runbooks/02-iac-drift-and-change-review.md`")
    lines.append("- `docs/runbooks/03-observability-triage-ai-systems.md`")
    lines.append("")

    return "\n".join(lines).rstrip() + "\n"
