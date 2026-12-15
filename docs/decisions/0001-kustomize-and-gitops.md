# ADR 0001: explicit overlays reconciled by GitOps

- **Status:** Accepted
- **Date:** 2026-12-16

## Context

The same workload must be runnable on a laptop and reviewable as a production profile. Environment drift should be visible in Git, and cluster state should converge back to reviewed intent.

## Decision

Use a Kustomize base for shared objects, small explicit overlays for local and production differences, and an Argo CD `Application` for production reconciliation. Promote immutable image tags through a pull request.

## Consequences

- Environment-specific changes are reviewable diffs rather than hidden imperative flags.
- Argo CD provides continuous reconciliation and drift correction.
- The cluster must install Argo CD and Argo Rollouts before the application CRDs can be reconciled.
- This repository does not include cloud cluster provisioning; the cluster lifecycle can be managed by the consuming platform's Terraform modules.

## Alternatives considered

- **Helm-only releases:** useful when parameterized packaging is the primary need, but a second templating layer is not required for the small number of overlays here.
- **CI deploying directly with `kubectl`:** simpler initially, but couples CI credentials to cluster administration and makes Git state a weaker source of truth.
