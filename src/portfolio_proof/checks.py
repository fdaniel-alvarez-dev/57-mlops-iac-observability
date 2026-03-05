from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Finding:
    id: str
    severity: str  # "info" | "warning" | "error"
    pain_point: str
    title: str
    details: str
    remediation: str
    runbook: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ControlResult:
    id: str
    pain_point: str
    passed: bool
    evidence: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _sha256_text(text: str) -> str:
    h = hashlib.sha256()
    h.update(text.encode("utf-8"))
    return h.hexdigest()


def _require(condition: bool, *, finding: Finding, findings: list[Finding]) -> None:
    if not condition:
        findings.append(finding)


def _check_mlops_pipeline(examples_dir: Path) -> list[Finding]:
    findings: list[Finding] = []
    path = examples_dir / "mlops_pipeline.json"
    if not path.exists():
        return [
            Finding(
                id="MLOPS-000",
                severity="error",
                pain_point="ml_platform_operationalization",
                title="Missing mlops_pipeline.json",
                details=f"Expected file not found: {path}",
                remediation="Add pipeline metadata under examples/ so CI can validate release guardrails.",
                runbook="docs/runbooks/01-mlops-release-guardrails.md",
            )
        ]

    data = _load_json(path)
    stages = data.get("stages", [])
    stage_names = {s.get("name") for s in stages if isinstance(s, dict)}
    required = {"train", "evaluate", "register", "deploy"}
    _require(
        required.issubset(stage_names),
        finding=Finding(
            id="MLOPS-001",
            severity="error",
            pain_point="ml_platform_operationalization",
            title="Pipeline missing required stages",
            details=f"Required stages: {sorted(required)}; found: {sorted(x for x in stage_names if x)}",
            remediation="Ensure the workflow explicitly includes train→evaluate→register→deploy stages.",
            runbook="docs/runbooks/01-mlops-release-guardrails.md",
        ),
        findings=findings,
    )

    for stage in stages:
        if not isinstance(stage, dict):
            continue
        image = stage.get("container_image", "")
        if image and "@sha256:" not in image:
            findings.append(
                Finding(
                    id="MLOPS-002",
                    severity="warning",
                    pain_point="ml_platform_operationalization",
                    title="Container image not pinned by digest",
                    details=f"Stage '{stage.get('name')}' uses '{image}' without an immutable digest.",
                    remediation="Pin images by digest to make builds reproducible across environments.",
                    runbook="docs/runbooks/01-mlops-release-guardrails.md",
                )
            )

    dataset = data.get("dataset", {})
    _require(
        isinstance(dataset, dict) and bool(dataset.get("name")) and bool(dataset.get("version")),
        finding=Finding(
            id="MLOPS-003",
            severity="error",
            pain_point="ml_platform_operationalization",
            title="Dataset is not pinned",
            details="Dataset must have a name and explicit version.",
            remediation="Pin dataset/feature versions; avoid implicit 'latest' references.",
            runbook="docs/runbooks/01-mlops-release-guardrails.md",
        ),
        findings=findings,
    )

    gates = data.get("release_gates", {})
    has_manual = bool(gates.get("manual_approval_required"))
    _require(
        has_manual,
        finding=Finding(
            id="MLOPS-004",
            severity="warning",
            pain_point="ml_platform_operationalization",
            title="No manual approval gate for production",
            details="release_gates.manual_approval_required is not enabled.",
            remediation="Add an explicit manual approval step before production deploys.",
            runbook="docs/runbooks/01-mlops-release-guardrails.md",
        ),
        findings=findings,
    )

    rollback = data.get("rollback", {})
    _require(
        isinstance(rollback, dict) and bool(rollback.get("strategy")) and bool(rollback.get("last_known_good")),
        finding=Finding(
            id="MLOPS-005",
            severity="warning",
            pain_point="ml_platform_operationalization",
            title="Rollback metadata is incomplete",
            details="Rollback should define a strategy and a last_known_good reference.",
            remediation="Document rollback strategy and last known-good model/app versions.",
            runbook="docs/runbooks/01-mlops-release-guardrails.md",
        ),
        findings=findings,
    )

    return findings


def _diff_states(desired: dict[str, Any], actual: dict[str, Any]) -> dict[str, Any]:
    desired_resources = {r["id"]: r for r in desired.get("resources", []) if isinstance(r, dict) and "id" in r}
    actual_resources = {r["id"]: r for r in actual.get("resources", []) if isinstance(r, dict) and "id" in r}

    missing = sorted(set(desired_resources) - set(actual_resources))
    extra = sorted(set(actual_resources) - set(desired_resources))

    changed: list[dict[str, Any]] = []
    for rid in sorted(set(desired_resources) & set(actual_resources)):
        d = desired_resources[rid]
        a = actual_resources[rid]
        if d != a:
            changed.append({"id": rid, "desired": d, "actual": a})

    return {"missing": missing, "extra": extra, "changed": changed}


def _controls_from_findings(
    *,
    pain_point: str,
    checks: list[tuple[str, str, bool]],
) -> list[ControlResult]:
    return [ControlResult(id=cid, pain_point=pain_point, passed=ok, evidence=evidence) for cid, evidence, ok in checks]


def _check_iac_drift(examples_dir: Path) -> tuple[list[Finding], dict[str, Any]]:
    findings: list[Finding] = []
    desired_path = examples_dir / "iac_desired.json"
    actual_path = examples_dir / "iac_actual.json"
    if not desired_path.exists() or not actual_path.exists():
        return (
            [
                Finding(
                    id="IAC-000",
                    severity="error",
                    pain_point="iac_drift_and_automation",
                    title="Missing IaC state snapshots",
                    details=f"Expected {desired_path} and {actual_path}.",
                    remediation="Add desired/actual state snapshots so drift detection is enforceable.",
                    runbook="docs/runbooks/02-iac-drift-and-change-review.md",
                )
            ],
            {"missing": [], "extra": [], "changed": []},
        )

    desired = _load_json(desired_path)
    actual = _load_json(actual_path)
    drift = _diff_states(desired, actual)

    if drift["missing"] or drift["extra"] or drift["changed"]:
        findings.append(
            Finding(
                id="IAC-001",
                severity="warning",
                pain_point="iac_drift_and_automation",
                title="Infrastructure drift detected",
                details=(
                    f"missing={len(drift['missing'])}, extra={len(drift['extra'])}, changed={len(drift['changed'])}. "
                    "Drift increases incident risk and makes deployments non-repeatable."
                ),
                remediation="Run drift triage: freeze ad-hoc changes, reconcile desired vs actual, and enforce PR+plan review.",
                runbook="docs/runbooks/02-iac-drift-and-change-review.md",
            )
        )

    controls = desired.get("controls", {})
    _require(
        isinstance(controls, dict) and controls.get("plan_before_apply") is True,
        finding=Finding(
            id="IAC-002",
            severity="error",
            pain_point="iac_drift_and_automation",
            title="Missing plan-before-apply control",
            details="controls.plan_before_apply must be true to prevent blind production changes.",
            remediation="Separate plan and apply; require approval for production apply.",
            runbook="docs/runbooks/02-iac-drift-and-change-review.md",
        ),
        findings=findings,
    )
    _require(
        isinstance(controls, dict) and controls.get("immutable_artifacts") is True,
        finding=Finding(
            id="IAC-003",
            severity="warning",
            pain_point="iac_drift_and_automation",
            title="Immutable artifact pinning is not enforced",
            details="controls.immutable_artifacts should be true to avoid drift via 'latest' references.",
            remediation="Pin module/provider versions and container images; avoid floating tags.",
            runbook="docs/runbooks/02-iac-drift-and-change-review.md",
        ),
        findings=findings,
    )

    return findings, drift


def _check_observability(examples_dir: Path) -> list[Finding]:
    findings: list[Finding] = []
    path = examples_dir / "observability.json"
    if not path.exists():
        return [
            Finding(
                id="OBS-000",
                severity="error",
                pain_point="observability_low_signal",
                title="Missing observability.json",
                details=f"Expected file not found: {path}",
                remediation="Define observability minimums so incidents are diagnosable (correlation IDs, traces, key metrics).",
                runbook="docs/runbooks/03-observability-triage-ai-systems.md",
            )
        ]

    data = _load_json(path)
    required = {
        "logs": ["structured", "correlation_id"],
        "traces": ["enabled", "propagation"],
        "metrics": ["request_latency_ms_p95", "error_rate", "throughput_rps"],
        "ai_metrics": ["token_usage", "fallback_rate", "model_version_label"],
    }

    for section, keys in required.items():
        if section not in data or not isinstance(data[section], dict):
            findings.append(
                Finding(
                    id=f"OBS-1{section[:1].upper()}0",
                    severity="error",
                    pain_point="observability_low_signal",
                    title=f"Missing observability section: {section}",
                    details=f"Expected an object for '{section}' with keys {keys}.",
                    remediation="Add the missing section so monitoring can answer what broke quickly.",
                    runbook="docs/runbooks/03-observability-triage-ai-systems.md",
                )
            )
            continue
        for key in keys:
            if data[section].get(key) in (None, "", False):
                findings.append(
                    Finding(
                        id="OBS-002",
                        severity="warning",
                        pain_point="observability_low_signal",
                        title=f"Observability control missing: {section}.{key}",
                        details=f"{section}.{key} is not set or disabled.",
                        remediation="Enable/define the missing signal so triage is faster and less guessy.",
                        runbook="docs/runbooks/03-observability-triage-ai-systems.md",
                    )
                )

    return findings


def _check_security_and_governance(examples_dir: Path) -> list[Finding]:
    findings: list[Finding] = []
    path = examples_dir / "security.json"
    if not path.exists():
        return [
            Finding(
                id="SEC-000",
                severity="error",
                pain_point="secure_compliant_delivery",
                title="Missing security.json",
                details=f"Expected file not found: {path}",
                remediation="Define privacy/audit/governance controls for AI delivery in regulated environments.",
                runbook="docs/security.md",
            )
        ]

    data = _load_json(path)
    _require(
        data.get("pii_redaction") is True,
        finding=Finding(
            id="SEC-001",
            severity="error",
            pain_point="secure_compliant_delivery",
            title="PII/PHI redaction is not enabled",
            details="pii_redaction must be true to prevent leakage via logs and traces.",
            remediation="Enable redaction before logging/telemetry; validate with test payloads.",
            runbook="docs/security.md",
        ),
        findings=findings,
    )
    _require(
        data.get("audit_logging") == "enabled",
        finding=Finding(
            id="SEC-002",
            severity="warning",
            pain_point="secure_compliant_delivery",
            title="Audit logging is not explicitly enabled",
            details="audit_logging should be 'enabled' for traceable changes and access.",
            remediation="Enable audit logs for model deployments, config changes, and privileged actions.",
            runbook="docs/security.md",
        ),
        findings=findings,
    )
    retention_days = data.get("data_retention_days")
    _require(
        isinstance(retention_days, int) and 1 <= retention_days <= 3650,
        finding=Finding(
            id="SEC-003",
            severity="warning",
            pain_point="secure_compliant_delivery",
            title="Retention policy is missing or invalid",
            details="data_retention_days should be an integer within a reasonable range.",
            remediation="Define retention per data class (raw inputs vs derived metrics) and enforce deletion.",
            runbook="docs/security.md",
        ),
        findings=findings,
    )
    _require(
        data.get("responsible_ai", {}).get("bias_review_required") is True,
        finding=Finding(
            id="SEC-004",
            severity="warning",
            pain_point="secure_compliant_delivery",
            title="Responsible AI bias review is not required",
            details="responsible_ai.bias_review_required should be true for high-impact workflows.",
            remediation="Define a lightweight bias review gate and document evidence (model card/risk note).",
            runbook="docs/security.md",
        ),
        findings=findings,
    )
    return findings


def run_all_checks(examples_dir: Path) -> dict[str, Any]:
    examples_dir = examples_dir.resolve()

    mlops_findings = _check_mlops_pipeline(examples_dir)
    iac_findings, drift = _check_iac_drift(examples_dir)
    obs_findings = _check_observability(examples_dir)
    sec_findings = _check_security_and_governance(examples_dir)

    all_findings = [*mlops_findings, *iac_findings, *obs_findings, *sec_findings]
    all_findings_sorted = sorted(all_findings, key=lambda f: (f.severity, f.id))

    findings_by_id = {f.id: f for f in all_findings}

    controls: list[ControlResult] = []
    controls.extend(
        _controls_from_findings(
            pain_point="ml_platform_operationalization",
            checks=[
                ("CTRL-MLOPS-01", "Pipeline includes train/evaluate/register/deploy", "MLOPS-001" not in findings_by_id),
                ("CTRL-MLOPS-02", "Dataset pinned with explicit version", "MLOPS-003" not in findings_by_id),
                ("CTRL-MLOPS-03", "Manual approval gate for production", "MLOPS-004" not in findings_by_id),
                ("CTRL-MLOPS-04", "Rollback strategy and last known-good defined", "MLOPS-005" not in findings_by_id),
            ],
        )
    )
    controls.extend(
        _controls_from_findings(
            pain_point="iac_drift_and_automation",
            checks=[
                ("CTRL-IAC-01", "Plan-before-apply enforced", "IAC-002" not in findings_by_id),
                ("CTRL-IAC-02", "Immutable artifact pinning enforced", "IAC-003" not in findings_by_id),
            ],
        )
    )
    controls.extend(
        _controls_from_findings(
            pain_point="observability_low_signal",
            checks=[
                ("CTRL-OBS-01", "Structured logs with correlation IDs", "OBS-000" not in findings_by_id),
                ("CTRL-OBS-02", "Tracing enabled with propagation", "OBS-000" not in findings_by_id),
                ("CTRL-OBS-03", "Golden signals + AI-specific metrics defined", "OBS-000" not in findings_by_id),
            ],
        )
    )
    controls.extend(
        _controls_from_findings(
            pain_point="secure_compliant_delivery",
            checks=[
                ("CTRL-SEC-01", "PII/PHI redaction enabled", "SEC-001" not in findings_by_id),
                ("CTRL-SEC-02", "Audit logging enabled", "SEC-002" not in findings_by_id),
                ("CTRL-SEC-03", "Retention policy defined", "SEC-003" not in findings_by_id),
                ("CTRL-SEC-04", "Responsible AI bias review required", "SEC-004" not in findings_by_id),
            ],
        )
    )

    input_fingerprints: dict[str, str] = {}
    for name in ("mlops_pipeline.json", "iac_desired.json", "iac_actual.json", "observability.json", "security.json"):
        p = examples_dir / name
        if p.exists():
            input_fingerprints[name] = _sha256_text(p.read_text(encoding="utf-8"))

    return {
        "meta": {
            "examples_dir": str(examples_dir),
            "inputs_sha256": input_fingerprints,
        },
        "drift": drift,
        "controls": [c.to_dict() for c in controls],
        "findings": [f.to_dict() for f in all_findings_sorted],
    }
