#!/bin/sh
set -eu

context="${KUBE_CONTEXT:-kind-northstar}"
kubectl --context "$context" --namespace northstar port-forward service/northstar-api 8080:80 &
app_pid=$!
kubectl --context "$context" --namespace monitoring port-forward service/monitoring-kube-prometheus-prometheus 9090:9090 &
prometheus_pid=$!
kubectl --context "$context" --namespace monitoring port-forward service/monitoring-grafana 3000:80 &
grafana_pid=$!

cleanup() {
  kill "$app_pid" "$prometheus_pid" "$grafana_pid" 2>/dev/null || true
}
trap cleanup EXIT INT TERM
wait "$app_pid" "$prometheus_pid" "$grafana_pid"
