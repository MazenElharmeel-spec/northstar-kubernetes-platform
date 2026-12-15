SHELL := /bin/sh
CLUSTER_NAME := northstar
KUBE_CONTEXT := kind-$(CLUSTER_NAME)
KUBECTL := kubectl --context $(KUBE_CONTEXT)
IMAGE := northstar-api:local
ROLLOUTS_VERSION := v1.11.0
METRICS_SERVER_VERSION := v0.9.1
PROMETHEUS_CHART_VERSION := 96.2.2

.PHONY: help cluster-up cluster-down platform-up image deploy-local traffic port-forward render

help:
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "} {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

cluster-up: ## Create the local three-node Kind cluster
	kind get clusters | grep -Fxq $(CLUSTER_NAME) || kind create cluster --name $(CLUSTER_NAME) --config cluster/kind.yaml --wait 180s

cluster-down: ## Delete the local cluster
	kind delete cluster --name $(CLUSTER_NAME)

platform-up: ## Install Argo Rollouts and Prometheus/Grafana prerequisites
	$(KUBECTL) apply -f observability/monitoring-namespaces.yaml
	$(KUBECTL) apply --server-side --force-conflicts -n argo-rollouts -f https://github.com/argoproj/argo-rollouts/releases/download/$(ROLLOUTS_VERSION)/install.yaml
	$(KUBECTL) apply -f https://github.com/kubernetes-sigs/metrics-server/releases/download/$(METRICS_SERVER_VERSION)/components.yaml
	$(KUBECTL) patch deployment metrics-server --namespace kube-system --type=strategic --patch '{"spec":{"template":{"spec":{"containers":[{"name":"metrics-server","args":["--cert-dir=/tmp","--secure-port=10250","--kubelet-preferred-address-types=InternalIP,ExternalIP,Hostname","--kubelet-use-node-status-port","--metric-resolution=15s","--kubelet-insecure-tls"]}]}}}}'
	$(KUBECTL) rollout status deployment/metrics-server --namespace kube-system --timeout=120s
	helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
	helm repo update prometheus-community
	helm upgrade --install monitoring prometheus-community/kube-prometheus-stack --version $(PROMETHEUS_CHART_VERSION) --kube-context $(KUBE_CONTEXT) --namespace monitoring --create-namespace --values observability/kube-prometheus-values.yaml --wait
	$(KUBECTL) create configmap northstar-dashboard --from-file=observability/dashboard.json --namespace monitoring --dry-run=client -o yaml | kubectl label --local -f - grafana_dashboard=1 -o yaml | $(KUBECTL) apply -f -

image: ## Build and load the local service image into Kind
	docker build --tag $(IMAGE) .
	kind load docker-image $(IMAGE) --name $(CLUSTER_NAME)

deploy-local: ## Apply the local application profile
	$(KUBECTL) apply -k deploy/northstar/overlays/local
	kubectl argo rollouts status --context $(KUBE_CONTEXT) --namespace northstar northstar-api --timeout 5m

traffic: ## Generate bounded demo traffic for canary analysis
	python3 scripts/generate_traffic.py --url http://localhost:8080 --duration 180

port-forward: ## Forward monitoring UIs (run in a dedicated terminal)
	KUBE_CONTEXT=$(KUBE_CONTEXT) ./scripts/port-forward.sh

render: ## Render the production manifests without applying them
	$(KUBECTL) kustomize deploy/northstar/overlays/production
