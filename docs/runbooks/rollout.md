# Runbook: stalled or failed canary

## Confirm the state

```bash
kubectl argo rollouts get rollout northstar-api -n northstar
kubectl get analysisruns,replicasets,pods -n northstar
kubectl describe rollout northstar-api -n northstar
```

## Respond

1. If the canary has breached error or latency thresholds, stop promotion and allow Argo Rollouts to abort it. Confirm the shared service endpoints have returned to the previous ReplicaSet after abort.
2. If analysis is inconclusive, inspect the AnalysisRun message and Prometheus query. Confirm ServiceMonitor discovery, scrape freshness, and the `rollouts_pod_template_hash` label. Do not treat missing samples as a healthy canary.
3. If the candidate is serving user traffic and impact is active, roll back the image reference through a reviewed promotion revert. For an emergency, abort the rollout and undo the deployment according to the cluster's incident policy; then reconcile Git immediately.
4. Capture the image digest, AnalysisRun, relevant dashboard time range, and recent events. Open a follow-up for the failing release guardrail.

## Recovery check

Verify the stable ReplicaSet is ready, the error rate returns below the SLO alert threshold, and a new canary can produce complete analysis measurements. Resume delivery only after the trigger is understood or the failed change has been reverted.
