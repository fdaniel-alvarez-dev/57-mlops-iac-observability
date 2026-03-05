# 57-mlops-iac-observability

Portfolio repo showcasing how to **productionize AI**, prevent **IaC drift**, and create **actionable observability** for AI systems (GenAI/ML) in regulated environments.

## Why this exists (3 pains that break real orgs)

1) **MLOps/XOps productionization is fragile**: prototypes ship without reproducible builds, gated releases, or repeatable training→registry→serving workflows.
2) **Infrastructure drift + brittle automation**: environments diverge, changes aren’t reviewable, and “one-off fixes” silently accumulate.
3) **Low-signal observability**: signals exist, but they don’t answer *what broke*, *which release*, and *who is impacted* fast enough.

This repo provides a deterministic, standard-library-only validator + report generator that reads realistic sample inputs under `examples/` and outputs an interview-ready report under `artifacts/`.

## Architecture (inputs → checks → outputs → runbooks)

- Inputs (`examples/`):
  - `mlops_pipeline.json`: pinned images/datasets, release gates, rollbacks
  - `iac_desired.json` + `iac_actual.json`: drift detection across envs
  - `observability.json`: logs/metrics/traces and AI-specific metrics
  - `security.json`: privacy, auditability, governance controls
- Checks (`src/portfolio_proof/`): deterministic validations + drift diffing
- Outputs (`artifacts/`): `report.md` + machine-readable `report.json`
- Runbooks (`docs/runbooks/`): steps tied to each pain point

## Quick start

```bash
make setup
make demo
```

Open the generated report:

```bash
sed -n '1,200p' artifacts/report.md
```

## Demo (what gets generated)

`make demo` runs:

- `python -m portfolio_proof validate` on `examples/` (must pass)
- `python -m portfolio_proof report` to produce:
  - `artifacts/report.md`: risks, recommended guardrails, runbook pointers, validation results
  - `artifacts/report.json`: the same content for automation/CI

How it maps to the 3 pain points:

- **MLOps/XOps productionization**: enforces pinned artifacts, explicit gates, rollback steps, and release metadata.
- **IaC drift + fragile automation**: detects drift between desired/actual state and enforces change-review guardrails.
- **Low-signal observability**: enforces correlation IDs, traceability, and AI-specific metrics for fast triage.

## Security & scope

- No secrets are stored or printed. Inputs are sanitized; `artifacts/` is gitignored.
- Out of scope (by design): deploying real cloud resources or running real model training. The repo focuses on *controls, automation hooks, and reviewable evidence* you can integrate into Azure/AWS/GCP pipelines.

See:
- `docs/security.md`
- `docs/architecture.md`

