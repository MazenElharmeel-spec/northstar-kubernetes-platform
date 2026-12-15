# ADR 0002: canary releases with metric analysis

- **Status:** Accepted
- **Date:** 2026-12-16

## Context

Replacing all replicas at once increases the blast radius of a bad image. Rollout health should include user-visible service signals, not only pod readiness.

## Decision

Use Argo Rollouts with a shared service, staged replica-based weights, and Prometheus measurements for 5xx ratio and p95 request latency before automatic progression.

## Consequences

- The controller needs Prometheus available before promotion.
- Replica-based weights are approximate; production deployments with strict traffic percentages should add an ingress, Gateway API, or mesh router.
- Missing analysis data blocks promotion; operators must diagnose observability gaps instead of bypassing the guardrail.
- Rollback preserves the previous stable ReplicaSet and is automated when the failure threshold is exceeded.
