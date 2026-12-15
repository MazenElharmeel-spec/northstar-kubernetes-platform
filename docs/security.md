# Security model

## Workload boundary

- The `northstar` namespace enforces Kubernetes Pod Security Standards at the `restricted` level.
- The service runs as UID/GID 10001, has no Linux capabilities, cannot escalate privileges, uses the runtime's default seccomp profile, and has a read-only root filesystem.
- The service account has no Kubernetes permissions and does not mount an API token.
- The network policy denies pod ingress and egress by default, permits HTTP from the application and monitoring namespaces, and permits DNS egress only.
- Requests and limits plus namespace quota bound resource consumption.

## Image and CI identity

GitHub Actions receives only the permissions needed for the current job. A merge build publishes an immutable commit-tagged OCI image with SBOM and provenance attestations, scans OS and Python library packages, and signs the resulting digest using GitHub's OIDC identity through Sigstore. The signature is verifiable with `cosign verify` and the repository workflow identity. A production cluster should additionally enforce signature verification at admission time and pin workloads by digest.

## Production hardening still required

This repository intentionally does not claim a complete production security boundary. A real platform should add:

- External secret delivery and rotation through the chosen cloud KMS/secret manager.
- Private registry policy, admission-time image signature verification, and an approved base-image policy.
- TLS termination and an authenticated ingress or Gateway API route.
- A policy engine and audited exceptions for cluster-specific controls.
- Runtime detection, cluster audit logging, vulnerability response SLAs, and backup/restore plans for stateful services.
- Separate Argo CD projects and narrowly scoped repo/cluster credentials for each tenant.

No credentials belong in Git. Use the organization's secret manager and workload identity; never commit kubeconfig files, tokens, or local `.env` files.

The local Kind bootstrap adds `--kubelet-insecure-tls` to Metrics Server because Kind's kubelet certificate names do not match the node addresses used by the local metrics scrape. This bypass is scoped to the disposable local cluster and must not be copied to a production cluster.
