# Security

## Non-negotiables implemented here

- **No secrets** in repo or demo output:
  - `.env*`, keys, credentials patterns, and IaC state files are gitignored.
  - the CLI never prints environment variables (including tokens).
- **Auditability mindset**:
  - report outputs include “what was validated” and “what to fix next”.
- **Least privilege** (as policy, demonstrated via checks):
  - require explicit access boundaries and data classification.

## Recommended controls (mapped in the report)

- PII/PHI safeguards: redaction before logging, minimization, retention limits
- Governance: model card / risk classification, bias review for high impact flows
- Change management: approvals for prod deploys, immutable artifact references, rollbacks

## Out of scope (intentional)

- Creating actual cloud resources (Azure/AWS/GCP) from this repo.
- Training real models or calling real LLM providers.

Instead, the repo provides deterministic evidence and validation hooks you can wire into:
- GitHub Actions / Azure DevOps / Jenkins pipelines
- IaC workflows (Terraform plan/apply separation)
- deployment orchestration (Kubernetes, containers)

