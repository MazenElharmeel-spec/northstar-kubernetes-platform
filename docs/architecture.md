# Architecture

## Scope and assumptions

Northstar is a reference deployment for a stateless HTTP API on a Kubernetes cluster with Argo Rollouts, Prometheus Operator, and Argo CD installed. The local profile uses Kind and port forwarding. The production profile assumes a real external traffic gateway will send requests to `northstar-api`; its cloud networking and identity integrations are deliberately outside this repository.

## Request and rollout path

The Northstar Service selects both versions. Without an ingress-specific traffic router, Argo Rollouts approximates each canary weight by changing stable and canary replica counts; kube-proxy distributes requests across the ready endpoints. The controller runs an AnalysisRun during the canary. Its Prometheus provider queries the canary hash's 5xx ratio and p95 request duration. A breached threshold aborts the rollout. A missing metric is inconclusive and blocks promotion, which makes monitoring availability part of the deployment precondition. In production, label the approved ingress or Gateway namespace with `northstar.io/role=ingress` so the network policy admits traffic from that boundary.

The reference profile uses a single Kubernetes Service rather than an ingress-controller-specific traffic router. This is portable for local use, but percentage weights are approximated through ReplicaSet endpoint counts. Production traffic splitting should use a supported ingress, Gateway API, or service-mesh traffic router when precise weights, sticky sessions, or connection-level behavior matter.

## Capacity and availability

The baseline is three replicas with best-effort spread across nodes, with 100m CPU and 96 MiB memory requested per pod. The HPA scales from three to twelve replicas at 65% average CPU or 75% memory utilization. Scale-up can add at most four pods or double the fleet per minute; scale-down waits five minutes and removes at most 25% per minute. The PDB protects two available pods during voluntary disruptions. The local overlay keeps a ten-replica floor so replica-weighted canary stages have useful granularity. The production overlay raises the floor to six replicas, protects four available pods, and raises the quota to accommodate the HPA ceiling.

These are starting points, not capacity claims. A production launch needs measured load profiles, request/limit tuning, cluster autoscaler headroom, topology across independent zones, and a defined overload policy.

## Dependencies and failure behavior

| Dependency | Failure effect | Control |
| --- | --- | --- |
| Prometheus | A canary cannot be evaluated | Fail-closed AnalysisRun; alert on analysis errors |
| Argo Rollouts | Existing pods keep serving; new rollout stalls | Controller health alert and manual rollback procedure |
| Argo CD | Git changes stop reconciling | App health alert and documented manual sync |
| Kubernetes metrics API | HPA cannot calculate resource utilization | HPA reports unknown metric; alerts and capacity headroom |

## Data and state

The service is stateless and has no external data store. Its metric labels use a bounded route set; query parameters, request IDs, and user-controlled path values never become Prometheus labels. Structured request logs contain normalized route names and request IDs, not request bodies or credentials.

## Repository layering

Kustomize keeps the base platform controls shared while local and production overlays make operational differences explicit. Argo CD points to the production overlay. The promotion unit is an immutable image tag; a pull request changes the image version and is the audit trail for production rollout intent.
