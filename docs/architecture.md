# Architecture

## Goal

Turn “AI engineering best practices” into **reviewable, repeatable controls** that can be embedded into CI/CD, release governance, and incident response.

This repository intentionally uses **Python standard library only** so the demo is deterministic and portable.

## High-level flow

1) **Inputs** (JSON) represent what a real organization already has:
   - pipeline/release metadata (images, datasets, gates)
   - desired/actual infrastructure state snapshots (drift)
   - observability policy (signals + SLO hooks)
   - security/governance posture (privacy, auditability)
2) **Checks** validate controls and compute drift.
3) **Outputs** produce:
   - a human report (`artifacts/report.md`)
   - a machine report (`artifacts/report.json`) for CI gating
4) **Runbooks** map “finding → fix steps” for fast execution.

## Components

- `src/portfolio_proof/cli.py`: command entrypoint
- `src/portfolio_proof/checks.py`: deterministic validations + drift checks
- `src/portfolio_proof/reporting.py`: markdown/json report renderer

## Threat model notes (portfolio-grade, not exhaustive)

### Assets

- model versions and release metadata
- sensitive inputs (PII/PHI) flowing through AI applications
- infrastructure state and deployment configuration
- audit evidence (who changed what, when)

### Likely threats

- accidental leakage of secrets/PII in logs
- unreviewed deployments (shadow releases)
- drift between environments causing production-only failures
- insufficient traceability to tie incidents to model/app versions

### Controls represented in this repo

- release gates and rollback metadata
- drift detection and “review before apply” guardrails
- observability minimums (correlation IDs, traces, key metrics)
- privacy and auditability requirements (redaction, retention, access control)

