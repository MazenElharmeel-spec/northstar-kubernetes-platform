# Operations guide

## Service level objective

Availability is **99.9% over a rolling 30-day window**, excluding `/health/live`, `/health/ready`, and `/metrics`. An eligible request succeeds when the service returns a non-5xx response; 4xx replies count as availability because the service handled the request. The error budget is 0.1% of eligible requests. The initial alert is a 14.4x fast burn sustained across the 5-minute and 1-hour windows. Page only when the service is user-facing and the on-call can act on the alert.

Canary promotion uses a stricter local guardrail: no more than 0.1% 5xx responses and p95 latency at or below 300 ms for three one-minute measurements. Tune the thresholds from a service's actual baseline and traffic volume before production use.

## First response

1. Check rollout, pods, endpoints, and recent events: `kubectl argo rollouts get rollout northstar-api -n northstar`, `kubectl get pods,endpoints -n northstar`, `kubectl get events -n northstar --sort-by=.lastTimestamp`.
2. Check the service dashboard and alert expression in Grafana/Prometheus.
3. If a rollout is unhealthy, stop promotion and use the [rollout runbook](runbooks/rollout.md).
4. For elevated failures or latency, follow the [high error rate](runbooks/high-error-rate.md) or [high latency](runbooks/high-latency.md) runbook.
5. Record the incident start/end, affected image digest, user impact, and error-budget burn. Preserve enough evidence to explain the trigger and recovery.

## Routine release operations

- Promote only a built image digest that passed scanning and has a valid signature.
- Keep one known-good stable ReplicaSet through the rollout window.
- Review canary AnalysisRuns after promotion; do not approve an inconclusive result manually without understanding why data is missing.
- Make production image changes through a reviewed Git pull request. Argo CD is the reconciler; `kubectl edit` is not the release process.
- Rehearse rollback and alert routing at least quarterly for a real service.

## Capacity review

Review weekly p50/p95/p99 latency, request rate, CPU/memory throttling and saturation, restart count, pending pods, HPA max-capacity events, and error-budget burn. Recalculate requests from observed steady-state and burst behavior. Alert before the HPA approaches its maximum or the cluster cannot schedule the next replica.
