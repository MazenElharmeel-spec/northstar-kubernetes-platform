# Runbook: elevated 5xx rate

1. Check the 5-minute and 1-hour error ratios, request rate, affected route, and deployment timeline.
2. Compare stable and canary response metrics. If the canary is worse, let the rollout abort or revert the image promotion.
3. Inspect structured logs by request ID and normalized route. Check pod restarts, readiness failures, CPU throttling, memory pressure, and dependency errors.
4. If all replicas are affected, check the most recent configuration and platform changes. Scale only when capacity is the cause and the cluster has schedulable headroom.
5. Confirm error ratio and latency recover, record the incident window, and track the error budget consumed.

Do not disable readiness or lower the alert threshold to clear the page. Fix the source of failures or revert the triggering change.
