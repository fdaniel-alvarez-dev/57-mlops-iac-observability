# Runbook: MLOps Release Guardrails (prototype → production)

## When to use

- A model/LLM-backed app is being deployed without clear gates, pinned artifacts, or rollback steps.

## Checklist

1) **Pin artifacts**
   - Container images referenced by digest (`@sha256:...`)
   - Dataset and feature versions pinned (not “latest”)
2) **Add release gates**
   - Minimum eval metrics and a clear pass/fail rule
   - Manual approval for production releases
3) **Make rollbacks explicit**
   - Identify the last known-good model/app version
   - Define how to revert (config flag, traffic split, redeploy)
4) **Capture evidence**
   - Store the pipeline metadata and evaluation summary
   - Tie release notes to a commit SHA and model version

