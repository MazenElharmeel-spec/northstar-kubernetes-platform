# Runbook: elevated p95 latency

1. Confirm traffic volume and p50/p95/p99 trends; separate `/api/v1/work` from health and metrics endpoints.
2. Compare stable/canary latency and recent image/configuration changes. If the canary regressed, stop promotion.
3. Check CPU throttling, HPA desired/current replicas, pending pods, node pressure, and request/limit settings.
4. Review request duration structured logs and recent events. This demo has no downstream dependency; a real service should inspect its database and external dependency latency next.
5. Verify the p95 returns below 300 ms and HPA capacity remains available. Adjust resource requests only after observing representative load.
