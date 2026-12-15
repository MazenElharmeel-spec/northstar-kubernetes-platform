# Northstar Kubernetes Platform

![Kubernetes](https://img.shields.io/badge/Kubernetes-1.37-326CE5?logo=kubernetes&logoColor=white)
![GitOps](https://img.shields.io/badge/GitOps-Argo%20CD-EF7B4D?logo=argo&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green.svg)

Northstar is a production-minded reference platform for delivering a stateless service on Kubernetes. It demonstrates the operational work around a workload: controlled progressive releases, measurable reliability, restricted runtime permissions, network boundaries, and Git-based reconciliation.

> This is a reference implementation for learning and portfolio review. The local Kind profile is runnable; the production overlay is an example starting point and must be adapted to a real cluster, traffic path, identity provider, and capacity model before use.

## What it demonstrates

- **Progressive delivery:** Argo Rollouts stages replica weights at 10%, 25%, 50%, and 100%. Prometheus analysis checks the canary error ratio and p95 latency during promotion.
- **Reliability controls:** three replicas, topology spread, readiness and startup probes, graceful draining, HPA, and a disruption budget.
- **Workload security:** restricted Pod Security Admission, non-root execution, read-only root filesystem, dropped Linux capabilities, least-privilege service account, and default-deny network policy with DNS-only egress.
- **Operations:** Prometheus metrics, recording and alerting rules, an explicit 99.9% availability SLO, incident runbooks, and rollback guidance.
- **GitOps and supply chain:** an Argo CD application reconciles the production overlay. GitHub Actions builds an immutable commit-tagged image, scans it, and signs it with keyless Sigstore identity.
- **Resource governance:** namespace quota and default container requests/limits give teams a bounded starting point.

## Architecture

```mermaid
flowchart LR
  User[Client] --> Service[Northstar Service]
  Service --> Pods[Northstar API pods]
  Rollout[Argo Rollouts] --> RS[Stable and canary ReplicaSets]
  RS --> Pods
  Prom[Prometheus] -->|scrapes /metrics| Pods
  Prom -->|error ratio and p95| Analysis[Canary Analysis]
  Analysis --> Rollout
  Git[GitHub main branch] --> Argo[Argo CD]
  Argo -->|sync production overlay| Rollout
  Actions[GitHub Actions] -->|build, scan, sign| Registry[GHCR]
  Registry -->|immutable image digest| Pods
```

The application is intentionally small so the platform behavior is easy to inspect. `app/server.py` uses only the Python standard library and exposes a JSON endpoint, health probes, and low-cardinality Prometheus metrics. The value of the project is the delivery and operations model around it.

## Repository map

```text
app/                       Instrumented HTTP service
cluster/kind.yaml          Three-node local Kubernetes cluster
deploy/northstar/base/     Rollout, services, policies, quotas, and Prometheus rules
deploy/northstar/overlays/ Explicit local and production profiles
gitops/                    Argo CD Application resource
observability/             Monitoring chart values and Grafana dashboard
docs/                      Architecture, decisions, security, and runbooks
.github/workflows/         Build, scan, and sign workflow
```

## Local quick start

Prerequisites: Docker Desktop, `kubectl` (1.37), Kind (0.33), Helm (4.x), the `kubectl-argo-rollouts` plugin, and `make`.

On macOS, install the tools with `brew install kubectl kind helm argoproj/tap/kubectl-argo-rollouts`.

```bash
make cluster-up
make platform-up
make image
make deploy-local
```

In a terminal that stays open, start the local forwards:

```bash
make port-forward
```

The app is available at [http://localhost:8080](http://localhost:8080), Prometheus at [http://localhost:9090](http://localhost:9090), and Grafana at [http://localhost:3000](http://localhost:3000) (`admin` / `northstar-local-only`). These credentials are for a disposable local cluster only. In a second terminal, run `make traffic` to seed the canary analysis with bounded demo requests.

Watch a rollout and inspect its analysis:

```bash
kubectl argo rollouts get rollout northstar-api -n northstar --watch
kubectl get analysisruns -n northstar
kubectl describe rollout northstar-api -n northstar
```

`make cluster-down` deletes the local cluster. `make port-forward` opens the monitoring ports in the current terminal.

## Production promotion flow

1. A pull request runs manifest rendering and container vulnerability scanning.
2. A merge to `main` publishes `ghcr.io/mazenelharmeel-spec/northstar-kubernetes-platform:sha-<commit>` and signs the image with keyless Sigstore identity.
3. A promotion pull request changes the immutable image reference in `deploy/northstar/overlays/production/kustomization.yaml`.
4. Argo CD reconciles the merge. Argo Rollouts progressively exposes the new ReplicaSet and asks Prometheus to evaluate the canary's error ratio and p95 latency.
5. A failed analysis aborts the rollout and keeps the stable ReplicaSet serving. Follow [the rollout runbook](docs/runbooks/rollout.md) before retrying.

The sample production overlay uses a demonstration registry path. Set the image reference to the package you publish and configure private-registry credentials through your cluster's secret manager if the package is private.

Verify a published image signature with the commit digest from the workflow summary:

```bash
cosign verify 'ghcr.io/mazenelharmeel-spec/northstar-kubernetes-platform@sha256:<digest>' \
  --certificate-identity-regexp 'https://github.com/MazenElharmeel-spec/northstar-kubernetes-platform/.github/workflows/ci.yaml@refs/heads/main' \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com
```

## Reliability target

The service has a **99.9% monthly availability SLO**, measured as the share of eligible non-health-check requests that return a non-5xx response. This gives a 0.1% error budget. Canary promotion uses a stricter 0.1% error-ratio ceiling over its analysis window and a p95 latency ceiling of 300 ms. Alert thresholds and their assumptions are in [`deploy/northstar/base/prometheus-rules.yaml`](deploy/northstar/base/prometheus-rules.yaml).

## Design notes

- The canary analysis intentionally fails closed when Prometheus cannot return a measurement. A missing monitoring dependency must not silently approve a release.
- The local profile is not a high-availability cluster. Kind exercises scheduling and rollout behavior, not cloud load balancers, managed control planes, or zonal failure. It uses port forwarding and a local-only Metrics Server kubelet TLS bypass documented in the security model.
- The local overlay keeps at least ten replicas so replica-weighted canary steps can approximate 10% increments. Production uses a six-replica floor and scales to thirty; its replica weights remain approximate until an ingress or Gateway traffic router is configured.
- The production overlay does not provision a cloud cluster or external identity. Those responsibilities belong to the platform's Terraform and identity modules in a real environment.
- Label the approved production ingress namespace `northstar.io/role=ingress` so the network policy admits traffic from that boundary.
- No credentials or cluster state are stored in this repository.

See [architecture](docs/architecture.md), [security model](docs/security.md), [operations guide](docs/operations.md), and [architecture decisions](docs/decisions/).

## License

MIT. See [`LICENSE`](LICENSE).
