# Runbook: IaC Drift + Change Review

## When to use

- Prod behaves differently than staging, or “it worked yesterday” after small infrastructure changes.

## Steps

1) **Measure drift**
   - Snapshot desired state (from IaC) and actual state (from cloud/K8s inventory)
   - Diff the snapshots and classify drift: missing, extra, changed
2) **Stop the bleeding**
   - Freeze ad-hoc changes in prod; enforce “PR required”
   - Separate `plan` and `apply` with approvals for production
3) **Fix the root cause**
   - Normalize variables across envs (reduce snowflakes)
   - Pin providers/modules and document required versions
4) **Prevent recurrence**
   - Add drift detection in CI (daily) and alert on drift
   - Require plan output as an artifact for review

